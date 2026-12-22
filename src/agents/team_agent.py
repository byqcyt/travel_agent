from src.prompts.agents_prompts import COORDINATOR_AGENT_PROMPT
from typing_extensions import TypedDict, Annotated, Literal
from langchain_core.messages import AnyMessage, AIMessage, HumanMessage, SystemMessage
from langgraph.graph.message import add_messages
from langgraph.types import Command
from src.utils.help import ChatDeepSeek
from dotenv import load_dotenv
import os
from langgraph.graph import START, END, StateGraph
from src.agents.flight_agent import flight_node
from src.agents.hotels_agent import hotel_node
from src.agents.destination_agent import destination_node
from src.utils.help import print_event
from src.utils.help import current_datetime_note
from src.utils.memory import memory_note
from langgraph.checkpoint.memory import InMemorySaver
import uuid
from src.utils.help import ChatOpenRouter

load_dotenv()
model_id = os.environ.get("HOTEL_AGENT_MODEL_ID")
llm = ChatDeepSeek(model=model_id, temperature=0.85 , max_tokens=8000)

class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    next: str
    cur_reasoning: str
    query: str
    hops: int

class Router(TypedDict):
    next: Annotated[Literal["flight_agent", "hotel_agent", "destination_agent", "FINISH"], "worker to route to next, or FINISH"]
    reasoning: Annotated[str, "Support proper reasoning for routing to the worker"]

MAX_AGENT_HOPS = 3

AGENT_NODE_TO_ROUTE = {
    "flight_node": "flight_agent",
    "hotel_node": "hotel_agent",
    "destination_node": "destination_agent",
}

DIRECT_ANSWER_PROMPT = (
    "You are a helpful, friendly travel assistant. Answer the user's message directly and concisely. "
    "A current date/time note is given in the system context; rely on it for any date or time question "
    "(e.g. 'what day is today', 'tomorrow', 'this weekend') and never claim you don't know today's date. "
    "You have no tools here, so do not invent flight, hotel or price data; for travel searches, "
    "briefly tell the user what you can help with and ask for the key details."
)


def supervisor_node(state: State) -> Command:
    all_messages = state.get("messages", [])

    # hops counts how many times an agent has been dispatched for this user turn.
    # A new user message resets the count, a re-entry after an agent reply increments it.
    if all_messages and isinstance(all_messages[-1], HumanMessage):
        hops = 1
    else:
        hops = state.get("hops", 0) + 1

    # Extract the latest user query
    query = ""
    for msg in reversed(all_messages):
        if isinstance(msg, HumanMessage):
            query = msg.content
            break

    # Latest reply is background context only, never an answer to the current question.
    previous_reply = ""
    for msg in reversed(all_messages):
        if isinstance(msg, AIMessage) and msg.content:
            previous_reply = msg.content
            break

    # Keep routing context small: the whole transcript makes the router re-dispatch forever.
    routing_messages = [
        SystemMessage(content=COORDINATOR_AGENT_PROMPT),
        SystemMessage(content=current_datetime_note()),
    ]
    mem = memory_note()
    if mem:
        routing_messages.append(SystemMessage(content=mem))
    if previous_reply:
        routing_messages.append(SystemMessage(content=(
            "Background: the most recent message in this conversation (already delivered "
            "to the user, NOT an answer to the current question):\n"
            f"{previous_reply[:1000]}"
        )))
    if query:
        routing_messages.append(HumanMessage(content=query))

    # Hard stop: never loop more than MAX_AGENT_HOPS dispatches per user turn.
    if hops > MAX_AGENT_HOPS:
        print(f"supervisor: hop limit {MAX_AGENT_HOPS} reached, forcing FINISH")
        return Command(
            goto=END,
            update={
                "next": "FINISH",
                "cur_reasoning": f"hop limit {MAX_AGENT_HOPS} reached, forcing FINISH",
                "query": query,
                "hops": hops,
            },
        )

    # DeepSeek is unreliable at raw JSON mode; use tool-calling based structured output.
    structured_llm = llm.with_structured_output(Router, method="function_calling")
    response = structured_llm.invoke(routing_messages)
    next_agent = response["next"]

    print(response)

    # Do not dispatch an agent that already replied in this user turn.
    replied_agents = set()
    for msg in reversed(all_messages):
        if isinstance(msg, HumanMessage):
            break
        if isinstance(msg, AIMessage) and msg.name:
            replied_agents.add(AGENT_NODE_TO_ROUTE.get(msg.name))

    if next_agent != "FINISH" and next_agent in replied_agents:
        print(f"supervisor: {next_agent} already replied this turn, forcing FINISH")
        next_agent = "FINISH"

    # Router says FINISH but no specialist answered this turn (e.g. "what's today's date?")
    # -> answer the user directly instead of echoing their question.
    if next_agent == "FINISH" and not replied_agents:
        answer_messages = [
            SystemMessage(content=DIRECT_ANSWER_PROMPT),
            SystemMessage(content=current_datetime_note()),
        ]
        if mem:
            answer_messages.append(SystemMessage(content=mem))
        if previous_reply:
            answer_messages.append(SystemMessage(content=(
                "Background: the most recent message in this conversation (already delivered "
                f"to the user):\n{previous_reply[:1000]}"
            )))
        answer_messages.append(HumanMessage(content=query))
        answer = llm.invoke(answer_messages)
        reply_text = answer.content or ""
        print("supervisor: answering directly:", reply_text[:120])
        return Command(
            goto=END,
            update={
                "messages": [AIMessage(content=reply_text, name="supervisor")],
                "next": "FINISH",
                "cur_reasoning": response["reasoning"],
                "query": query,
                "hops": hops,
            },
        )

    goto = END if next_agent == "FINISH" else next_agent

    return Command(
        goto=goto,
        update={
            "next": next_agent,
            "cur_reasoning": response["reasoning"],
            "query": query,
            "hops": hops,
        }
    )

builder = StateGraph(State)

builder.add_node("supervisor", supervisor_node)
builder.add_node("flight_agent", flight_node)
builder.add_node("hotel_agent", hotel_node)
builder.add_node("destination_agent", destination_node)  # Added destination agent node

builder.set_entry_point("supervisor")

builder.add_conditional_edges(
    "supervisor",
    lambda state: state["next"],
    {
        "flight_agent": "flight_agent",
        "hotel_agent": "hotel_agent",
        "destination_agent": "destination_agent",  
        "FINISH": END
    }
)

builder.add_edge("flight_agent", "supervisor")
builder.add_edge("hotel_agent", "supervisor")
builder.add_edge("destination_agent", "supervisor")  # Added destination agent return edge

memory = InMemorySaver()

final_graph = builder.compile(checkpointer=memory)

