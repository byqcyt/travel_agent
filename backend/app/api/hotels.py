from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage
from src.agents.hotels_agent import hotel_graph
from src.agents.hotels_cn_agent import hotel_cn_graph
from src.utils.hotel_routing import pick_hotel_agent
from src.agents.agent_utils import State
from src.utils.conversation_store import store
from src.utils.memory import remember_async
from datetime import datetime, timezone
import traceback
import uuid
from pydantic import BaseModel


class Inputs(BaseModel) : 
    query : str  
    thread_id : str | None = None
    
    
router = APIRouter()

AGENT = "hotels"

@router.post("/search")
async def search_hotels(input:Inputs):
    thread_id = input.thread_id or str(uuid.uuid4())

    messages = store.load(AGENT, thread_id)
    human_message = HumanMessage(content=input.query, id=str(uuid.uuid4()))
    messages.append(human_message)

    state = State(messages=messages)
    use_cn = pick_hotel_agent(input.query) == "hotels_cn"
    try:
        result = (hotel_cn_graph if use_cn else hotel_graph).invoke(state)
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(
            status_code=503,
            detail=f"Upstream service error ({type(exc).__name__}): {exc}. Please try again.",
        )

    response_message = result["messages"][-1]

    store.append(AGENT, thread_id, human_message)
    store.append(AGENT, thread_id, response_message)

    remember_async(input.query)

    return {
        "response": response_message.content,
        "agent_id": "hotels_cn" if use_cn else "hotel",
        "thread_id": thread_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "messages_count": len(messages) + 1
    }
