#!/usr/bin/env python
"""Second-model review on Anthropic: send our own code/docs to Claude for adversarial critique.

Same job as tools/oai_review.py (same reviewer prompt, same inputs), for when the OpenAI
account is out of credits. Note the tradeoff: this reviewer is the same model family that
wrote the code, so it is an independent read, not a different model's blind spots.

RULES (enforced by convention, not code):
  - Only OUR OWN artifacts (code, design docs, SQL, configs) go through here.
  - NEVER send customer pricing data, deal data, or any third-party confidential data.

Usage:
  python tools/claude_review.py path/to/file.py [more/files ...]
  python tools/claude_review.py --diff
  python tools/claude_review.py --stdin
  python tools/claude_review.py file.py --context "Focus on the allocation math"

Config (in C:\\Pricing-AI\\.env, gitignored; never commit the key):
  ANTHROPIC_API_KEY=sk-ant-...
  ANTHROPIC_REVIEW_MODEL=claude-opus-5-5   # optional
  ANTHROPIC_REVIEW_EFFORT=high             # optional: low | medium | high | xhigh | max
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from oai_review import PROJECT_ROOT, SYSTEM_PROMPT, _load_dotenv, gather_input  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Claude second-model review of our own artifacts.")
    parser.add_argument("paths", nargs="*", help="files to review")
    parser.add_argument("--diff", action="store_true", help="review git diff instead of files")
    parser.add_argument("--stdin", action="store_true", help="review text from stdin")
    parser.add_argument("--context", default="", help="extra instruction for the reviewer")
    args = parser.parse_args()

    _load_dotenv(PROJECT_ROOT / ".env")

    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        print(
            "ERROR: ANTHROPIC_API_KEY not set. Put it in C:\\Pricing-AI\\.env (gitignored):\n"
            "  ANTHROPIC_API_KEY=sk-ant-...\n"
            "Do NOT paste the key into chat.",
            file=sys.stderr,
        )
        return 2

    content = gather_input(args)
    if not content.strip():
        print("ERROR: nothing to review (no files / empty diff / empty stdin).", file=sys.stderr)
        return 2

    try:
        import anthropic
    except ImportError:
        print("ERROR: anthropic package not installed. Run: python -m pip install anthropic", file=sys.stderr)
        return 2

    model = os.environ.get("ANTHROPIC_REVIEW_MODEL", "claude-opus-5-5")
    effort = os.environ.get("ANTHROPIC_REVIEW_EFFORT", "high")
    user_msg = content if not args.context else f"REVIEW FOCUS: {args.context}\n\n{content}"

    client = anthropic.Anthropic()
    try:
        with client.messages.stream(
            model=model,
            max_tokens=64000,
            thinking={"type": "adaptive"},
            output_config={"effort": effort},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_msg}],
        ) as stream:
            resp = stream.get_final_message()
    except anthropic.AuthenticationError:
        print("ERROR: Anthropic rejected the API key.", file=sys.stderr)
        return 1
    except anthropic.RateLimitError as exc:
        print(f"ERROR: rate limited or out of credits ({model}): {exc.message}", file=sys.stderr)
        return 1
    except anthropic.APIStatusError as exc:
        print(f"ERROR calling Anthropic ({model}, HTTP {exc.status_code}): {exc.message}", file=sys.stderr)
        return 1
    except anthropic.APIConnectionError:
        print("ERROR: could not reach the Anthropic API.", file=sys.stderr)
        return 1

    if resp.stop_reason == "refusal":
        print(f"ERROR: the model declined the review ({model}).", file=sys.stderr)
        return 1

    text = "".join(b.text for b in resp.content if b.type == "text")
    print(f"# Claude review ({model}, effort {effort})\n")
    print(text)
    if resp.stop_reason == "max_tokens":
        print("\n(warning: review truncated at max_tokens)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
