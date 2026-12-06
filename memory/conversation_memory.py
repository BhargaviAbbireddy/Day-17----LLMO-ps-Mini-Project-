
class ConversationMemory:
    def __init__(self, max_messages=6):
        self.max_messages = max_messages
        self.messages = []
        self.summary = ""

    def add_message(self, role, content):
        self.messages.append({
            "role": role,
            "content": content
        })

        self.compact_memory()

    def compact_memory(self):
        if len(self.messages) > self.max_messages:
            old_messages = self.messages[:-self.max_messages]

            for message in old_messages:
                self.summary += (
                    f"{message['role']}: {message['content']}\n"
                )

            self.messages = self.messages[-self.max_messages:]

    def get_context(self):
        context = []

        if self.summary:
            context.append({
                "role": "system",
                "content": "Previous conversation summary:\n" + self.summary
            })

        context.extend(self.messages)
        return context

    def display_memory(self):
        print("\nPrevious Conversation Summary:")
        print(self.summary or "No summary available.")

        print("\nRecent Messages:")
        for message in self.messages:
            print(f"{message['role']}: {message['content']}")


if __name__ == "__main__":
    memory = ConversationMemory(max_messages=4)

    memory.add_message("user", "My name is Ravi.")
    memory.add_message("assistant", "Hello Ravi!")
    memory.add_message("user", "I have an internet problem.")
    memory.add_message("assistant", "I can help you.")
    memory.add_message("user", "My ticket number is 101.")
    memory.add_message("assistant", "Ticket 101 is Open.")

    memory.display_memory()
