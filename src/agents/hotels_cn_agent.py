"""Chinese hotel specialist agent (CNY by default, web-search reference prices)."""
import os
from dotenv import load_dotenv

from langchain_core.messages import AIMessage
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import tools_condition
from langgraph.types import Command

from src.utils.help import ChatDeepSeek, create_tool_node_with_fallback
from src.prompts.agents_prompts import HOTEL_CN_AGENT_PROMPT
from src.tools.hotels_cn_tools import search_hotels_cn, get_hotel_offers_cn, tavily_search_cn
from src.agents.agent_utils import Assistant, State

load_dotenv()
model_id = os.environ.get("HOTEL_AGENT_MODEL_ID")

tools = [search_hotels_cn, get_hotel_offers_cn, tavily_search_cn]

llm = ChatDeepSeek(model=model_id, temperature=0.6, max_tokens=8000)
assistant_runnable = HOTEL_CN_AGENT_PROMPT | llm.bind_tools(tools)

hotel_cn_builder = StateGraph(State)
hotel_cn_builder.add_node("assistant", Assistant(assistant_runnable))
hotel_cn_builder.add_node("tools", create_tool_node_with_fallback(tools))

hotel_cn_builder.add_edge(START, "assistant")
hotel_cn_builder.add_conditional_edges("assistant", tools_condition)
hotel_cn_builder.add_edge("tools", "assistant")
hotel_cn_builder.set_finish_point("assistant")

hotel_cn_graph = hotel_cn_builder.compile()


def hotel_cn_node(state: State):
    results = hotel_cn_graph.invoke({"messages": state["messages"]})
    content = results["messages"][-1].content or ""
    return Command(
        update={"messages": [AIMessage(content=content, name="hotel_node")]},
        goto="supervisor",
    )
