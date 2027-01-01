class ClientIdentityManager:

    def __init__(self, graph):

        self.graph = graph

    def resolve(self, issuer: str, subject: str):

        if not issuer or not subject:
            raise ValueError("Identity information is required")

        result = self.graph.query("""
            MERGE (i:ClientIdentity {
                issuer: $issuer,
                subject: $subject
            })

            ON CREATE SET
                i.client_id = randomUUID(),
                i.created_at = datetime()

            MERGE (c:Client {
                id: i.client_id
            })

            ON CREATE SET
                c.created_at = datetime()

            MERGE (i)-[:IDENTIFIES]->(c)

            RETURN c.id AS client_id

        """, params={
            "issuer": issuer,
            "subject": subject
        })

        if len(result) != 1:
            raise ValueError("Client identity resolution failed")

        return result[0]["client_id"]


if __name__ == "__main__":

    from memory.neo4j_connection import create_graph

    graph = create_graph()

    try:

        manager = ClientIdentityManager(graph)

        client_1 = manager.resolve(
            issuer="local-demo",
            subject="alice"
        )

        client_2 = manager.resolve(
            issuer="local-demo",
            subject="alice"
        )

        client_3 = manager.resolve(
            issuer="local-demo",
            subject="bob"
        )

        print("Alice:", client_1)
        print("Alice again:", client_2)
        print("Bob:", client_3)

        assert client_1 == client_2
        assert client_1 != client_3

        print("Identity resolution passed")

    finally:
        graph.close()