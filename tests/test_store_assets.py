#!/usr/bin/env python3
"""store-assets 的单元测试。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "store-assets"



def _child_env(extra=None):
    """子进程强制 UTF-8 输出，避免 Windows 下 cp936 解码导致中文断言失败。"""
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if extra:
        env.update(extra)
    return env
ASSETS = ROOT / "tests" / "fixtures" / "assets"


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


class StoreAssetsTest(unittest.TestCase):
    def test_good_assets_pass(self):
        code, data, err = run_json(
            str(ASSETS / "good"), "--metadata", str(ASSETS / "metadata-good")
        )
        self.assertEqual(code, 0, err)
        self.assertTrue(data["ok"])
        self.assertEqual(data["findings"], [])
        self.assertGreaterEqual(data["checked"], 8)

    def test_bad_icon_size_detected(self):
        code, data, _ = run_json(str(ASSETS / "bad"))
        self.assertEqual(code, 1)
        rules = {finding["rule"] for finding in data["findings"]}
        self.assertIn("store.icon.size", rules)
        icon_findings = [f for f in data["findings"] if f["rule"] == "store.icon.size"]
        self.assertIn("256", icon_findings[0]["message"])

    def test_bad_screenshot_alpha_and_size(self):
        code, data, _ = run_json(str(ASSETS / "bad"))
        rules = {finding["rule"] for finding in data["findings"]}
        self.assertIn("store.screenshot.alpha", rules)
        self.assertIn("store.screenshot.size", rules)

    def test_bad_feature_graphic_size(self):
        _, data, _ = run_json(str(ASSETS / "bad"))
        feature = [f for f in data["findings"] if f["rule"] == "store.feature.size"]
        self.assertEqual(len(feature), 1)
        self.assertIn("800", feature[0]["message"])
        self.assertIn("1024", feature[0]["message"])

    def test_metadata_title_and_changelog_length(self):
        _, data, _ = run_json(
            str(ASSETS / "bad"), "--metadata", str(ASSETS / "metadata-bad")
        )
        length_findings = [f for f in data["findings"] if f["rule"] == "store.metadata.length"]
        files = {Path(f["file"]).name for f in length_findings}
        self.assertIn("title.txt", files)
        self.assertIn("short_description.txt", files)
        self.assertIn("full_description.txt", files)
        self.assertIn("3.txt", files)

    def test_json_structure(self):
        code, data, _ = run_json(str(ASSETS / "bad"))
        self.assertEqual(code, 1)
        self.assertIn("ok", data)
        self.assertIn("findings", data)
        self.assertIn("checked", data)
        self.assertIsInstance(data["checked"], int)
        for finding in data["findings"]:
            for key in ("file", "rule", "severity", "message", "fix"):
                self.assertIn(key, finding)

    def test_missing_assets_dir_exit_3(self):
        code, data, _ = run_json("/definitely/not/here")
        self.assertEqual(code, 3)
        self.assertFalse(data["ok"])

    def test_missing_metadata_dir_exit_3(self):
        code, data, _ = run_json(str(ASSETS / "good"), "--metadata", "/definitely/not/here")
        self.assertEqual(code, 3)
        self.assertIn("error", data)

    def test_screenshot_count_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "assets"
            shutil.copytree(ASSETS / "good", target)
            for extra in (target / "phoneScreenshots").glob("*.png"):
                pass
            screenshots = sorted((target / "phoneScreenshots").glob("*.png"))
            # 只留一张截图，触发数量规则
            for path in screenshots[1:]:
                path.unlink()
            code, data, _ = run_json(str(target))
            self.assertEqual(code, 1)
            rules = {finding["rule"] for finding in data["findings"]}
            self.assertIn("store.screenshot.count", rules)

    def test_text_output_is_readable(self):
        code, out, _ = run(str(ASSETS / "bad"))
        self.assertEqual(code, 1)
        self.assertIn("修复：", out)
        self.assertIn("store.icon.size", out)


if __name__ == "__main__":
    unittest.main()
