#!/usr/bin/env python3
"""
Simple one-off demo: text and guided generation without sessions.

This script demonstrates basic usage of the CLI for single requests.
Each call spawns a new process.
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


def call(method, params, timeout=30):
    """Send a single JSON request and return the response."""
    req = {"method": method, "params": params}
    try:
        p = subprocess.run(
            [str(BIN)],
            input=json.dumps(req) + "\n",
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print(f"[timeout] method={method}", file=sys.stderr)
        sys.exit(1)

    if p.returncode != 0:
        print(f"[nonzero exit] {p.returncode}", file=sys.stderr)
        if p.stderr:
            print(p.stderr, file=sys.stderr)
        sys.exit(1)

    # CLI prints exactly one JSON line
    line = (p.stdout or "").strip().splitlines()[-1] if p.stdout else ""
    if not line:
        print("[empty stdout]", file=sys.stderr)
        if p.stderr:
            print(p.stderr, file=sys.stderr)
        sys.exit(1)

    try:
        resp = json.loads(line)
    except json.JSONDecodeError as e:
        print(f"[bad json] {e}", file=sys.stderr)
        print(f"Raw output: {line}", file=sys.stderr)
        sys.exit(1)

    if resp.get("errorMessage"):
        print(f"[cli error] {resp['errorMessage']}", file=sys.stderr)
        sys.exit(1)

    return resp


def main():
    print("=== FoundationModels CLI Demo (Simple) ===\n")

    # 1. Check availability
    print("1. Checking availability...")
    avail = call("checkAvailability", {})
    is_available = avail.get("isAvailable", False)
    print(f"   Available: {is_available}")
    print(f"   Type: {type(is_available).__name__}\n")

    if not is_available:
        print("FoundationModels is not available on this system.", file=sys.stderr)
        print("Requires macOS 26.0 or later.", file=sys.stderr)
        sys.exit(1)

    # 2. Text generation (one-off, no session)
    print("2. Text generation (no session)...")
    text_resp = call("respondText", {
        "prompt": "Write a haiku about programming.",
        "options": {"temperature": 0.7, "maximumResponseTokens": 64}
    })
    content = text_resp.get("content")
    print(f"   Content: {content}")
    print(f"   Type: {type(content).__name__}")
    print(f"   ContentType: {text_resp.get('contentType')}\n")

    # 3. Guided generation (one-off, no session)
    print("3. Guided generation (no session)...")
    guided_resp = call("respondGuided", {
        "prompt": (
            "Extract structured information from:\n"
            f"Title: CLI Tool; Summary: A Swift CLI for FoundationModels; "
            f"Priority: high; Tags: swift, ai, cli"
        ),
        "options": {"temperature": 0.1, "maximumResponseTokens": 512}
    })
    guided_content = guided_resp.get("content")
    print(f"   Content: {json.dumps(guided_content, indent=2)}")
    print(f"   Type: {type(guided_content).__name__}")
    print(f"   ContentType: {guided_resp.get('contentType')}\n")

    print("=== Demo complete ===")


if __name__ == "__main__":
    main()

