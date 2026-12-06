
import re
from typing import TypedDict
from langgraph.graph import StateGraph, END


# Shared state between agents
class AgentState(TypedDict):
    question: str
    worker: str
    result: str


# Researcher worker
def researcher(state: AgentState):
    print("Researcher Agent is working...")

    question = state["question"]

    return {
        "worker": "Researcher",
        "result": f"Research completed for: {question}"
    }


# Math worker


def math_worker(state: AgentState):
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

        return {
            "worker": "Math",
            "result": f"Calculation result: {answer}"
        }

    return {
        "worker": "Math",
        "result": "Please provide two numbers for calculation."
    }


# Supervisor routing
def supervisor(state: AgentState):
    question = state["question"].lower()

    if any(word in question for word in ["calculate", "add", "multiply", "divide", "subtract", "sum"]):
        return {"worker": "Math"}

    return {"worker": "Researcher"}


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
