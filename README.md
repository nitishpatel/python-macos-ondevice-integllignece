# python-macos-ondevice-intelligence

A Swift command-line tool that exposes Apple's on-device **FoundationModels** (LLM) to Python through simple newline-delimited JSON over stdin/stdout.

## Overview

This tool provides a bridge between Python applications and Apple's [FoundationModels](https://developer.apple.com/documentation/foundationmodels) framework, enabling you to use on-device LLM capabilities from Python scripts. It supports both text generation and guided (structured) generation, with optional session management for efficient multi-request usage.

### Features

- ✅ **Text generation** (`respondText`) — Free-form text responses
- ✅ **Guided generation** (`respondGuided`) — Structured JSON output based on a static schema
- ✅ **Session management** — Create and reuse sessions for context persistence
- ✅ **Simple protocol** — Newline-delimited JSON over stdin/stdout
- ✅ **Availability checking** — Gracefully handles systems without FoundationModels support

## Requirements

- **macOS 26.0 or later** (required for FoundationModels)
- **Swift 5.10+**
- **Xcode 16+ SDK** (or whichever version includes FoundationModels)
- **Python 3.9+** (for examples; the CLI itself is pure Swift)

For more information about FoundationModels, see the [official Apple documentation](https://developer.apple.com/documentation/foundationmodels).

## Installation

### Build from Source

```bash
git clone <repository-url>
cd python-macos-ondevice-intelligence
swift build -c release
```

The binary will be located at:

```
.build/release/python-macos-ondevice-intelligence
```

### Verify Installation

```bash
echo '{"method":"checkAvailability","params":{}}' | .build/release/python-macos-ondevice-intelligence
```

Expected output:

```json
{"isAvailable":true}
```

## Usage

### Command-Line Interface

The CLI accepts JSON requests on stdin and outputs JSON responses on stdout. Each request/response is a single line.

#### Single Request Mode (Default)

Process one request and exit:

```bash
echo '{"method":"respondText","params":{"prompt":"Say hi"}}' | \
  .build/release/python-macos-ondevice-intelligence
```

Output:

```json
{"content":"Hi!","contentType":"text","errorMessage":null}
```

#### Persistent Server Mode (`--serve`)

Process multiple requests, one per line:

```bash
.build/release/python-macos-ondevice-intelligence --serve
```

Then send requests line by line:

```json
{"method":"checkAvailability","params":{}}
{"method":"respondText","params":{"prompt":"Hello"}}
{"method":"respondText","params":{"prompt":"World"}}
```

### Supported Methods

#### `checkAvailability`

Check if FoundationModels is available on this system.

**Request:**
```json
{"method":"checkAvailability","params":{}}
```

**Response:**
```json
{"isAvailable":true}
```

#### `createSession`

Create a persistent session for context management.

**Request:**
```json
{
  "method": "createSession",
  "params": {
    "instructions": "You are a helpful assistant."  // optional
  }
}
```

**Response:**
```json
{"sessionId":"550e8400-e29b-41d4-a716-446655440000","errorMessage":null}
```

#### `respondText`

Generate free-form text content.

**Request:**
```json
{
  "method": "respondText",
  "params": {
    "prompt": "Write a haiku about programming.",
    "sessionId": "550e8400-...",  // optional
    "options": {                   // optional
      "temperature": 0.7,
      "maximumResponseTokens": 64
    }
  }
}
```

**Response:**
```json
{"content":"Code flows like water,\nLogic shapes the digital stream,\nBugs hide in the depths.","contentType":"text","errorMessage":null}
```

#### `respondGuided`

Generate structured JSON based on a predefined schema.

**Request:**
```json
{
  "method": "respondGuided",
  "params": {
    "prompt": "Title: CLI Tool; Summary: A Swift CLI; Priority: high; Tags: swift, ai",
    "sessionId": "550e8400-...",  // optional
    "options": {                   // optional
      "temperature": 0.1,
      "maximumResponseTokens": 512
    }
  }
}
```

**Response:**
```json
{
  "content": {
    "title": "CLI Tool",
    "summary": "A Swift CLI",
    "priority": "high",
    "tags": ["swift", "ai"]
  },
  "contentType": "json",
  "errorMessage": null
}
```

**Note:** The guided schema is **static** and defined in Swift. The current schema includes:
- `title` (String)
- `summary` (String)
- `priority` (String: "low", "medium", or "high")
- `tags` (Array of Strings)

To change the schema, you must modify the `Extraction` struct in `main.swift`.

#### `disposeSession`

Release a session.

**Request:**
```json
{"method":"disposeSession","params":{"sessionId":"550e8400-..."}}
```

**Response:**
```json
{"ok":true}
```

## Python Examples

### Simple One-Off Calls

See `Examples/demo_simple.py` for a complete example that demonstrates:
- Checking availability
- Text generation without sessions
- Guided generation without sessions

Run it:

```bash
python3 Examples/demo_simple.py
```

### Persistent Session Usage

See `Examples/demo_persistent.py` for an example using `--serve` mode:
- Creating a session
- Multiple requests with session context
- Proper cleanup

Run it:

```bash
python3 Examples/demo_persistent.py
```

### Quick Python Integration

```python
import json
import subprocess

BIN = ".build/release/python-macos-ondevice-intelligence"

# Single request
req = {"method": "respondText", "params": {"prompt": "Hello"}}
result = subprocess.run(
    [BIN],
    input=json.dumps(req) + "\n",
    text=True,
    capture_output=True
)
resp = json.loads(result.stdout.strip())
print(resp["content"])

# Persistent mode
proc = subprocess.Popen(
    [BIN, "--serve"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True
)

def rpc(method, params):
    proc.stdin.write(json.dumps({"method": method, "params": params}) + "\n")
    proc.stdin.flush()
    return json.loads(proc.stdout.readline())

resp = rpc("respondText", {"prompt": "Hello"})
print(resp["content"])
```

## Troubleshooting

### FoundationModels Not Available

**Symptom:** `checkAvailability` returns `{"isAvailable": false}`

**Solutions:**
- Ensure you're running macOS 26.0 or later
- Verify that FoundationModels framework is available in your Xcode SDK
- Check that you're building with the correct SDK version

### Empty stdout / No Response

**Symptom:** No output from the CLI

**Possible causes:**
- Invalid JSON input (check with `json.loads()`)
- Process crashed (check stderr)
- Timeout (increase timeout in your Python script)

**Debug:**
```python
result = subprocess.run([BIN], input=json.dumps(req) + "\n", 
                        text=True, capture_output=True)
print("Return code:", result.returncode)
print("Stdout:", result.stdout)
print("Stderr:", result.stderr)
```

### Bad JSON Errors

**Symptom:** `{"errorMessage": "Invalid JSON line"}`

**Solutions:**
- Ensure each request is a single, valid JSON object
- Use `json.dumps()` to serialize requests
- Include a newline (`\n`) after each JSON line
- In `--serve` mode, send one JSON object per line

### Guided Mode Returns Wrong Structure

**Note:** Guided mode uses a **static struct** defined in Swift (`Extraction`). The schema is not dynamic. To change it, edit `main.swift` and rebuild.

Current schema:
```swift
struct Extraction: Codable {
    var title: String
    var summary: String
    var priority: String  // "low", "medium", or "high"
    var tags: [String]
}
```

## Architecture Notes

- **Protocol:** Newline-delimited JSON (NDJSON)
- **Error handling:** All responses include an `errorMessage` field (null on success)
- **Sessions:** Stored in-memory; not persisted across CLI restarts
- **Threading:** Uses DispatchQueue for thread-safe session access
- **Availability:** All FoundationModels code is gated behind `@available(macOS 26.0, *)`

For detailed information about the FoundationModels API, see the [Apple FoundationModels documentation](https://developer.apple.com/documentation/foundationmodels).

## Future Work

Ideas for potential enhancements (not implemented):

- **Dynamic schema guided mode** — Allow Python to specify the JSON schema at runtime
- **Streaming responses** — Support token-by-token streaming for long responses
- **Model selection** — Allow choosing between different FoundationModels variants
- **Session persistence** — Save/load sessions to disk
- **Batch requests** — Process multiple requests in parallel
- **Configuration file** — Support for default options and settings

## License

MIT License — see [LICENSE](LICENSE) for details.

**Important:** This wrapper code is licensed under MIT. However, use of Apple's FoundationModels framework is subject to Apple's terms and conditions, including the Apple Developer Agreement and applicable SDK licenses. Users must comply with Apple's licensing terms when using FoundationModels.

## Contributing

Contributions welcome! Please ensure:
- Code follows Swift style conventions
- All FoundationModels usage is properly gated with `@available(macOS 26.0, *)`
- Examples are tested and documented
- README is updated for any new features
