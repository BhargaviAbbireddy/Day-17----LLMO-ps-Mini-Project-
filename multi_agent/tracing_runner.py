import time
from langfuse import get_client
from multi_agent.supervisor import app

langfuse = get_client()


def run_with_tracing(question):

    with langfuse.start_as_current_observation(
        as_type="span",
        name="multi-agent-request",
        input={"question": question}
    ) as root_span:

        start_time = time.perf_counter()

        result = app.invoke({
            "question": question,
            "worker": "",
            "result": ""
        })

        end_time = time.perf_counter()

        latency_ms = round(
            (end_time - start_time) * 1000, 2
        )

        root_span.update(
            output={
                "worker": result["worker"],
                "result": result["result"],
                "latency_ms": latency_ms
            }
        )

        print("Request Latency:", latency_ms, "ms")

        return result

        # Agent execution span
        with langfuse.start_as_current_observation(
            as_type="agent",
            name=f'{result["worker"]}-agent',
            input={"question": question}
        ) as agent_span:

            agent_span.update(
                output={"result": result["result"]}
            )

        root_span.update(
            output={
                "worker": result["worker"],
                "result": result["result"]
            }
        )

        return result


if __name__ == "__main__":

    questions = [
        "Research the benefits of AI",
        "Calculate 25 multiplied by 4"
    ]

    for question in questions:

        print("\nQuestion:", question)

        result = run_with_tracing(question)

        print("Selected Worker:", result["worker"])
        print("Final Result:", result["result"])

    langfuse.flush()
