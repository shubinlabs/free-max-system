"""Opt-in live smoke test for the Gemini adapter.

Run from the repository root:
  GEMINI_API_KEY='...' python3 scripts/test_gemini_live.py --allow-cloud

The script sends only the fixed, non-sensitive prompt below. It never prints the API key.
"""
from __future__ import annotations

import argparse
import os
import sys

from freemax.providers import GeminiProvider, ProviderRequest
from freemax.providers.gemini import GeminiProviderError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allow-cloud", action="store_true",
        help="Explicitly approve sending the fixed smoke-test prompt to Google Gemini.",
    )
    args = parser.parse_args()

    if not args.allow_cloud:
        parser.error("Live API use requires the explicit --allow-cloud flag.")
    if not os.getenv("GEMINI_API_KEY", "").strip():
        print("ERROR: GEMINI_API_KEY is not set. Configure it locally; do not commit it.",
              file=sys.stderr)
        return 2

    provider = GeminiProvider()
    request = ProviderRequest(
        prompt="Reply with exactly: FREE MAX Gemini connection OK",
        system_prompt="You are performing a connectivity smoke test. Follow the requested format exactly.",
        max_tokens=32,
        metadata={"allow_cloud": True},
    )
    try:
        response = provider.generate(request)
    except (GeminiProviderError, ValueError) as exc:
        print(f"Gemini smoke test FAILED: {exc}", file=sys.stderr)
        return 1

    print("Gemini smoke test: SUCCESS")
    print(f"Provider: {response.provider}")
    print(f"Model: {response.model}")
    print(f"Response: {response.content}")
    print(f"Usage: {dict(response.usage)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
