#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts/palette 的测试：seed→24 色、退出码、--contrast、--style-out 与 compose-theme 联动。

测试不联网；node 缺失时整类 skip。
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PALETTE = ROOT / "scripts" / "palette"



def _child_env(extra=None):
    """子进程强制 UTF-8 输出，避免 Windows 下 cp936 解码导致中文断言失败。"""
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if extra:
        env.update(extra)
    return env
COMPOSE = ROOT / "scripts" / "compose-theme"

COLOR_ROLES = [
    "primary", "onPrimary", "primaryContainer", "onPrimaryContainer",
    "secondary", "onSecondary", "secondaryContainer", "onSecondaryContainer",
    "tertiary", "onTertiary", "tertiaryContainer", "onTertiaryContainer",
    "error", "onError", "surface", "onSurface",
    "surfaceVariant", "onSurfaceVariant", "outline", "outlineVariant",
    "scrim", "inverseSurface", "inverseOnSurface", "inversePrimary",
]


def node_available():
    node = shutil.which("node")
    if not node:
        return False
    try:
        out = subprocess.run([node, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=_child_env(), timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return False
    match = re.match(r"^v(\d+)\.", (out.stdout or "").strip())
    return out.returncode == 0 and bool(match) and int(match.group(1)) >= 18


def run_palette(*args, env=None):
    """跑 palette，返回 (exit_code, stdout, stderr)。"""
    proc = subprocess.run(
        [sys.executable, str(PALETTE), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        env=_child_env(env), cwd=str(ROOT),
    )
    return proc.returncode, proc.stdout, proc.stderr


@unittest.skipUnless(node_available(), "需要 node >= 18（scripts/palette 的运行时依赖）")
class PaletteTest(unittest.TestCase):
    def test_json_has_24_roles_in_both_modes(self):
        code, out, err = run_palette("--seed", "#6750A4", "--json")
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertTrue(data["ok"])
        self.assertEqual(data["seed"], "#6750A4")
        self.assertEqual(data["mode"], "both")
        for mode in ("light", "dark"):
            self.assertEqual(set(data["colors"][mode]), set(COLOR_ROLES))
            for role, value in data["colors"][mode].items():
                self.assertRegex(value, r"^#[0-9A-F]{6}$", f"{mode}.{role} 颜色格式不对")

    def test_primary_matches_official_tonal_spot(self):
        code, out, _ = run_palette("--seed", "#6750A4", "--json")
        self.assertEqual(code, 0)
        colors = json.loads(out)["colors"]
        # 与官方 @material/material-color-utilities 0.4.0 的 SchemeTonalSpot 逐值一致。
        self.assertEqual(colors["light"]["primary"], "#65558F")
        self.assertEqual(colors["dark"]["primary"], "#CFBDFE")
        self.assertEqual(colors["light"]["surface"], "#FDF7FF")

    def test_seed_forms_equivalent(self):
        code1, out1, _ = run_palette("--seed", "#F00", "--json")
        code2, out2, _ = run_palette("--seed", "#ff0000", "--json")
        self.assertEqual((code1, code2), (0, 0))
        self.assertEqual(json.loads(out1)["colors"], json.loads(out2)["colors"])

    def test_mode_light_only(self):
        code, out, _ = run_palette("--seed", "#6750A4", "--mode", "light", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(set(data["colors"]), {"light"})
        self.assertEqual(len(data["colors"]["light"]), 24)

    def test_invalid_seed_exit_3_with_json(self):
        code, out, err = run_palette("--seed", "zzz", "--json")
        self.assertEqual(code, 3)
        data = json.loads(out)
        self.assertFalse(data["ok"])
        self.assertEqual(data["exitCode"], 3)
        self.assertIn("种子色", data["error"])

    def test_missing_seed_exit_3(self):
        code, _, err = run_palette("--json")
        self.assertEqual(code, 3)
        self.assertIn("--seed", err)

    def test_node_missing_exit_3(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "bin"
            empty.mkdir()
            env = dict(os.environ)
            env["PATH"] = str(empty)
            code, out, err = run_palette("--seed", "#6750A4", "--json", env=env)
        self.assertEqual(code, 3)
        data = json.loads(out)
        self.assertFalse(data["ok"])
        self.assertIn("node", data["error"])

    def test_contrast_pairs_pass(self):
        code, out, _ = run_palette("--seed", "#6750A4", "--contrast", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(len(data["contrast"]), 6)  # 2 模式 × 3 对
        for item in data["contrast"]:
            self.assertGreaterEqual(item["ratio"], 4.5, item)
            self.assertTrue(item["pass"])

    def test_contrast_warn_exit_1(self):
        code, out, _ = run_palette("--seed", "#6750A4", "--tone", "60", "--contrast", "--json")
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertFalse(data["ok"])
        warned = [item for item in data["contrast"] if not item["pass"]]
        self.assertTrue(warned)
        self.assertIn("onPrimary/primary", {item["pair"] for item in warned})
        # 对比度只报警，不改颜色。
        self.assertEqual(data["colors"]["light"]["primary"], "#9887C5")

    def test_scheme_options(self):
        primaries = set()
        for scheme in ("tonal-spot", "content", "fidelity"):
            code, out, err = run_palette("--seed", "#6750A4", "--scheme", scheme, "--json")
            self.assertEqual(code, 0, f"{scheme}: {err}")
            data = json.loads(out)
            self.assertEqual(data["scheme"], scheme)
            self.assertEqual(set(data["colors"]["light"]), set(COLOR_ROLES))
            primaries.add(data["colors"]["light"]["primary"])
        self.assertGreaterEqual(len(primaries), 2)

    def test_style_out_then_compose_theme_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            style = Path(tmp) / "seed-6750a4.json"
            code, out, err = run_palette("--seed", "#6750A4", "--style-out", str(style), "--json")
            self.assertEqual(code, 0, err)
            payload = json.loads(out)
            self.assertEqual(payload["styleOut"], str(style))
            tokens = json.loads(style.read_text(encoding="utf-8"))
            self.assertEqual(tokens["slug"], "seed-6750a4")
            self.assertEqual(tokens["mode"], "light")
            self.assertEqual(set(tokens["colors"]), set(COLOR_ROLES))
            baseline = json.loads((ROOT / "styles" / "m3-baseline.json").read_text(encoding="utf-8"))
            self.assertEqual(set(tokens["typography"]), set(baseline["typography"]))
            self.assertEqual(len(tokens["typography"]), 9)
            self.assertGreaterEqual(tokens["spacing"]["minTouchTarget"], 48)

            themes = Path(tmp) / "themes"
            proc = subprocess.run(
                [sys.executable, str(COMPOSE), str(style), "--out", str(themes), "--json"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                env=_child_env(), cwd=str(ROOT),
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            result = json.loads(proc.stdout)["results"][0]
            self.assertEqual(result["coverage"], "full", result)
            self.assertTrue((themes / "seed-6750a4" / "Theme.kt").is_file())

    def test_style_out_bad_filename_exit_3_and_no_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            style = Path(tmp) / "Bad_Name.json"
            code, out, err = run_palette("--seed", "#6750A4", "--style-out", str(style), "--json")
            self.assertEqual(code, 3)
            self.assertFalse(json.loads(out)["ok"])
            self.assertFalse(style.exists())
            self.assertIn("kebab", err)

    def test_text_report(self):
        code, out, _ = run_palette("--seed", "#6750A4")
        self.assertEqual(code, 0)
        self.assertIn("#6750A4", out)
        self.assertIn("tonal-spot", out)
        self.assertIn("primary", out)
        self.assertNotIn('"colors"', out)


    def test_vendor_budget_under_80kb(self):
        """vendor 只含 8 个 .js 且在 80KB 预算内；LICENSE/VERSION.md 齐全。"""
        vendor = ROOT / "vendor" / "material-color-utilities"
        js_files = sorted(vendor.rglob("*.js"))
        self.assertEqual(len(js_files), 8, [p.name for p in js_files])
        total = sum(p.stat().st_size for p in js_files)
        self.assertLessEqual(total, 80 * 1024, f"vendor .js 共 {total} B，超出 80KB 预算")
        self.assertTrue((vendor / "LICENSE").is_file())
        self.assertTrue((vendor / "VERSION.md").is_file())


if __name__ == "__main__":
    unittest.main()
