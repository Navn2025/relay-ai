from memory.neo4j_connection import create_graph


CONSTRAINTS = [
    """
    CREATE CONSTRAINT client_id IF NOT EXISTS
    FOR (c:Client)
    REQUIRE c.id IS UNIQUE
    """,

    """
    CREATE CONSTRAINT project_id IF NOT EXISTS
    FOR (p:Project)
    REQUIRE p.id IS UNIQUE
    """,

    """
    CREATE CONSTRAINT call_id IF NOT EXISTS
    FOR (c:Call)
    REQUIRE c.id IS UNIQUE
    """,

    """
    CREATE CONSTRAINT requirement_key IF NOT EXISTS
    FOR (r:Requirement)
    REQUIRE (r.project_id, r.key) IS UNIQUE
    """,

    """
    CREATE CONSTRAINT revision_id IF NOT EXISTS
    FOR (r:RequirementRevision)
    REQUIRE r.id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT client_identity_unique IF NOT EXISTS
    FOR (i:ClientIdentity)
    REQUIRE (i.issuer, i.subject) IS UNIQUE
    """
]


def initialize_schema(graph):

    for query in CONSTRAINTS:
        graph.query(query)

    print("Graph schema initialized successfully")


if __name__ == "__main__":

    graph = create_graph()

    initialize_schema(graph)