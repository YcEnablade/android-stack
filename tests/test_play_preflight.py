#!/usr/bin/env python3
"""play-preflight 的单元测试。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "play-preflight"



def _child_env(extra=None):
    """子进程强制 UTF-8 输出，避免 Windows 下 cp936 解码导致中文断言失败。"""
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if extra:
        env.update(extra)
    return env
FIXTURES = ROOT / "tests" / "fixtures"
RULES = ROOT / "rules" / "play-preflight-rules.json"


def run(*args, cwd=None):
    """调用 play-preflight，返回 (exit_code, stdout, stderr)。"""
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=_child_env(),
        cwd=str(cwd or ROOT),
        timeout=60,
    )
    return completed.returncode, completed.stdout, completed.stderr


def run_json(*args):
    code, out, err = run(*args, "--json")
    return code, json.loads(out), err


class PlayPreflightTest(unittest.TestCase):
    def test_bad_app_hits_at_least_20_distinct_ids(self):
        code, data, _ = run_json(str(FIXTURES / "bad-app"))
        ids = {item["id"] for item in data["findings"]}
        self.assertGreaterEqual(len(ids), 20)
        self.assertEqual(code, 1)
        self.assertFalse(data["ok"])

    def test_all_30_rules_implemented_and_triggered(self):
        rules = json.loads(RULES.read_text(encoding="utf-8"))["rules"]
        self.assertEqual(len(rules), 30)
        expected = {rule["id"] for rule in rules}
        code, data, _ = run_json(str(FIXTURES / "bad-app"))
        hit = {item["id"] for item in data["findings"]}
        self.assertEqual(hit, expected)
        self.assertEqual(code, 1)

    def test_clean_app_zero_findings(self):
        code, data, _ = run_json(str(FIXTURES / "clean-app"))
        self.assertEqual(data["findings"], [])
        self.assertTrue(data["ok"])
        self.assertEqual(code, 0)
        self.assertEqual(data["exitCode"], 0)

    def test_clean_app_strict_still_zero(self):
        code, out, _ = run(str(FIXTURES / "clean-app"), "--strict", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["findings"], [])

    def test_strict_exit_codes(self):
        normal_code, _, _ = run(str(FIXTURES / "bad-app"))
        strict_code, _, _ = run(str(FIXTURES / "bad-app"), "--strict")
        self.assertEqual(normal_code, 1)
        self.assertEqual(strict_code, 2)

    def test_json_structure(self):
        code, data, _ = run_json(str(FIXTURES / "bad-app"))
        self.assertEqual(code, 1)
        self.assertIn("ok", data)
        self.assertIn("findings", data)
        self.assertIn("counts", data)
        self.assertIn("exitCode", data)
        self.assertEqual(set(data["counts"]), {"CRITICAL", "HIGH", "MEDIUM", "LOW"})
        for finding in data["findings"]:
            for key in ("id", "severity", "file", "line", "message", "fix"):
                self.assertIn(key, finding)
            self.assertIsInstance(finding["line"], int)
        total = sum(data["counts"].values())
        self.assertEqual(total, len(data["findings"]))

    def test_ignore_option(self):
        code, data, _ = run_json(str(FIXTURES / "bad-app"), "--ignore", "PLAY-B09,PLAY-B01")
        ids = {item["id"] for item in data["findings"]}
        self.assertNotIn("PLAY-B09", ids)
        self.assertNotIn("PLAY-B01", ids)
        self.assertGreater(len(ids), 20)

    def test_inline_ignore_comment(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "app" / "src" / "main").mkdir(parents=True)
            (project / "app" / "build.gradle.kts").write_text(
                'android { defaultConfig { targetSdk = 35; versionCode = 1 } }\n',
                encoding="utf-8",
            )
            (project / "app" / "src" / "main" / "AndroidManifest.xml").write_text(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n'
                "    <!-- play-preflight-ignore: PLAY-M01 -->\n"
                '    <application android:usesCleartextTraffic="true" />\n'
                "</manifest>\n",
                encoding="utf-8",
            )
            code, data, _ = run_json(str(project))
            ids = {item["id"] for item in data["findings"]}
            self.assertNotIn("PLAY-M01", ids)

    def test_config_file_ignore(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "app" / "src" / "main").mkdir(parents=True)
            (project / "app" / "build.gradle.kts").write_text(
                'android { defaultConfig { targetSdk = 35; versionCode = 1 } }\n',
                encoding="utf-8",
            )
            (project / "app" / "src" / "main" / "AndroidManifest.xml").write_text(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n'
                '    <application android:usesCleartextTraffic="true" />\n'
                "</manifest>\n",
                encoding="utf-8",
            )
            (project / ".play-preflight.json").write_text(
                json.dumps({"ignore": ["PLAY-M01"], "exclude": ["ignore-me/*"]}),
                encoding="utf-8",
            )
            code, data, _ = run_json(str(project))
            ids = {item["id"] for item in data["findings"]}
            self.assertNotIn("PLAY-M01", ids)

    def test_argument_error_exit_3_with_json(self):
        code, data, _ = run_json("/definitely/not/here")
        self.assertEqual(code, 3)
        self.assertFalse(data["ok"])
        self.assertIn("error", data)
        self.assertEqual(data["exitCode"], 3)

    def test_expo_and_flutter_supported(self):
        for name in ("expo-app", "flutter-app"):
            code, data, _ = run_json(str(FIXTURES / name))
            self.assertIn(code, (1, 2), f"{name} 退出码异常")
            self.assertGreater(len(data["findings"]), 0, f"{name} 应命中规则")


if __name__ == "__main__":
    unittest.main()
