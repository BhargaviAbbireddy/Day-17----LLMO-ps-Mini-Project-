 
import json
import time
import math
from datetime import datetime
from multi_agent.supervisor import app


def measure_latency(question, runs=20):

    # Warm-up run
    app.invoke({
        "question": question,
        "worker": "",
        "result": ""
    })

    latencies = []

    for _ in range(runs):

        start = time.perf_counter()

        app.invoke({
            "question": question,
            "worker": "",
            "result": ""
        })

        end = time.perf_counter()

        latency_ms = (end - start) * 1000
        latencies.append(latency_ms)

    latencies.sort()

    average = sum(latencies) / len(latencies)

    p95_index = math.ceil(0.95 * len(latencies)) - 1
    p95 = latencies[p95_index]

    return {
        "average_latency_ms": round(average, 3),
        "p95_latency_ms": round(p95, 3),
        "total_runs": runs
    }


report = {
    "date": datetime.now().isoformat(),
    "agents": {
        "Researcher": measure_latency(
            "Research the benefits of AI"
        ),
        "Math": measure_latency(
            "Calculate 25 multiplied by 4"
        )
    }
}

with open("latency_report.json", "w") as file:
    json.dump(report, file, indent=4)

print(json.dumps(report, indent=4))
print("\nDynamic latency report generated successfully!")
