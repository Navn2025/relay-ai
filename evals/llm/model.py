import os 
from openai import OpenAI
from dotenv import load_dotenv

from services import LLM_MODEL,SYSTEM_INSTRUCTIONS

load_dotenv()

client=OpenAI(
    api_key=os.environ["OPENROUTER_API_KEY"],
    base_url="https://openrouter.ai/api/v1"
)

def generate_response(user_input:str,model:str=LLM_MODEL)->str:
    response=client.chat.completions.create(
        model=model,
        messages=[
            {"role":"system","content":SYSTEM_INSTRUCTIONS},
            {"role":"system","content":user_input}
        ],
        temperature=0
    )
    return response.choices[0].message.content

def generate_conversation_response(
    history: list[dict],
    model: str = LLM_MODEL
) -> str:
    response = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_INSTRUCTIONS
            },
            *history
        ]
    )

    return response.choices[0].message.content