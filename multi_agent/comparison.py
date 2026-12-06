
import time


def single_agent(question):
    start = time.time()

    result = f"Single agent handled: {question}"

    latency = time.time() - start
    return result, latency


def multi_agent(question):
    start = time.time()

    if "calculate" in question.lower():
        worker = "Math Agent"
    else:
        worker = "Researcher Agent"

    result = f"{worker} handled: {question}"

    latency = time.time() - start
    return result, latency


if __name__ == "__main__":
    question = "Calculate 25 multiplied by 4"

    single_result, single_time = single_agent(question)
    multi_result, multi_time = multi_agent(question)

    print("Single Agent Result:", single_result)
    print("Single Agent Latency:", round(single_time, 6))

    print("\nMulti-Agent Result:", multi_result)
    print("Multi-Agent Latency:", round(multi_time, 6))

    print("\nComparison:")
    print("Single Agent: Simple architecture and lower coordination overhead.")
    print("Multi-Agent: Specialized workers but more coordination complexity.")
