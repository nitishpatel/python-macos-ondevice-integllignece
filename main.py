import json, subprocess

req = {
    "method": "respondText",
    "params": {
        "prompt": "Say hi in one sentence.",
        "options": {"temperature": 0.2, "maximumResponseTokens": 64}
    }
}
session_id = 1
request = {
    "method": "respondGuided",
    "params": {
        "sessionId": session_id,        # or None for a new session
        "prompt": """
            Extract structured fields from the following text:

            Title: FoundationModels CLI
            Summary: A swift CLI that exposes LLMs to Python
            Priority: high
            Tags: swift, python, foundation, guided
        """,
        "options": {
            "temperature": 0.1,
            "maximumResponseTokens": 1024
        }
    }
}

proc = subprocess.run(
    [".build/release/python-macos-ondevice-integllignece"],
    input=(json.dumps(req) + "\n").encode(),
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False
)

resp = json.loads(proc.stdout.decode().splitlines()[-1])

print(resp)
print(resp["content"])
print(type(resp["content"]))

proc = subprocess.run(
    [".build/release/python-macos-ondevice-integllignece"],
    input=(json.dumps(request) + "\n").encode(),
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False
)
resp = json.loads(proc.stdout.decode().splitlines()[-1])
print(resp)
print(resp["content"])
print(type(resp["content"]))
