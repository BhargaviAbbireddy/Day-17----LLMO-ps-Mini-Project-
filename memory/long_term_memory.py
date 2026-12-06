
import chromadb
from pathlib import Path

# Store memory permanently inside the project
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "memory" / "chroma_db"

client = chromadb.PersistentClient(path=str(DB_PATH))

collection = client.get_or_create_collection(
    name="helpdesk_long_term_memory"
)


def save_memory(memory_id, fact):
    """Save an important fact in long-term memory."""
    collection.upsert(
        ids=[memory_id],
        documents=[fact]
    )
    print("Memory saved:", fact)


def search_memory(query):
    """Retrieve similar facts from long-term memory."""
    results = collection.query(
        query_texts=[query],
        n_results=3
    )

    memories = results["documents"][0]

    if not memories:
        print("No related memories found.")
        return

    print("\nRelated memories:")
    for memory in memories:
        print("-", memory)


if __name__ == "__main__":
    save_memory("fact_1", "The user's ticket number is 101.")
    save_memory("fact_2", "Ticket 101 is about an internet connection problem.")
    save_memory("fact_3", "The user prefers simple step-by-step instructions.")

    print("\nSearching long-term memory...")
    search_memory("Which ticket has an internet problem?")
