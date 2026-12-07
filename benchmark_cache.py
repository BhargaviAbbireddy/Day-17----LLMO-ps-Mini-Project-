
import time

# Simulated Knowledge Base search


def search_kb(query):
    time.sleep(0.5)  # Simulate MCP response delay
    return {
        "result": f"Knowledge Base result for: {query}"
    }


def benchmark_without_cache(query, runs=5):
    start = time.perf_counter()

    for _ in range(runs):
        search_kb(query)

    end = time.perf_counter()

    return (end - start) * 1000


def benchmark_with_cache(query, runs=5):
    cache = {}

    start = time.perf_counter()

    for _ in range(runs):
        key = query.lower().strip()

        if key in cache:
            result = cache[key]
        else:
            result = search_kb(query)
            cache[key] = result

    end = time.perf_counter()

    return (end - start) * 1000


if __name__ == "__main__":

    query = "What is the leave policy?"

    without_cache = benchmark_without_cache(query)
    with_cache = benchmark_with_cache(query)

    time_saved = without_cache - with_cache
    improvement = (time_saved / without_cache) * 100

    print("\n========== CACHE OPTIMIZATION REPORT ==========")

    print(f"Without Cache: {without_cache:.2f} ms")
    print(f"With Cache:    {with_cache:.2f} ms")
    print(f"Time Saved:    {time_saved:.2f} ms")
    print(f"Improvement:   {improvement:.2f}%")

    print("===============================================")
