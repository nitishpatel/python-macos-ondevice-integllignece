#!/usr/bin/env python3
"""
Persistent session demo: uses --serve mode for efficient multi-request usage.

This script demonstrates session management and multiple requests
over a single process instance.
"""

import json
import subprocess
import sys
from pathlib import Path

# Locate the binary (assumes it's built)
BIN = Path(__file__).parent.parent / ".build" / "release" / "python-macos-ondevice-intelligence"

if not BIN.exists():
    print(f"Error: Binary not found at {BIN}", file=sys.stderr)
    print("Please build the project first: swift build -c release", file=sys.stderr)
    sys.exit(1)


def main():
    print("=== FoundationModels CLI Demo (Persistent Session) ===\n")

    # Start the CLI in serve mode
    print("Starting CLI in --serve mode...")
    proc = subprocess.Popen(
        [str(BIN), "--serve"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,  # Line buffered
    )

    def rpc(method, params):
        """Send a request and read the response."""
        req = {"method": method, "params": params}
        req_line = json.dumps(req) + "\n"
        try:
            proc.stdin.write(req_line)
            proc.stdin.flush()
        except BrokenPipeError:
            stderr_output = proc.stderr.read() if proc.stderr else ""
            print(f"[broken pipe] CLI process may have crashed", file=sys.stderr)
            if stderr_output:
                print(f"Stderr: {stderr_output}", file=sys.stderr)
            sys.exit(1)

        # Read one line of response
        line = proc.stdout.readline()
        if not line:
            stderr_output = proc.stderr.read() if proc.stderr else ""
            print("[empty response]", file=sys.stderr)
            if stderr_output:
                print(f"Stderr: {stderr_output}", file=sys.stderr)
            sys.exit(1)

        try:
            resp = json.loads(line.strip())
        except json.JSONDecodeError as e:
            print(f"[bad json] {e}", file=sys.stderr)
            print(f"Raw line: {line}", file=sys.stderr)
            sys.exit(1)

        if resp.get("errorMessage"):
            error_msg = resp["errorMessage"]
            if error_msg and error_msg != "null":
                print(f"[cli error] {error_msg}", file=sys.stderr)
                # Don't exit on error, let caller decide

        return resp

    try:
        # 1. Check availability
        print("1. Checking availability...")
        avail = rpc("checkAvailability", {})
        is_available = avail.get("isAvailable", False)
        print(f"   Available: {is_available}")
        print(f"   Type: {type(is_available).__name__}\n")

        if not is_available:
            print("FoundationModels is not available on this system.", file=sys.stderr)
            print("Requires macOS 26.0 or later.", file=sys.stderr)
            return

        # 2. Create a session
        print("2. Creating session...")
        session_resp = rpc("createSession", {
            "instructions": "You are a helpful assistant that writes concise responses."
        })
        session_id = session_resp.get("sessionId")
        if not session_id or session_id == "null":
            print(f"   Failed to create session: {session_resp.get('errorMessage')}", file=sys.stderr)
            return
        print(f"   Session ID: {session_id}")
        print(f"   Type: {type(session_id).__name__}\n")

        # 3. Text generation with session
        print("3. Text generation (with session)...")
        text_resp = rpc("respondText", {
            "sessionId": session_id,
            "prompt": "What is Swift? Answer in one sentence.",
            "options": {"temperature": 0.5, "maximumResponseTokens": 64}
        })
        content = text_resp.get("content")
        print(f"   Content: {content}")
        print(f"   Type: {type(content).__name__}")
        print(f"   ContentType: {text_resp.get('contentType')}\n")

        # 4. Guided generation with session
        print("4. Guided generation (with session)...")
        guided_resp = rpc("respondGuided", {
            "sessionId": session_id,
            "prompt": (
                "Extract information from:\n"
                "Title: Session Demo; Summary: Testing persistent sessions; "
                "Priority: medium; Tags: demo, session"
            ),
            "options": {"temperature": 0.1, "maximumResponseTokens": 512}
        })
        guided_content = guided_resp.get("content")
        print(f"   Content: {json.dumps(guided_content, indent=2)}")
        print(f"   Type: {type(guided_content).__name__}")
        print(f"   ContentType: {guided_resp.get('contentType')}\n")

        # 5. Dispose session
        print("5. Disposing session...")
        dispose_resp = rpc("disposeSession", {"sessionId": session_id})
        print(f"   OK: {dispose_resp.get('ok')}\n")

        print("=== Demo complete ===")

    finally:
        # Clean up
        proc.stdin.close()
        proc.stdout.close()
        proc.stderr.close()
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    main()

