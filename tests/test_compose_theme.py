#!/usr/bin/env python3
"""compose-theme 的单元测试。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "compose-theme"



def _child_env(extra=None):
    """子进程强制 UTF-8 输出，避免 Windows 下 cp936 解码导致中文断言失败。"""
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if extra:
        env.update(extra)
    return env
FIXTURES = ROOT / "tests" / "fixtures"
TOKENS = FIXTURES / "tokens"
STRINGERS = FIXTURES / "stringers"


def run(*args):
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=_child_env(),
        cwd=str(ROOT),
        timeout=60,
    )
    return completed.returncode, completed.stdout, completed.stderr


def run_json(*args):
    code, out, err = run(*args, "--json")
    return code, json.loads(out), err


class ComposeThemeTest(unittest.TestCase):
    def test_good_token_generates_theme(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, err = run_json(str(TOKENS / "good-token.json"), "--out", tmp)
            self.assertEqual(code, 0, err)
            self.assertTrue(data["ok"])
            theme = Path(tmp) / "good-token" / "Theme.kt"
            self.assertTrue(theme.is_file())
            source = theme.read_text(encoding="utf-8")
            self.assertIn("package com.androidstack.theme.goodToken", source)
            self.assertIn("lightColorScheme(", source)
            self.assertIn("Color(0xFF145FE4)", source)
            self.assertIn("Typography(", source)
            self.assertIn("Shapes(", source)
            self.assertIn("fun AppTheme(content: @Composable () -> Unit)", source)
            self.assertIn("MaterialTheme(", source)

    def test_json_result_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, _ = run_json(str(TOKENS / "good-token.json"), "--out", tmp)
            self.assertEqual(code, 0)
            self.assertIn("ok", data)
            self.assertIn("results", data)
            result = data["results"][0]
            for key in ("input", "slug", "coverage", "out", "missing", "warnings"):
                self.assertIn(key, result)
            self.assertEqual(result["coverage"], "full")
            self.assertIsInstance(result["missing"], list)

    def test_missing_optional_roles_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, data, _ = run_json(str(TOKENS / "good-token.json"), "--out", tmp)
            missing = data["results"][0]["missing"]
            self.assertIn("colors.background", missing)
            self.assertIn("colors.surfaceTint", missing)
            self.assertIn("typography.bodySmall", missing)
            self.assertNotIn("colors.primary", missing)

    def test_bad_token_missing_color_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, _ = run_json(str(TOKENS / "bad-token.json"), "--out", tmp)
            self.assertEqual(code, 1)
            self.assertFalse(data["ok"])
            self.assertIn("error", data["results"][0])
            self.assertIn("primary", data["results"][0]["error"])
            self.assertFalse((Path(tmp) / "bad-token" / "Theme.kt").exists())

    def test_slug_filename_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, _ = run_json(str(TOKENS / "bad-slug.json"), "--out", tmp)
            self.assertEqual(code, 1)
            self.assertIn("文件名", data["results"][0]["error"])

    def test_min_touch_target_below_48_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, _ = run_json(str(TOKENS / "bad-min-touch.json"), "--out", tmp)
            self.assertEqual(code, 1)
            self.assertIn("minTouchTarget", data["results"][0]["error"])
            self.assertFalse((Path(tmp) / "bad-min-touch" / "Theme.kt").exists())

    def test_stringers_yaml_full_dark(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, err = run_json(
                "--stringers", str(STRINGERS / "yaml" / "DESIGN.md"), "--out", tmp
            )
            self.assertEqual(code, 0, err)
            result = data["results"][0]
            self.assertEqual(result["coverage"], "full")
            self.assertEqual(result["slug"], "fixture-yaml")
            source = (Path(tmp) / "fixture-yaml" / "Theme.kt").read_text(encoding="utf-8")
            self.assertIn("darkColorScheme(", source)
            self.assertIn("Color(0xFF101418)", source)
            self.assertIn("displayLarge = TextStyle(", source)
            self.assertIn("letterSpacing = (-0.4).sp", source)
            self.assertNotIn("typography.displayLarge", result["missing"])

    def test_stringers_prose_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, err = run_json(
                "--stringers", str(STRINGERS / "prose" / "DESIGN.md"), "--out", tmp
            )
            self.assertEqual(code, 0, err)
            result = data["results"][0]
            self.assertEqual(result["coverage"], "partial")
            self.assertTrue(any("typography" in item for item in result["missing"]))
            source = (Path(tmp) / result["slug"] / "Theme.kt").read_text(encoding="utf-8")
            self.assertIn("lightColorScheme(", source)
            self.assertIn("AppTypography", source)
            self.assertGreater(source.count("Color(0xFF"), 5)

    def test_stringers_broken_yaml_falls_back_to_regex(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, err = run_json(
                "--stringers", str(STRINGERS / "broken" / "DESIGN.md"), "--out", tmp
            )
            self.assertEqual(code, 0, err)
            result = data["results"][0]
            self.assertEqual(result["coverage"], "partial")
            self.assertTrue((Path(tmp) / result["slug"] / "Theme.kt").is_file())

    def test_package_prefix_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_json(
                str(TOKENS / "good-token.json"), "--out", tmp, "--package-prefix", "com.acme.ui"
            )
            self.assertEqual(code, 0, err)
            source = (Path(tmp) / "good-token" / "Theme.kt").read_text(encoding="utf-8")
            self.assertIn("package com.acme.ui.goodToken", source)

    def test_directory_input_recurses(self):
        with tempfile.TemporaryDirectory() as tmp:
            source_dir = Path(tmp) / "in"
            source_dir.mkdir()
            base = json.loads((TOKENS / "good-token.json").read_text(encoding="utf-8"))
            for name in ("alpha-theme", "beta-theme"):
                item = dict(base)
                item["slug"] = name
                (source_dir / f"{name}.json").write_text(
                    json.dumps(item, ensure_ascii=False), encoding="utf-8"
                )
            (source_dir / "index.json").write_text('{"styles": []}', encoding="utf-8")
            code, data, err = run_json(str(source_dir), "--out", str(Path(tmp) / "out"))
            self.assertEqual(code, 0, err)
            self.assertEqual(len(data["results"]), 2)
            self.assertEqual({r["slug"] for r in data["results"]}, {"alpha-theme", "beta-theme"})

    def test_stringers_directory_recurses(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, err = run_json("--stringers", str(STRINGERS), "--out", tmp)
            self.assertEqual(code, 0, err)
            self.assertEqual(len(data["results"]), 3)
            coverages = {r["coverage"] for r in data["results"]}
            self.assertEqual(coverages, {"full", "partial"})

    def test_stringers_without_colors_failed_but_continues(self):
        with tempfile.TemporaryDirectory() as tmp:
            designs = Path(tmp) / "designs"
            designs.mkdir()
            (designs / "DESIGN.md").write_text(
                "# 纯文字规范\n\n没有任何十六进制色值。\n", encoding="utf-8"
            )
            out = Path(tmp) / "out"
            code, data, err = run_json(
                str(TOKENS / "good-token.json"),
                "--stringers", str(designs),
                "--out", str(out),
            )
            self.assertEqual(code, 1)
            self.assertFalse(data["ok"])
            self.assertEqual(len(data["results"]), 2)
            failed = [r for r in data["results"] if r.get("coverage") == "failed"]
            self.assertEqual(len(failed), 1)
            self.assertIn("error", failed[0])
            self.assertTrue((out / "good-token" / "Theme.kt").is_file())

    def test_no_input_is_argument_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, _ = run_json("--out", tmp)
            self.assertEqual(code, 2)
            self.assertFalse(data["ok"])


if __name__ == "__main__":
    unittest.main()
