from pathlib import Path
import sys

MEMORY_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MEMORY_DIR))

from conversation_memory import ConversationMemory
from long_term_memory import save_memory, search_memory


class MemoryManager:
    def __init__(self):
        self.short_term = ConversationMemory(max_messages=4)

    def add_conversation(self, role, content):
        self.short_term.add_message(role, content)

    def save_important_fact(self, memory_id, fact):
        save_memory(memory_id, fact)

    def recall_memory(self, query):
        search_memory(query)

    def show_context(self):
        self.short_term.display_memory()


if __name__ == "__main__":
    manager = MemoryManager()

    manager.add_conversation("user", "My ticket number is 101.")
    manager.add_conversation("assistant", "Your ticket is Open.")
    manager.add_conversation("user", "I have an internet problem.")

    manager.save_important_fact(
        "important_ticket_101",
        "Ticket 101 is about an internet connection problem."
    )

    print("\n--- Short-Term Memory ---")
    manager.show_context()

    print("\n--- Long-Term Memory ---")
    manager.recall_memory("internet problem ticket")
