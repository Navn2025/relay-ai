from memory.neo4j_connection import create_graph

graph = create_graph()

result = graph.query("""

    CREATE (c:Client {
        id: "client-001",
        name: "Demo Client"
    })
    RETURN c

""")

print(result)