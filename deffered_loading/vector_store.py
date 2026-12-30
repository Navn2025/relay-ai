from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore

from embeddings import embeddings
from tools import TOOL_REGISTRY

documents= [
    Document(
        page_content=f"{tool.name} : {tool.description}",
        metadata={"tool_name":tool.name}
    )
    for tool in TOOL_REGISTRY.values()
]

vector_store= QdrantVectorStore.from_documents(
    documents=documents,
    embedding=embeddings,
    location=":memory:",
    collection_name="tools"
)