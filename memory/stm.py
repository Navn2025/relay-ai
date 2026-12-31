from memory.tokenizer import count_tokens


class ShortTermMemory:

    def __init__(self, token_budget=1000):
        self.token_budget = token_budget

    def split(self, messages):

        instructions = []
        history = list(messages)

        while (
            history
            and isinstance(history[0], dict)
            and history[0].get("role") in ("system", "developer")
        ):
            instructions.append(history.pop(0))

        if any(
            not isinstance(message, dict)
            or message.get("role") not in ("user", "assistant")
            or not isinstance(message.get("content"), str)
            or message.get("tool_calls")
            for message in history
        ):
            return [], [], messages

        groups = group_messages(history)

        retained = []

        for group in reversed(groups):

            candidate = group + retained

            if (
                retained
                and count_tokens(candidate) > self.token_budget
            ):
                break

            retained = candidate

        cutoff = len(history) - len(retained)

        older_messages = history[:cutoff]

        return instructions, older_messages, retained

    def prepare(self, messages):

        instructions, older, recent = self.split(messages)

        return instructions + recent
def group_messages(messages):

    groups = []

    for message in messages:

        if not groups or (
            message["role"] == "user"
            and groups[-1][-1]["role"] == "assistant"
        ):
            groups.append([])

        groups[-1].append(message)

    return groups

if __name__ == "__main__":

    messages = [
        {"role": "system", "content": "You are Relay."},
        {"role": "user", "content": "I need a food delivery app."},
        {"role": "assistant", "content": "Who are your users?"},
        {"role": "user", "content": "College students."},
        {"role": "assistant", "content": "What is your budget?"},
        {"role": "user", "content": "50000 rupees."},
    ]

    stm = ShortTermMemory(100)

    result = stm.prepare(messages)

    for message in result:
        print(message)

    print("Original length:", len(messages))
    print("Optimized length:", len(result))
        