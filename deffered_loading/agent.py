import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph,START, END,MessagesState
from langgraph.prebuilt import ToolNode
from langchain.tools import tool,ToolRuntime
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from retriever import retrieve_tools
from tools import TOOL_REGISTRY
from typing import Annotated
from operator import add
load_dotenv()

@tool
def search_tools(query:str,runtime:ToolRuntime) -> Command :
    """Discover relevant tools for performing a task."""

    tools = retrieve_tools(query,k=2)

    names = [tool.name for tool in tools]

    return Command(
        update={
            "selected_tool_names":names,
            "messages":[
                ToolMessage(
                    content=f"Discovered tools: {names}",
                    tool_call_id = runtime.tool_call_id
                )
            ]
        }
    )

llm = ChatOpenAI (
    model="openai/gpt-4o-mini",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

class AgentState(MessagesState):
    selected_tool_names:Annotated[list[str],add]



def select_tools(state:AgentState):
    query = state["messages"][-1].content
    tools = retrieve_tools(query,k=2)
    return {
        "selected_tool_names":[tool.name for tool in tools]
    }

def call_model(state : AgentState):
    names = dict.fromkeys(
        state["selected_tool_names"]
    )

    tools =  [search_tools] + [
        TOOL_REGISTRY[name]
        for name in state["selected_tool_names"]
    ]


    model=llm.bind_tools(tools) if tools else llm

    response = model.invoke([
        {
            "role": "system",
            "content": (
                "Discover required tools using search_tools "
                "before performing tasks."
            )
        },
        *state["messages"]
    ])
    return {
        "messages":[response]
    }

def route_agent(state:AgentState):
    calls = state["messages"][-1].tool_calls

    if not calls:
        return END

    allowed = {
        "search_tools",*state["selected_tool_names"]
    }

    for call in calls:
        if call["name"] not in allowed:
            raise ValueError("Tool was not selected")

    return "tools"

builder=StateGraph(AgentState)

# builder.add_node("retrieve_tools",select_tools)
builder.add_node("agent",call_model)
builder.add_node("tools",ToolNode(list(TOOL_REGISTRY.values())))

# builder.add_edge(START,"retrieve_tools")
builder.add_edge(START,"agent")

builder.add_conditional_edges(
    "agent",
    route_agent,
    {"tools":"tools",END:END}
)
builder.add_edge("tools","agent")

graph = builder.compile()

if __name__ == "__main__":
    result = graph.invoke({
        "messages": [
            {
                "role": "user",
                "content": "Find emails from my manager"
            }
        ],
        "selected_tool_names": []
    })

    print(result["messages"][-1].content)