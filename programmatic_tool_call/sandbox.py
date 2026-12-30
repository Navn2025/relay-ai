# Start and communicate with external processes like Docker
import subprocess

# Generate unique container names
import uuid

# Serialize and deserialize messages
import json

# Run communication in a separate thread
import threading

# Safely transfer results between threads
import queue

# Read files using filesystem paths
from pathlib import Path

	# Validate and execute registered tools
from tool_execution_bridge import ToolBridge

# We limit individual messages exchanged between the host and container to 64 KiB.
# Without a limit, a generated program could produce extremely large outputs and consume host memory.
MAX_MESSAGE_SIZE = 65536


def run_program(code: str, bridge: ToolBridge):
    # Every program execution gets its own container name. This helps us identify and clean up the correct container.
    name = f"ptc-{uuid.uuid4().hex}"

    runner = Path(__file__).with_name(
        "sandbox_runner.py"
    ).read_text(encoding="utf-8")

    command = [
        "docker", "run", "--rm", "-i",
        "--name", name,
        "--pull", "never",
        "--network", "none",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", "128m",
        "--cpus", "0.5",
        "--pids-limit", "64",
        "--user", "65534:65534",
        "--log-driver", "none",
        "python:3.12-slim",
        "python", "-I", "-B", "-u", "-c", runner
    ]
#     Flag	                                   Meaning
# --rm	                             Automatically remove the container when it exits
# -i	                             Keep standard input open
# --pull never	                     Use an already downloaded image
# --network none	                 Disable external container networking
# --read-only	                     Make the root filesystem read-only
# --cap-drop ALL	                 Remove Linux capabilities
# --security-opt no-new-privileges	 Prevent gaining additional privileges
# --memory 128m	                     Restrict memory
# --cpus 0.5	                     Restrict CPU usage
# --pids-limit 64	                 Limit processes
# --user 65534:65534	             Run as a non-root user
# --log-driver none	                 Disable Docker log storage


# Flag	Meaning
# -I	Enable Python's isolated mode
# -B	Prevent writing .pyc files
# -u	Enable unbuffered output
# -c	Execute Python code supplied as a string



# Popen() starts Docker without waiting for the container to finish.
# This is important because we need to communicate with the container while it is still executing.
# PIPE allows us to read and write process streams from Python.



    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL
    )
# - process.stdin lets the host send messages to the container.
# - process.stdout lets the host receive messages from the container.
# - DEVNULL discards standard error output.

    outcome = queue.Queue(maxsize=1)
# This is a thread-safe queue that transfers the final result from our communication thread to the main thread.

# We need space for only one final outcome: success or failure.

    def send(message):
        data = (json.dumps(message) + "\n").encode("utf-8")

        if len(data) > MAX_MESSAGE_SIZE:
            raise ValueError("Message too large")

        process.stdin.write(data)
        process.stdin.flush()

    def communicate():
        try:
            # First, send the LLM-generated source code to the container.
            send({"code": code})

            for _ in range(20):

                # Continuously wait for messages from the container, with a maximum of 20 messages.
                line = process.stdout.readline(MAX_MESSAGE_SIZE + 1)

                if not line:
                    raise RuntimeError("Sandbox exited unexpectedly")

                if len(line) > MAX_MESSAGE_SIZE:
                    raise ValueError("Message too large")

                message = json.loads(line)

                if message["type"] == "tool_call":

                    if not isinstance(message["name"], str):
                        raise ValueError("Invalid tool name")

                    if not isinstance(message["arguments"], dict):
                        raise ValueError("Invalid arguments")

                    value = bridge.call(
                        message["name"],
                        message["arguments"]
                    )

                    send({"value": value})

                elif message["type"] == "result":
                    outcome.put((True, message["value"]))
                    return

                elif message["type"] == "error":
                    raise RuntimeError(message["message"])

                else:
                    raise ValueError("Unknown message type")

            raise RuntimeError("Message limit exceeded")

        except Exception as error:
            outcome.put((False, str(error)))

    threading.Thread(
        target=communicate,
        daemon=True
    ).start()

    try:
        success, value = outcome.get(timeout=15)

        if not success:
            raise RuntimeError(value)

        return value

    except queue.Empty:
        raise TimeoutError("Sandbox execution timed out") from None

    finally:
        if process.poll() is None:
            process.kill()

        subprocess.run(
            ["docker", "rm", "-f", name],
            capture_output=True,
            timeout=5
        )
from code_generator import generate_code

if __name__ == "__main__":

    allowed_tools = {"get_weather"}

    bridge = ToolBridge(
        allowed_tools=allowed_tools,
        max_calls=5
    )

    code = generate_code(
        "Find the hottest city among Indore, Delhi and Mumbai",
        allowed_tools
    )

    result = run_program(code, bridge)

    print("Generated code:\n", code)
    print("Result:", result)
    print("Tool calls:", bridge.call_count)