# 项目状态与路线图

最后更新：2026-12-14 · 版本 v1.0.0 · CI：[![ci](https://github.com/YcEnablade/android-stack/actions/workflows/ci.yml/badge.svg)](https://github.com/YcEnablade/android-stack/actions/workflows/ci.yml)

本页面向所有使用者：仓库现在能做到哪一步、哪些已验证、哪些还没验证、接下来打算做什么。想直接上手，看 [../README.md](../README.md)；想知道与 iOS 侧方法论的逐项差距，看 [parity.md](parity.md)。

## 现在是什么状态

安卓「做 + 优化 + 上架」作战手册已成型：7 轨技能文档、5 个零依赖命令行工具 + 1 个挑 JDK/SDK 的编译校验脚本、12 套原创风格（含 24 色 token 契约与生成器）、30 条 Play 上架预检规则、MIT 许可。内容与脚本在 Linux / macOS / Windows 上跑通并接入 CI；**缺的是两类东西：真实数据（真机帧率、商店实验）与外部实战验证**。版本号语义见仓库 Releases。

## 已验证（可复现）

| 项 | 结果 |
|---|---|
| `python3 -m unittest discover -s tests -v` | **64 tests OK**（Node ≥22.15 在 PATH 时；否则相关用例 skip，见 CI） |
| GitHub Actions CI | 三个 job（python 冒烟 / `palette`(Node 22) / `theme-compile`）每次 push 全绿，日志与 job summary 公开 |
| 12 套 `Theme.kt` 真编译 | **12/12 PASS**，0 个 `e:`；负对照注入坏 Kotlin 后恰好 1 条 `e: Initializer type mismatch`，证明编译链路真实执行 |
| 色彩生成 `scripts/palette` | 与官方 Material Color Utilities tonal-spot 逐角色 **0 差异**（7 seed × 2 模式）；正文对比度 ≥4.5 |
| 上架预检 `scripts/play-preflight` | 坏样例命中 **30/30** 条规则（exit 1）；干净样例 `--strict` exit 0 |
| 商店素材 `scripts/store-assets` | 好/坏样例 exit 0 / exit 1（8 条发现） |
| 仓库 Markdown 链接 | 0 broken |
| 规则一致性 | 规则 JSON、`references/preflight.md`、脚本三处 30 条 ID/severity/标题逐字一致（有测试守） |
| Releases | v1.0.0 已发布，tag 与 CI 绿提交对应 |

完整自测命令见 README「快速开始」。

## 尚未验证 / 已知局限

1. **没有真机帧率基线**：[perf-baseline.md](perf-baseline.md) 给了实测协议、待填基线表与 `scripts/fps-collect.sh` 采集脚本，但数值为空——需要一台能 `adb` 连接的 60Hz/120Hz 设备实测。
2. **Play 商店实验没有真实数据**：[aso-experiments.md](aso-experiments.md) 是截图顺序/变体/样本量/判定标准的模板，需要已上架应用 + Play Console 实验权限才能跑。
3. **编译覆盖有边界**：12 套 `Theme.kt` 全部真编译；`references/` 中主题结构类 Kotlin 片段已随同批次验证，motion / Flow 片段**未单独编译**。
4. **规则有时效**：30 条是 2026-12 政策摘要，targetSdk、Billing、Data safety 等每年调整；每条官方依据与核对日期见 [official-refs.md](official-refs.md)，提交前以 Play Console 实时提示为准。
5. **项目新、无外部反馈**：没有 star / fork / 第三方 issue 不代表内容被验证过；欢迎用真实项目跑一遍后反馈。
6. **不覆盖 iOS 工程**：本仓库只做安卓原生、Expo、Flutter 安卓侧；iOS 同类任务的映射结论见 [ios-reuse.md](ios-reuse.md)。

## 路线图

| 优先级 | 事项 | 需要什么 | 产出 |
|---|---|---|---|
| P1 | 真机帧率基线 | adb + 60Hz/120Hz 设备（低端机更好） | 按 [perf-baseline.md](perf-baseline.md) 填表，数值并入 README 验证表 |
| P2 | Play 商店实验数据 | 已上架应用 + Play Console 实验权限 | 按 [aso-experiments.md](aso-experiments.md) 跑 A/B，回填结论 |
| P3 | 内容扩展 | 无 | 更多风格种子、Compose 付费墙整页模板、按轨拆子技能 |
| P4 | 外部验证 | 一个真实、复杂的开源安卓项目 | 用它跑 `play-preflight` / `compose-theme` 并公开报告 |

## 参与方式

- 发现规则过期、命令跑不通、数值写错：直接开 issue，附上可复现命令与输出。
- 改规则要三处同步：`rules/play-preflight-rules.json`、`skills/android-stack/references/preflight.md`、`scripts/play-preflight`，然后 `python3 -m unittest discover -s tests`。
- 数据类改动（帧率、实验、市场数据）必须注明采集设备/版本/日期，否则不接受。
- 许可与免责见 [ATTRIBUTION.md](ATTRIBUTION.md)。
