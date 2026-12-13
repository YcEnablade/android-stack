---
name: android-stack
version: 1.0
description: 当用户要做、优化或上架安卓应用时使用。覆盖安卓应用设计、Material 3 / Material You、Compose UI、Expo 上架安卓、Flutter 安卓适配、付费墙、Google Play 上架被拒、Play Console、ASO 安卓、TikTok 推广素材、安卓动效、模块化、状态管理、UiState、Compose 测试、截图测试、Hilt；直接给出数值、代码、检查清单与命令。
---
# android-stack —— 安卓原生 / Expo / Flutter 中文作战手册

这是给 AI 代理用的操作型技能：不解释「什么是 Material Design」，直接给可执行的数值、代码片段、检查清单和命令。需要市场数据的地方，用 `references/market.md` 的方法现场采集并注明采集日期，绝不引用二手榜单或编造数字。

## 第一步：判断工程形态

| 形态 | 判定文件 | 注意 |
|---|---|---|
| Android 原生 | `settings.gradle[.kts]` + `AndroidManifest.xml` | Kotlin + Jetpack Compose 为主 |
| Expo / React Native | `app.json` / `app.config.*` + `package.json` | 改原生前需 `expo prebuild` 或 EAS Build |
| Flutter | `pubspec.yaml` + `android/` | UI 走 Flutter，但安卓规范与上架规则同样适用 |

拿不准就跑 `python3 scripts/play-preflight <project> --json`，报告里的文件路径会暴露工程形态；这也是上架前的必跑项。

## 七轨路由

| # | 轨道 | 触发信号 | 先读 | 第一步动作 | 延伸 |
|---|---|---|---|---|---|
| 1 | 设计 | 界面好不好看、配色、字体、组件选型、Material You、平板适配、深色模式 | `references/design.md` | 从 `styles/*.json` 选定 1 套风格，核对 24 色角色与 48dp 触控，再改组件 | `references/code.md` |
| 2 | 动效 | 转场、弹窗、列表动画、卡顿、掉帧、Compose 动画、Reanimated | `references/motion.md` | 判定属于「时长/缓动」还是「掉帧」，前者查表改参数，后者按 gfxinfo/Perfetto 流程排查 | — |
| 3 | 付费墙 | 订阅、内购、试用、付费墙转化、恢复购买、Billing、被拒说「支付违规」 | `references/flows.md` | 先确认商品是数字商品（必须 Play Billing），再画 3 档价格与披露项 | — |
| 4 | 商店页 ASO | 标题、描述、截图、图标、feature graphic、商店实验、关键词 | `references/aso.md` | 按字段字符上限重写文案，再核对截图/图标规格 | — |
| 5 | 市场数据 | 赛道调研、竞品安装量、评论痛点、定价区间、榜单 | `references/market.md` | 用脚本采集公开商店数据，落表并写采集日期 | — |
| 6 | 上架预检 | 上架被拒、Play Console 报错、targetSdk、权限、隐私政策、Data safety | `references/preflight.md` | 跑 `python3 scripts/play-preflight <project>`，按 CRITICAL → HIGH 顺序修 | — |
| 7 | 推广视频 | TikTok / Meta / Google Ads 素材、竖屏视频、CTR、素材疲劳 | `references/ads.md` | 先定 15s 还是 30s 脚本，再按 9:16 与安全区生产 3 个钩子变体 | — |

一轨不够时按「预检 → 设计/动效 → 付费墙 → ASO → 推广」的顺序做：先保证能过审，再谈转化。

## 仓库内配套

| 路径 | 作用 |
|---|---|
| `rules/play-preflight-rules.json` | 30 条上架预检规则的唯一事实来源（id / severity / title / fix），`references/preflight.md` 与脚本都对齐它 |
| `styles/*.json` | 12 套内置风格 token（12 套的 `Theme.kt` 均已编译验证，跑 `ls styles/*.json` 看清单），契约见 `styles/SCHEMA.md` |
| `scripts/compose-theme` | 把风格 JSON 生成为 Compose 的 `Theme.kt`（lightColorScheme / darkColorScheme / Typography / Shapes / AppTheme） |
| `scripts/compile-themes` | 把 12 套 `Theme.kt` 逐套塞进隔离 Compose 工程真编译 + 负对照（需 JDK 17 / Android SDK 35 / Gradle 8.7+；CI 每次 push 复跑） |
| `scripts/play-preflight` | 30 条规则检测器，支持 Android 原生、Expo、Flutter；输出文本或 `--json` |
| `scripts/store-assets` | 校验图标、feature graphic、截图、商店文案的规格与字符数 |

生成主题（先选风格，再生成，不要手改颜色）：

```bash
python3 scripts/compose-theme styles/<slug>.json --out app/src/main/java/com/example/ui/theme
```

## 统一工作流

1. **定位轨道**：按上表选 reference，一次只读需要的那篇（每篇 120–260 行，读完能直接动手）；设计轨要动工程结构、状态或测试时，加读 `references/code.md`。
2. **拿硬数据**：数值来自 `styles/`、`rules/` 或现场采集，不用记忆里的「大概 44pt」「听说转化 5%」。
3. **产出可验证**：给代码片段、命令、检查清单；改完跑一次 `play-preflight` 或规格校验，贴结果。
4. **标注不确定**：平台政策每年变（targetSdk 下限、Billing 版本、广告 ID），涉及具体年份要求时注明「以 Play Console / 官方文档当前提示为准」。

## 本技能不做什么

- **不搬运任何付费数据**：不复制付费报告、付费榜单、他人截图里的数字。需要竞品数据就自己采集。
- **不虚构榜单、安装量、评论、转化率、CTR**：任何统计数字要么来自当场采集并注明日期与来源，要么标成「经验区间，需自测」。禁止「某应用月入百万」这类无来源断言。
- **不承诺编译/运行验证**：Java/Kotlin/Gradle 片段是按官方 API 写的参考实现，不保证在你机器上直接编译通过；涉及 SDK 版本、Gradle 插件、Billing 库时以官方 release notes 为准，并明确告诉用户「未在本机验证」。
- **不代替上架决策**：政策解释给出条文与做法，最终提交、申诉、地区合规由用户确认。
- **不绕过平台规则**：不教规避 Play Billing、不教伪装权限用途、不教刷量刷评。

## 输出纪律

- 中文为主，术语保留英文（Compose、BottomSheet、targetSdk、BillingClient）。
- 用表格对比方案，用列表给步骤，用代码块给片段；一段话能说清的不要写成三段的客套。
- 每个建议带一个可验收动作：改哪个文件、跑哪条命令、看哪个指标。
- 涉及价格的展示，写清「价格由 Play Console 商品配置决定，代码里的金额只用于 UI 占位」。
