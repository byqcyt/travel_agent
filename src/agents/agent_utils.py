from typing import TypedDict  , Annotated  
from langchain_core.messages import HumanMessage , AnyMessage , AIMessage , SystemMessage
from langchain_core.runnables import Runnable  , RunnableConfig
from langgraph.graph.message import add_messages 
from src.utils.help import current_datetime_note
from src.utils.memory import memory_note
class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


class Assistant:
    MAX_EMPTY_RETRIES = 3

    def __init__(self, runnable: Runnable):
        self.run = runnable

    def __call__(self, state: State, config=RunnableConfig):
        # Give the model today's date so relative dates ("tomorrow") can be resolved,
        # plus long-term user memories stored across sessions.
        context = [SystemMessage(content=current_datetime_note())]
        mem = memory_note()
        if mem:
            context.append(SystemMessage(content=mem))
        state = {
            **state,
            "messages": context + list(state["messages"]),
        }
        attempts = 0
        while True:
            results = self.run.invoke(state)

            # Check if assistant returned valid output
            if not results.tool_calls and (
                not results.content
                or (isinstance(results.content, list) and not results.content[0].get("text"))
            ):
                if attempts >= self.MAX_EMPTY_RETRIES:
                    return {"messages": [AIMessage(content="Sorry, I couldn't generate a response. Please try again.")]}
                attempts += 1
                message = state["messages"] + [HumanMessage(content="Respond with a real output")]
                state = {**state, "messages": message}
            else:
                break

        return {"messages": [results]}