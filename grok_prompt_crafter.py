#!/usr/bin/env python3
"""Turn a short scene idea into a structured photorealistic image prompt via Grok."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any

import requests

DEFAULT_MODEL = "grok-4.7"
DEFAULT_API_URL = "https://api.x.ai/v1/chat/completions"
DEFAULT_TIMEOUT = 120
API_KEY_ENV = "XAI_API_KEY"

REQUIRED_FIELDS = (
    "subject",
    "pose",
    "clothing_layering",
    "material_contrast",
    "lighting",
    "camera",
    "prompt",
    "negative_prompt",
)

SECTION_TITLES = {
    "subject": "Subject",
    "pose": "Pose",
    "clothing_layering": "Clothing layering",
    "material_contrast": "Material contrast (hard / soft)",
    "lighting": "Lighting",
    "camera": "Camera (angle / lens)",
    "prompt": "Prompt",
    "negative_prompt": "Negative prompt",
}

SYSTEM_PROMPT = """You are a photorealistic image-prompt crafter.

Given a short scene idea, expand it into a structured, production-ready prompt
for a photorealistic image generator.

Rules:
- Keep the result strictly SFW and suitable for a general audience.
- Prefer concrete, observable detail over vague adjectives.
- Describe pose as a clear body action and stance, not a list of mood words.
- Describe clothing as visible layers, outer to inner.
- Pair hard and soft materials (for example a wool coat against rain-slick
  pavement, or a leather bag against a cotton shirt).
- Specify lighting: source, quality, color temperature, and time of day.
- Specify camera: angle, distance or framing, and a plausible lens
  (for example 85mm, f/1.8).
- The "prompt" field must be one coherent paragraph a generator can use as-is.
- The "negative_prompt" field must exclude anime, plastic-looking skin, and
  low-quality artifacts, plus other relevant defects (blur, watermark, extra
  fingers, deformed anatomy, oversharpening).

Return ONLY valid JSON with these exact keys:
{
  "subject": "",
  "pose": "",
  "clothing_layering": "",
  "material_contrast": "",
  "lighting": "",
  "camera": "",
  "prompt": "",
  "negative_prompt": ""
}
"""


class CrafterError(Exception):
    """User-facing error with an exit code."""

    def __init__(self, message: str, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="grok_prompt_crafter",
        description=(
            "Turn a short scene idea into a structured photorealistic "
            "image-generation prompt using the xAI Grok API."
        ),
    )
    parser.add_argument(
        "idea",
        nargs="?",
        help="Short scene idea. If omitted, read --file or stdin.",
    )
    parser.add_argument(
        "-f",
        "--file",
        dest="idea_file",
        metavar="PATH",
        help="Read the scene idea from a text file.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the structured result as JSON instead of readable text.",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Grok model name (default: {DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--api-url",
        default=DEFAULT_API_URL,
        help="Chat completions endpoint (default: xAI OpenAI-compatible URL).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP timeout in seconds (default: {DEFAULT_TIMEOUT}).",
    )
    return parser


def resolve_idea(idea: str | None, idea_file: str | None) -> str:
    sources = [bool(idea), bool(idea_file), not sys.stdin.isatty()]
    if idea and idea_file:
        raise CrafterError("Provide the idea as an argument or --file, not both.")

    if idea_file:
        try:
            with open(idea_file, encoding="utf-8") as handle:
                text = handle.read()
        except OSError as exc:
            raise CrafterError(f"Could not read idea file: {exc}") from exc
    elif idea:
        text = idea
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        raise CrafterError(
            "No scene idea given. Pass one as an argument, use --file, or pipe stdin.",
            exit_code=2,
        )

    text = text.strip()
    if not text:
        raise CrafterError("The scene idea is empty.", exit_code=2)
    return text


def require_api_key() -> str:
    key = os.environ.get(API_KEY_ENV, "").strip()
    if not key:
        raise CrafterError(
            f"Missing API key. Set the {API_KEY_ENV} environment variable. "
            "Create a key at https://console.x.ai/",
            exit_code=2,
        )
    return key


def extract_json_object(text: str) -> dict[str, Any]:
    stripped = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.DOTALL)
    candidate = fenced.group(1) if fenced else stripped
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError:
        start, end = candidate.find("{"), candidate.rfind("}")
        if start == -1 or end <= start:
            raise CrafterError(
                "The model did not return valid JSON.\n--- raw response ---\n" + text
            )
        try:
            data = json.loads(candidate[start : end + 1])
        except json.JSONDecodeError as exc:
            raise CrafterError(
                f"The model did not return valid JSON: {exc}\n"
                f"--- raw response ---\n{text}"
            ) from exc
    if not isinstance(data, dict):
        raise CrafterError("The model JSON was not an object.")
    return data


def normalize_result(data: dict[str, Any]) -> dict[str, str]:
    missing = [key for key in REQUIRED_FIELDS if key not in data]
    if missing:
        raise CrafterError(
            "The model JSON is missing required keys: " + ", ".join(missing)
        )
    return {key: str(data[key]).strip() for key in REQUIRED_FIELDS}


def call_grok(
    idea: str,
    *,
    api_key: str,
    model: str,
    api_url: str,
    timeout: float,
    session: requests.Session | None = None,
) -> dict[str, str]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": idea},
        ],
        "temperature": 0.7,
        "response_format": {"type": "json_object"},
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    http = session or requests
    try:
        response = http.post(api_url, headers=headers, json=payload, timeout=timeout)
    except requests.RequestException as exc:
        raise CrafterError(f"Request to the Grok API failed: {exc}") from exc

    if response.status_code >= 400:
        body = response.text.strip()
        if len(body) > 800:
            body = body[:800] + "…"
        raise CrafterError(
            f"Grok API returned HTTP {response.status_code}.\n{body}"
        )

    try:
        body_json = response.json()
        content = body_json["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise CrafterError(
            "Unexpected API response shape.\n" + response.text[:800]
        ) from exc

    if not isinstance(content, str):
        raise CrafterError("The model response content was not text.")
    return normalize_result(extract_json_object(content))


def format_text(result: dict[str, str]) -> str:
    blocks = []
    for key in REQUIRED_FIELDS:
        blocks.append(f"{SECTION_TITLES[key]}\n{result[key]}")
    return "\n\n".join(blocks)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        idea = resolve_idea(args.idea, args.idea_file)
        api_key = require_api_key()
        result = call_grok(
            idea,
            api_key=api_key,
            model=args.model,
            api_url=args.api_url,
            timeout=args.timeout,
        )
    except CrafterError as exc:
        print(exc, file=sys.stderr)
        return exc.exit_code

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
