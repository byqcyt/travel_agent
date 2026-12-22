from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
from src.agents.team_agent import final_graph
from src.agents.agent_utils import State
from src.utils.conversation_store import store
from src.utils.memory import remember_async
from langgraph.types import Command
from datetime import datetime, timezone
import traceback
import uuid
from pydantic import BaseModel


class Inputs(BaseModel) : 
    query : str  
    thread_id : str | None = None
router = APIRouter()

AGENT = "team"

@router.post("/search")
async def search_travel(Input : Inputs):
    thread_id = Input.thread_id or str(uuid.uuid4())

    # History is persisted in SQLite, so it survives backend restarts.
    messages = store.load(AGENT, thread_id)
    human_message = HumanMessage(content=Input.query, id=str(uuid.uuid4()))
    messages.append(human_message)

    state = State(messages=messages)
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }
    try:
        result: Command = final_graph.invoke(state, config=config)
    except GraphRecursionError:
        raise HTTPException(
            status_code=503,
            detail="The team agents took too many steps without finishing. Please rephrase or split your question and try again.",
        )
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(
            status_code=503,
            detail=f"Upstream service error ({type(exc).__name__}): {exc}. Please try again.",
        )

    response_message = result["messages"][-1]

    store.append(AGENT, thread_id, human_message)
    store.append(AGENT, thread_id, response_message)

    remember_async(Input.query)

    return {
        "response": response_message.content,
        "agent_id": "team",
        "thread_id": thread_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "messages_count": len(messages) + 1
    }
