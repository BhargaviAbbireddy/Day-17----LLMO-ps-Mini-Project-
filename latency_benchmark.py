
import time
import statistics


def sample_operation():
    # Simulate a lightweight agent operation
    return sum(range(10000))


latencies = []

for i in range(100):
    start = time.perf_counter()

    sample_operation()

    end = time.perf_counter()

    latency_ms = (end - start) * 1000
    latencies.append(latency_ms)


latencies.sort()

avg_latency = statistics.mean(latencies)
p95_index = int(0.95 * len(latencies)) - 1
p95_latency = latencies[p95_index]

print("\n========== LATENCY REPORT ==========")
print(f"Total Requests : {len(latencies)}")
print(f"Average Latency: {avg_latency:.4f} ms")
print(f"P95 Latency    : {p95_latency:.4f} ms")
print(f"Min Latency    : {min(latencies):.4f} ms")
print(f"Max Latency    : {max(latencies):.4f} ms")
print("====================================")
