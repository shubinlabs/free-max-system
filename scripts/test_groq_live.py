"""Opt-in live smoke test for the Groq adapter.

Run from the repository root:
  python3 scripts/test_groq_live.py --allow-cloud

The script sends one fixed, non-sensitive prompt. It never prints the API key.
"""
from __future__ import annotations

import argparse
import os
import sys

from freemax.providers import GroqProvider, ProviderRequest
from freemax.providers.groq import GroqProviderError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allow-cloud", action="store_true",
        help="Explicitly approve sending the fixed smoke-test prompt to Groq.",
    )
    parser.add_argument("--model", default=None, help="Optional Groq model ID.")
    args = parser.parse_args()

    if not args.allow_cloud:
        parser.error("Live API use requires the explicit --allow-cloud flag.")
    if not os.getenv("GROQ_API_KEY", "").strip():
        print(
            "ERROR: GROQ_API_KEY is not set. Configure it locally; "
            "do not paste it into chat or commit it.",
            file=sys.stderr,
        )
        return 2

    provider = GroqProvider()
    request = ProviderRequest(
        prompt="Reply with exactly: FREE MAX Groq connection OK",
        system_prompt="You are performing a connectivity smoke test. Follow the requested format exactly.",
        model=args.model,
        max_tokens=256,
        metadata={"allow_cloud": True},
    )
    try:
        response = provider.generate(request)
    except (GroqProviderError, ValueError) as exc:
        print(f"Groq smoke test FAILED: {exc}", file=sys.stderr)
        return 1

    print("Groq smoke test: SUCCESS")
    print(f"Provider: {response.provider}")
    print(f"Model served: {response.model}")
    print(f"Response: {response.content}")
    print(f"Usage: {dict(response.usage)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
