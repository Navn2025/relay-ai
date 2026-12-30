from langchain_openai import OpenAIEmbeddings
from tools import TOOL_REGISTRY
import os
from dotenv import load_dotenv
load_dotenv()

embeddings = OpenAIEmbeddings(
    model="openai/text-embedding-3-small",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

# texts = [
#     f"{tool.name}: {tool.description}"
#     for tool in TOOL_REGISTRY.values()
# ]

# vectors = embeddings.embed_documents(texts)

# for text, vector in zip(texts, vectors):
#     print(text)
#     print(vector[:5])
#     print("Dimensions:", len(vector))