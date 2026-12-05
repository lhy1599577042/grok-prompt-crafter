"""Local tests that do not call the live Grok API."""

from __future__ import annotations

import json
import os
import unittest
from unittest.mock import MagicMock, patch

import grok_prompt_crafter as crafter


SAMPLE_RESULT = {
    "subject": "A young adult at a rainy city crosswalk at dusk.",
    "pose": "Standing still, weight on one foot, looking down the street.",
    "clothing_layering": "A wool overcoat over a cotton shirt, scarf at the collar.",
    "material_contrast": "Soft wool and cotton against hard wet asphalt and metal poles.",
    "lighting": "Cool dusk sky mixed with warm sodium and LED shop lights.",
    "camera": "Eye-level medium close-up, 85mm lens, f/1.8.",
    "prompt": "Photorealistic dusk street portrait of a young adult at a rainy crosswalk.",
    "negative_prompt": "anime, plastic skin, low quality, blur, watermark, deformed hands",
}


class ResolveIdeaTests(unittest.TestCase):
    def test_idea_argument(self) -> None:
        self.assertEqual(crafter.resolve_idea("  a street portrait  ", None), "a street portrait")

    def test_empty_idea_is_rejected(self) -> None:
        with self.assertRaises(crafter.CrafterError) as ctx:
            crafter.resolve_idea("   ", None)
        self.assertEqual(ctx.exception.exit_code, 2)

    def test_file_idea(self) -> None:
        path = os.path.join(os.path.dirname(__file__), "..", "examples", "street-portrait-dusk.txt")
        text = crafter.resolve_idea(None, path)
        self.assertIn("crosswalk", text)


class ParseTests(unittest.TestCase):
    def test_extracts_fenced_json(self) -> None:
        raw = "```json\n" + json.dumps(SAMPLE_RESULT) + "\n```"
        self.assertEqual(crafter.extract_json_object(raw)["camera"], SAMPLE_RESULT["camera"])

    def test_normalize_rejects_missing_keys(self) -> None:
        with self.assertRaises(crafter.CrafterError):
            crafter.normalize_result({"subject": "only one field"})


class CliTests(unittest.TestCase):
    def test_help(self) -> None:
        parser = crafter.build_parser()
        help_text = parser.format_help()
        self.assertIn("--json", help_text)
        self.assertIn("--model", help_text)
        self.assertIn("XAI", crafter.API_KEY_ENV)

    def test_missing_api_key(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "XAI_API_KEY"}
        with patch.dict(os.environ, env, clear=True):
            code = crafter.main(["a street portrait at dusk"])
        self.assertEqual(code, 2)

    def test_mocked_api_json_output(self) -> None:
        response = MagicMock()
        response.status_code = 200
        response.json.return_value = {
            "choices": [{"message": {"content": json.dumps(SAMPLE_RESULT)}}]
        }
        response.text = json.dumps({"ok": True})

        with patch.dict(os.environ, {"XAI_API_KEY": "test-key-not-real"}):
            with patch("grok_prompt_crafter.requests.post", return_value=response) as post:
                with patch("sys.stdout") as stdout:
                    # Capture print via a list
                    lines: list[str] = []
                    stdout.write = lambda s: lines.append(s) or len(s)
                    # Simpler: use a StringIO below
        from io import StringIO

        buf = StringIO()
        with patch.dict(os.environ, {"XAI_API_KEY": "test-key-not-real"}):
            with patch("grok_prompt_crafter.requests.post", return_value=response) as post:
                with patch("sys.stdout", buf):
                    code = crafter.main(["--json", "A street portrait at dusk"])

        self.assertEqual(code, 0)
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["model"], crafter.DEFAULT_MODEL)
        self.assertEqual(post.call_args.args[0], crafter.DEFAULT_API_URL)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["negative_prompt"], SAMPLE_RESULT["negative_prompt"])
        self.assertEqual(list(parsed.keys()), list(crafter.REQUIRED_FIELDS))


if __name__ == "__main__":
    unittest.main()
