import json
import sys
from contextlib import redirect_stdout

protocol = sys.stdout

def emit(message):
    protocol.write(json.dumps(message)+"\n")
    protocol.flush()

def call_tool(name:str,arguments:dict):
    emit({
        "type":"tool_call",
        "name":name,
        "arguments":arguments
    })

    response = json.loads(sys.stdin.readline())

    return response["value"]

try:
    payload = json.loads(sys.stdin.readline())

    namespace = {
        "call_tool":call_tool
    }

    with redirect_stdout(sys.stderr):
        exec(payload["code"],namespace)

    emit({
        "type":"result",
        "value":namespace["result"]
    })
except Exception as error:
    emit({
        "type":"error",
        "message":str(error)

    })