"""文档与规则的一致性测试：防止 references / SKILL.md / rules JSON 三处走样。

覆盖：
1. `rules/play-preflight-rules.json` 30 条与 `references/preflight.md` 的 ID / severity / 标题逐字同序。
2. `skills/android-stack/SKILL.md` 里提到的每个 `references/*.md` 真实存在（路由表与延伸文档不能指向空气）。
3. SKILL.md 的七轨路由表恰好 7 行，且编号 1–7 连续。
4. 仓库内配套里提到的 scripts/ 与 styles/ 路径存在。
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "android-stack"
REF_DIR = SKILL_DIR / "references"
RULES_JSON = ROOT / "rules" / "play-preflight-rules.json"
PREFLIGHT_MD = REF_DIR / "preflight.md"
SKILL_MD = SKILL_DIR / "SKILL.md"
README_MD = ROOT / "README.md"
HANDOFF_MD = ROOT / "docs" / "handoff.md"
DESIGN_MD = REF_DIR / "design.md"
STYLES_DIR = ROOT / "styles"

# `### PLAY-B01 · HIGH · targetSdk 低于 Play 当前要求`
RULE_HEADING = re.compile(r"^### (PLAY-[A-Z]\d{2}) · (HIGH|MEDIUM|LOW|CRITICAL) · (.+?)\s*$")
ROUTE_ROW = re.compile(r"^\|\s*(\d+)\s*\|")
REF_MENTION = re.compile(r"`(references/[a-z-]+\.md)`")


class RulesAlignmentTest(unittest.TestCase):
    def setUp(self) -> None:
        self.rules = json.loads(RULES_JSON.read_text(encoding="utf-8"))["rules"]
        self.matched = [
            (m.group(1), m.group(2), m.group(3))
            for line in PREFLIGHT_MD.read_text(encoding="utf-8").splitlines()
            if (m := RULE_HEADING.match(line))
        ]

    def test_rules_json_has_30_entries(self) -> None:
        self.assertEqual(len(self.rules), 30, "rules JSON 应恰好 30 条")

    def test_preflight_md_has_30_headings(self) -> None:
        self.assertEqual(len(self.matched), 30, "preflight.md 应恰好 30 个小节")

    def test_id_severity_title_match_in_order(self) -> None:
        for expected, actual in zip(self.rules, self.matched):
            want = (expected["id"], expected["severity"], expected["title"])
            self.assertEqual(
                want, actual, f"第 {self.matched.index(actual) + 1} 条不一致：JSON {want} vs md {actual}"
            )

    def test_rule_ids_unique(self) -> None:
        ids = [r["id"] for r in self.rules]
        self.assertEqual(len(ids), len(set(ids)), f"规则 ID 重复：{ids}")

    def test_severity_values_legal(self) -> None:
        for rule in self.rules:
            self.assertIn(rule["severity"], {"HIGH", "MEDIUM", "LOW", "CRITICAL"}, rule["id"])


class SkillDocAlignmentTest(unittest.TestCase):
    def setUp(self) -> None:
        self.text = SKILL_MD.read_text(encoding="utf-8")

    def test_all_mentioned_references_exist(self) -> None:
        missing = [ref for ref in sorted(set(REF_MENTION.findall(self.text))) if not (SKILL_DIR / ref).exists()]
        self.assertEqual(missing, [], f"SKILL.md 指向了不存在的 reference：{missing}")

    def test_route_table_has_7_rows(self) -> None:
        rows = [int(m.group(1)) for line in self.text.splitlines() if (m := ROUTE_ROW.match(line))]
        self.assertEqual(rows, [1, 2, 3, 4, 5, 6, 7], f"七轨路由表编号异常：{rows}")

    def test_every_reference_is_referenced_by_skill(self) -> None:
        mentioned = set(REF_MENTION.findall(self.text))
        on_disk = {f"references/{p.name}" for p in REF_DIR.glob("*.md")}
        orphans = sorted(on_disk - mentioned)
        self.assertEqual(orphans, [], f"这些 reference 没被 SKILL.md 引用：{orphans}")


class RepoLayoutTest(unittest.TestCase):
    def test_scripts_and_styles_exist(self) -> None:
        self.assertTrue((ROOT / "scripts" / "play-preflight").is_file())
        self.assertTrue((ROOT / "scripts" / "compose-theme").is_file())
        self.assertTrue((ROOT / "scripts" / "store-assets").is_file())
        self.assertTrue(
            (ROOT / "scripts" / "compile-themes").is_file(),
            "scripts/compile-themes 是 Theme.kt 编译校验入口，删了 CI 的 theme-compile job 会红",
        )
        self.assertGreaterEqual(len(list((ROOT / "styles").glob("*.json"))), 8)

    def test_ci_keeps_theme_compile_job(self) -> None:
        """编译校验必须留在 CI 里：job 被删或不再调用脚本都算退化。"""
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("theme-compile:", ci, "CI 缺少 theme-compile job")
        self.assertIn("scripts/compile-themes", ci, "CI 没有调用 scripts/compile-themes")

    def test_readme_mentions_core_entrypoints(self) -> None:
        text = README_MD.read_text(encoding="utf-8")
        for needle in ("scripts/play-preflight", "scripts/compose-theme", "styles/", "skills/android-stack"):
            self.assertIn(needle, text, f"README 缺少入口：{needle}")


OFFICIAL_REFS_MD = ROOT / "docs" / "official-refs.md"
HANDOFF_MD = ROOT / "docs" / "handoff.md"
NEW_DOCS = ("handoff.md", "official-refs.md", "perf-baseline.md", "aso-experiments.md")
RULE_ID = re.compile(r"PLAY-[A-Z]\d{2}")
URL_IN_REF = re.compile(r"https://[^\s)>\]]+")


class HandoffAndReferencesTest(unittest.TestCase):
    def test_new_docs_exist_and_not_empty(self) -> None:
        for name in NEW_DOCS:
            p = ROOT / "docs" / name
            self.assertTrue(p.is_file(), f"缺少文档：docs/{name}")
            self.assertGreater(len(p.read_text(encoding="utf-8")), 500, f"docs/{name} 内容过短")

    def test_handoff_is_reachable_and_actionable(self) -> None:
        """交接书必须能被电脑端直接照着做：含待办队列、验收命令、真机/编译锚点。"""
        text = HANDOFF_MD.read_text(encoding="utf-8")
        for needle in ("P0", "P1", "scripts/fps-collect.sh", "docs/perf-baseline.md", "python3 -m unittest"):
            self.assertIn(needle, text, f"handoff.md 缺少：{needle}")
        readme = README_MD.read_text(encoding="utf-8")
        self.assertIn("docs/handoff.md", readme, "README 未链接交接书")

    def test_official_refs_cover_all_rules(self) -> None:
        """30 条规则的官方依据必须覆盖全，且每条要么有 URL，要么显式标注无公开条目。"""
        rules = json.loads(RULES_JSON.read_text(encoding="utf-8"))["rules"]
        text = OFFICIAL_REFS_MD.read_text(encoding="utf-8")
        ids_in_ref = set(RULE_ID.findall(text))
        want = {r["id"] for r in rules}
        self.assertEqual(sorted(ids_in_ref), sorted(want), f"official-refs 与规则 ID 不一致：缺 {want - ids_in_ref}，多 {ids_in_ref - want}")
        for line in text.splitlines():
            if not RULE_ID.match(line.lstrip()):
                continue
            self.assertTrue(URL_IN_REF.search(line) or "无官方" in line, f"条目缺官方 URL 也未注明：{line}")


    def test_style_count_consistent(self) -> None:
        """风格数量在 styles/ 与各处文档里必须一致（新增风格时同步改计数，别让首页说 8 套）。"""
        style_files = sorted(p for p in STYLES_DIR.glob("*.json") if p.name != "index.json")
        count = len(style_files)
        index = json.loads((STYLES_DIR / "index.json").read_text(encoding="utf-8"))["styles"]
        self.assertEqual(len(index), count, f"index.json 列了 {len(index)} 套，styles/ 实际 {count} 套")
        needles = {
            SKILL_MD: f"{count} 套内置风格",
            README_MD: f"{count} 套内置风格",
            HANDOFF_MD: f"{count} 套原创风格",
            DESIGN_MD: f"{count} 套风格",
        }
        for path, needle in needles.items():
            self.assertIn(needle, path.read_text(encoding="utf-8"), f"{path.name} 未同步为 {count} 套")
        # 明确禁止残留旧计数口径
        for path in (SKILL_MD, README_MD, HANDOFF_MD):
            self.assertNotIn("8 套内置风格", path.read_text(encoding="utf-8"), f"{path.name} 残留旧计数")


if __name__ == "__main__":
    unittest.main()
