import json
import tiktoken


CONTEXT_BUDGET = 2000

encoding = tiktoken.get_encoding("o200k_base")


def is_plain_user_message(message):

    return (
        isinstance(message, dict)
        and set(message.keys()) == {"role", "content"}
        and message["role"] == "user"
        and isinstance(message["content"], str)
    )


def merge_user_messages(messages):

    merged = []

    for message in messages:

        if (
            merged
            and is_plain_user_message(message)
            and is_plain_user_message(merged[-1])
        ):

            merged[-1]["content"] += "\n" + message["content"]

        else:

            merged.append(
                message.copy()
                if isinstance(message, dict)
                else message
            )

    return merged


def count_tokens(messages):

    total = 3

    for message in messages:

        total += 3

        text = json.dumps(
            message,
            ensure_ascii=False,
            default=str
        )

        total += len(
            encoding.encode(
                text,
                disallowed_special=()
            )
        )

    return total