import tiktoken

encoding = tiktoken.get_encoding("o200k_base")


def count_tokens(messages):

    total = 3

    for message in messages:

        total += 3

        for key, value in message.items():

            if isinstance(value, str):
                total += len(
                    encoding.encode(
                        value,
                        disallowed_special=()
                    )
                )

    return total


if __name__ == "__main__":

    messages = [
        {"role": "user", "content": "I want a food delivery app."}
    ]

    print("Total tokens:", count_tokens(messages))