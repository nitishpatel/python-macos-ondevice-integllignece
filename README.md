# FoundationModels Swift CLI — README

This project provides a **Swift command-line tool** that exposes Apple’s on-device **FoundationModels** to Python through simple JSON requests.
It supports:

* ✅ Text generation (`respondText`)
* ✅ Guided (structured) generation (`respondGuided`)
* ✅ Persistent sessions
* ✅ JSON in / JSON out

---

## Requirements

* macOS **26.0 or later** (required for FoundationModels)
* Swift 5.10+
* Xcode 16+ SDK (or whichever version includes FoundationModels)
* Python 3.9+ (optional)

---

## Build

```bash
swift build -c release
```

The binary will be located at:

```
.build/release/python-macos-ondevice-integllignece
```

---

## Usage (Manual)

### Text mode

```bash
echo '{"method":"respondText","params":{"prompt":"Say hi"}}' \
| .build/release/python-macos-ondevice-integllignece
```

Output:

```json
{
  "content": "Hi!",
  "contentType": "text",
  "errorMessage": null
}
```

---

### Guided mode

```bash
echo '{
  "method": "respondGuided",
  "params": {
    "prompt": "Title: CLI; Summary: Test; Priority: high; Tags: swift, ai"
  }
}' \
| .build/release/python-macos-ondevice-integllignece
```

Output (matches struct in Swift):

```json
{
  "contentType": "json",
  "content": {
    "title": "CLI",
    "summary": "Test",
    "priority": "high",
    "tags": ["swift","ai"]
  },
  "errorMessage": null
}
```

---

## Python Integration

### Start the CLI in persistent mode

```python
import subprocess, json

proc = subprocess.Popen(
    [".build/release/python-macos-ondevice-integllignece", "--serve"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True
)
```

---

### RPC helper

```python
def rpc(req):
    proc.stdin.write(json.dumps(req) + "\n")
    proc.stdin.flush()
    return json.loads(proc.stdout.readline())
```

---

### Example: text response

```python
resp = rpc({
    "method": "respondText",
    "params": {
        "prompt": "Say hi in one sentence."
    }
})
print(resp)
```

---

### Example: guided response

```python
resp = rpc({
    "method": "respondGuided",
    "params": {
        "prompt": "Title: Foo; Summary: Bar; Priority: low; Tags: a, b"
    }
})
print(resp)
```

---

## Supported Methods

### `checkAvailability`

Returns whether FoundationModels is available.

### `createSession`

Creates an LLM session.

### `respondText`

Returns free-form string content.

### `respondGuided`

Returns structured JSON based on the static guided struct defined in Swift.

### `disposeSession`

Releases a session.

---

## Notes

* Guided mode uses a fixed struct in Swift — **not dynamic**.
* To change the JSON structure, you must edit the Swift `Extraction` struct.
* For dynamic schema support, you would need additional Swift code.
