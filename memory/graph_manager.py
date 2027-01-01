from memory.neo4j_connection import create_graph
from memory.graph_mapper import map_requirements
from working_memory import WorkingMemory
class GraphMemoryManager:

    def __init__(self, graph):

        self.graph = graph

    def save_session(
        self,
        client_id,
        project_id,
        call_id,
        project_name=None
    ):

        result = self.graph.query("""
            MERGE (p:Project {id: $project_id})

            ON CREATE SET p.owner_id = $client_id,
                          p.created_at = datetime()

            WITH p
            WHERE p.owner_id = $client_id

            MERGE (call:Call {id: $call_id})

            ON CREATE SET call.project_id = $project_id,
                          call.created_at = datetime()

            WITH p, call
            WHERE call.project_id = $project_id

            MERGE (c:Client {id: $client_id})

            MERGE (c)-[:OWNS]->(p)
            MERGE (p)-[:HAS_CALL]->(call)

            SET p.name = coalesce($project_name, p.name)

            RETURN c.id AS client,
                   p.id AS project,
                   call.id AS call

        """, params={
            "client_id": client_id,
            "project_id": project_id,
            "call_id": call_id,
            "project_name": project_name
        })

        if not result:
            raise ValueError("Project or call ownership mismatch")

        return result
    def save_requirements(
        self,
        client_id,
        project_id,
        call_id,
        memory
    ):

        requirements = map_requirements(memory)
        for requirement in requirements:
            print(requirement["key"], requirement["values"])
        result = self.graph.query("""
            MATCH (c:Client {id: $client_id})
                -[:OWNS]->(p:Project {id: $project_id})
                -[:HAS_CALL]->(call:Call {id: $call_id})

            UNWIND $requirements AS item

            MERGE (r:Requirement {
                project_id: $project_id,
                key: item.key
            })

            MERGE (p)-[:HAS_REQUIREMENT]->(r)

            OPTIONAL MATCH
                (r)-[current:CURRENT]->(existing:RequirementRevision)

            WITH r, item, call, current, existing

            WHERE existing IS NULL
            OR existing.values <> item.values
            OR existing.status <> item.status

            CREATE (revision:RequirementRevision {
                id: randomUUID(),
                values: item.values,
                status: item.status,
                created_at: datetime()
            })

            CREATE (r)-[:HAS_REVISION]->(revision)
            CREATE (r)-[:CURRENT]->(revision)
            CREATE (revision)-[:RECORDED_IN]->(call)

            FOREACH (_ IN
                CASE
                    WHEN existing IS NULL THEN []
                    ELSE [1]
                END |

                DELETE current

                CREATE (revision)-[:SUPERSEDES]->(existing)
            )

            RETURN count(revision) AS created

        """, params={
            "client_id": client_id,
            "project_id": project_id,
            "call_id": call_id,
            "requirements": requirements
        })

        return result
    def get_working_memory(self, client_id, project_id):

        results = self.graph.query("""
            MATCH (c:Client {id: $client_id})
                -[:OWNS]->(p:Project {id: $project_id})

            WHERE p.owner_id = $client_id

            OPTIONAL MATCH (p)-[:HAS_REQUIREMENT]->(r:Requirement)
                            -[:CURRENT]->(v:RequirementRevision)

            RETURN p.name AS project_name,
                r.key AS key,
                v.values AS values,
                v.status AS status

        """, params={
            "client_id": client_id,
            "project_id": project_id
        })

        if not results:
            return None

        return self._to_memory(results)

    def list_projects(self, client_id):
        """Every project the client owns, as (id, memory), the latest first."""

        results = self.graph.query("""
            MATCH (c:Client {id: $client_id})-[:OWNS]->(p:Project)

            WHERE p.owner_id = $client_id

            OPTIONAL MATCH (p)-[:HAS_CALL]->(call:Call)

            WITH p, coalesce(max(call.created_at), p.created_at) AS last_used

            OPTIONAL MATCH (p)-[:HAS_REQUIREMENT]->(r:Requirement)
                            -[:CURRENT]->(v:RequirementRevision)

            RETURN p.id AS project_id,
                p.name AS project_name,
                r.key AS key,
                v.values AS values

            ORDER BY last_used DESC, project_id

        """, params={"client_id": client_id})

        rows = {}

        for result in results:
            rows.setdefault(result["project_id"], []).append(result)

        projects = []

        for project_id, project_rows in rows.items():

            try:
                memory = self._to_memory(project_rows)
            except ValueError as error:
                # One damaged project shouldn't hide the others.
                print(f"Skipped project {project_id}:", error)
                continue

            if any(memory.model_dump().values()):
                projects.append((project_id, memory))

        return projects

    @staticmethod
    def _to_memory(results):

        data = {
            "project": results[0]["project_name"],
            "objective": None,
            "target_users": [],
            "features": [],
            "platforms": [],
            "integrations": [],
            "constraints": [],
            "preferences": [],
            "budget": None,
            "timeline": None,
            "unresolved_requirements": []
        }

        scalar_fields = {"objective", "budget", "timeline"}

        seen = set()

        for result in results:

            key = result["key"]

            if key is None or key not in data or key == "project":
                continue

            if key in seen:
                raise ValueError(f"Multiple current revisions: {key}")

            seen.add(key)

            values = result["values"] or []

            if key in scalar_fields:

                if len(values) > 1:
                    raise ValueError(f"Invalid scalar requirement: {key}")

                data[key] = values[0] if values else None

            else:
                data[key] = values

        return WorkingMemory.model_validate(data)
    def save_final_memory(
        self,
        client_id,
        project_id,
        call_id,
        memory
    ):

        self.save_session(
            client_id=client_id,
            project_id=project_id,
            call_id=call_id,
            project_name=memory.project
        )

        return self.save_requirements(
            client_id=client_id,
            project_id=project_id,
            call_id=call_id,
            memory=memory
        )
if __name__ == "__main__":

    from working_memory import WorkingMemory

    final_memory = WorkingMemory(
        project="Food Delivery App",
        objective="Build a food delivery application",
        target_users=["College students"],
        features=["Online payments", "Order tracking"],
        platforms=["Android"],
        integrations=["Razorpay"],
        constraints=[],
        preferences=[],
        budget="50000 rupees",
        timeline="3 months",
        unresolved_requirements=[]
    )

    graph = create_graph()

    manager = GraphMemoryManager(graph)

    updated_memory = final_memory.model_copy(
        update={
            "budget": "75000 rupees"
        }
    )

    manager.save_session(
        client_id="relay-test-client-001",
        project_id="relay-test-project-001",
        call_id="relay-test-call-002",
        project_name=updated_memory.project
    )

    result = manager.save_requirements(
        client_id="relay-test-client-001",
        project_id="relay-test-project-001",
        call_id="relay-test-call-002",
        memory=updated_memory
    )

    print(result)

    memory = manager.get_working_memory(
        client_id="relay-test-client-001",
        project_id="relay-test-project-001"
    )

    if memory:
        print(memory.model_dump_json(indent=2))