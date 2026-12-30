from tools import  TOOL_REGISTRY
from vector_store import vector_store
def retrieve_tools(query:str,k:int=2):
    documents = vector_store.similarity_search(query=query,k=k)
    selected_tools =[
        TOOL_REGISTRY[doc.metadata["tool_name"]]
        for doc in documents
    ]
    return selected_tools
if __name__ == "__main__":
    tools = retrieve_tools("Find messages from my manager")

    for tool in tools:
        print(tool.name, tool.description)