
import re
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langfuse import get_client
langfuse = get_client()

# Shared state between agents


class AgentState(TypedDict):
    question: str
    worker: str
    result: str


# Researcher worker
def researcher(state: AgentState):

    with langfuse.start_as_current_observation(
        as_type="span",
        name="researcher-agent",
        input={"question": state["question"]}
    ) as span:

        print("Researcher Agent is working...")

        question = state["question"]

        result = {
            "worker": "Researcher",
            "result": f"Research completed for: {question}"
        }

        span.update(output=result)

        return result


# Math worker

def math_worker(state: AgentState):

    with langfuse.start_as_current_observation(
        as_type="span",
        name="math-agent",
        input={"question": state["question"]}
    ) as span:

        print("Math Agent is working...")

        question = state["question"]

        numbers = re.findall(r"\d+(?:\.\d+)?", question)

        if len(numbers) >= 2:
            a = float(numbers[0])
            b = float(numbers[1])
            text = question.lower()

            if "multiply" in text or "multiplied" in text or "times" in text:
                answer = a * b
            elif "add" in text or "sum" in text:
                answer = a + b
            elif "subtract" in text:
                answer = a - b
            elif "divide" in text:
                answer = a / b if b != 0 else "Cannot divide by zero"
            else:
                answer = "Unsupported calculation"

            result = {
                "worker": "Math",
                "result": f"Calculation result: {answer}"
            }

        else:
            result = {
                "worker": "Math",
                "result": "Please provide two numbers for calculation."
            }

        span.update(output=result)

        return result


# Supervisor routing
def supervisor(state: AgentState):

    with langfuse.start_as_current_observation(
        as_type="span",
        name="supervisor-routing",
        input={"question": state["question"]}
    ) as span:

        question = state["question"].lower()

        if any(word in question for word in [
            "calculate", "add", "multiply",
            "divide", "subtract", "sum"
        ]):
            result = {"worker": "Math"}
        else:
            result = {"worker": "Researcher"}

        span.update(output=result)

        return result

# Routing function


def route_worker(state: AgentState):
    return state["worker"]


# Build LangGraph
graph = StateGraph(AgentState)

graph.add_node("supervisor", supervisor)
graph.add_node("researcher", researcher)
graph.add_node("math", math_worker)

graph.set_entry_point("supervisor")

graph.add_conditional_edges(
    "supervisor",
    route_worker,
    {
        "Researcher": "researcher",
        "Math": "math"
    }
)

graph.add_edge("researcher", END)
graph.add_edge("math", END)

app = graph.compile()


# Test questions
if __name__ == "__main__":

    questions = [
        "Research the benefits of artificial intelligence",
        "Calculate 25 multiplied by 4",
        "Explain cloud computing"
    ]

    for question in questions:
        print("\nQuestion:", question)

        result = app.invoke({
            "question": question,
            "worker": "",
            "result": ""
        })

        print("Selected Worker:", result["worker"])
        print("Final Result:", result["result"])
