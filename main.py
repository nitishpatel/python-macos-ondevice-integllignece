#!/usr/bin/env python3
import json, subprocess, sys

BIN = ".build/release/python-macos-ondevice-integllignece"

def call(method, params, timeout=30):
    req = {"method": method, "params": params}
    try:
        p = subprocess.run(
            [BIN],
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
        print(p.stderr or f"[nonzero exit] {p.returncode}", file=sys.stderr)
        sys.exit(1)

    # CLI prints exactly one JSON line
    line = (p.stdout or "").strip().splitlines()[-1] if p.stdout else ""
    if not line:
        print("[empty stdout]\n" + (p.stderr or ""), file=sys.stderr)
        sys.exit(1)

    try:
        resp = json.loads(line)
    except json.JSONDecodeError:
        print("[bad json]\n" + line, file=sys.stderr)
        sys.exit(1)

    if resp.get("errorMessage"):
        print("[cli error] " + str(resp["errorMessage"]), file=sys.stderr)
        sys.exit(1)
    return resp

def main():
    # 1) Text (no session needed)
    input_text = input("Enter query: ")
    text_resp = call("respondText", {
        "prompt": input_text,
        "options": {"temperature": 0.2, "maximumResponseTokens": 64}
    })
    print("TEXT:", text_resp.get("content"))

    # 2) Guided (uses the fixed struct in Swift)
    guided_resp = call("respondGuided", {
        "prompt": (
            "Extract structured fields from the following text:\n\n"
            f"{text_resp.get('content')}\n"
        ),
        "options": {"temperature": 0.1, "maximumResponseTokens": 512}
    })
    print("GUIDED JSON:", guided_resp.get("content"))  # this is a dict

if __name__ == "__main__":
    main()
