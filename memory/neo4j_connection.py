import os
import certifi

from dotenv import load_dotenv
from neo4j import TrustCustomCAs
from langchain_neo4j import Neo4jGraph

load_dotenv()


def create_graph():

    return Neo4jGraph(
        url=os.environ["NEO4J_URI"],
        username=os.environ["NEO4J_USERNAME"],
        password=os.environ["NEO4J_PASSWORD"],
        database=os.environ["NEO4J_DATABASE"],
        refresh_schema=False,
        driver_config={
            "encrypted": True,
            "trusted_certificates": TrustCustomCAs(
                certifi.where()
            )
        }
    )


if __name__ == "__main__":

    graph = create_graph()

    print(graph.query("RETURN 1 AS connected"))