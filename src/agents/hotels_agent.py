import os
import uuid
from dotenv import load_dotenv
from typing import Annotated
from typing_extensions import TypedDict

from langchain_core.runnables import Runnable
from langchain_core.runnables.config import RunnableConfig
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, AnyMessage
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.message import add_messages
from langgraph.prebuilt import tools_condition, ToolNode
from langgraph.types import Command
from src.utils.help import ChatDeepSeek
from src.prompts.agents_prompts import HOTEL_AGENT_PROMPT
from src.tools.hotels_tools import get_hotel_offers ,search_hotels , tavily_search_tool
from src.utils.help import *
from langchain_groq import ChatGroq
from src.utils.help import ChatOpenRouter
from src.agents.agent_utils import Assistant , State
from src.agents.hotels_cn_agent import hotel_cn_graph
from src.utils.hotel_routing import pick_hotel_agent
load_dotenv()
model_id = os.environ.get("HOTEL_AGENT_MODEL_ID")

tools = [
    get_hotel_offers ,search_hotels , tavily_search_tool
]
 

llm = ChatDeepSeek(model=model_id , temperature=0.8 , max_tokens=8000)
assistant_runnable = HOTEL_AGENT_PROMPT | llm.bind_tools(tools)


    
    
    

hotel_builder = StateGraph(State)
hotel_builder.add_node("assistant", Assistant(assistant_runnable))
hotel_builder.add_node("tools", create_tool_node_with_fallback(tools))

hotel_builder.add_edge(START, "assistant")

hotel_builder.add_conditional_edges(
    "assistant",
    tools_condition, 
)

hotel_builder.add_edge("tools", "assistant")
hotel_builder.set_finish_point("assistant")

hotel_graph = hotel_builder.compile()


def hotel_node(state: State):
    query = ""
    for msg in reversed(state["messages"]):
        if isinstance(msg, HumanMessage):
            query = msg.content if isinstance(msg.content, str) else str(msg.content)
            break
    graph = hotel_cn_graph if pick_hotel_agent(query) == "hotels_cn" else hotel_graph
    results = graph.invoke({"messages": state["messages"]})
    content = results["messages"][-1].content or ""
    return Command(
        update={
            "messages": [
                AIMessage(content=content, name="hotel_node")
            ]
        },
        goto="supervisor"
    )

