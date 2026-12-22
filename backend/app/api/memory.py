from fastapi import APIRouter

from src.utils.conversation_store import store


router = APIRouter()


@router.get("")
def list_memories():
    return {"memories": store.get_memories()}


@router.delete("")
def clear_memories():
    store.clear_memories()
    return {"ok": True, "memories": {}}


@router.delete("/{key}")
def delete_memory(key: str):
    store.delete_memory(key)
    return {"ok": True, "key": key}
