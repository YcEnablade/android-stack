# android-stack · 安卓应用作战手册

[![ci](https://github.com/YcEnablade/android-stack/actions/workflows/ci.yml/badge.svg)](https://github.com/YcEnablade/android-stack/actions/workflows/ci.yml)

给 AI 编码代理用的**安卓应用作战手册 + 命令行工具**：设计 token、Compose 主题生成、品牌色生成、动效映射、付费墙、商店页 ASO、市场调研、上架预检、推广视频，七轨一套。内容同时整合了 nowinandroid / compose-samples / animation-samples / material-color-utilities 的安卓真实做法。

按「设计 / 动效 / 付费墙 / 商店页 / 市场数据 / 上架预检 / 推广视频」分轨组织，内容、规则与工具全部按安卓技术栈重写，不搬运任何第三方文章、设计文件、截图与数据集。整合来源见 [docs/samples-map.md](docs/samples-map.md)，与 iOS 侧同类项目的方法边界见 [docs/ios-reuse.md](docs/ios-reuse.md)，逐轨差距见 [docs/parity.md](docs/parity.md)，许可与免责见 [docs/ATTRIBUTION.md](docs/ATTRIBUTION.md)。**从手机或别的机器接手的电脑端 agent 先读 [docs/handoff.md](docs/handoff.md)**：编译、真机帧率、Play 实验这些必须用电脑做的活都在那排好了。

## 设计原则：安卓原生、独立成文

| | iOS 常见做法 | 安卓 / 本仓库 |
|---|---|---|
| 设计 token | SwiftUI / pt / SF 字体 / 超椭圆 | Compose / dp+sp / Roboto / 真圆角，24 色角色 |
| 上架审核 | Info.plist、隐私清单、ATT | targetSdk、App Bundle、Data safety、导出组件、Billing（30 条规则） |
| 商店页 | 100 字符关键词字段 | 无关键词字段；标题 30 / 短描述 80 / 完整 4000 |
| 付费 | StoreKit 2 | Play Billing，必须走 Play 结算 |
| 市场数据 | 私有 API / 付费数据 | 不镜像数据，只给采集方法与合规边界 |

> 上表只说明平台差异，不针对任何具体项目；方法来源与许可边界见 [docs/ATTRIBUTION.md](docs/ATTRIBUTION.md)。

## 来源与整合（2026-12）

安卓侧同类项目的真实做法已整合进来，来源、许可与落点逐条登记在 [docs/samples-map.md](docs/samples-map.md)：

| 来源 | 许可 | 整合到哪 |
|---|---|---|
| [android/nowinandroid](https://github.com/android/nowinandroid) | Apache-2.0 | 主题分层（CompositionLocal 语义层）、动态取色与降级、平板断点、截图测试 → `design.md`、`code.md` |
| [android/compose-samples](https://github.com/android/compose-samples) | Apache-2.0 | 关键屏布局与收敛动效（Jetsnack / Jetcaster / JetLagged / Jetchat / Reply）→ `design.md`、`motion.md` |
| [android/animation-samples](https://github.com/android/animation-samples) | Apache-2.0 | MotionCompose 六种动效骨架、共享元素与预测性返回 → `motion.md` |
| [material-color-utilities](https://github.com/material-foundation/material-color-utilities) | Apache-2.0 | 色板方法论 + `scripts/palette` 的官方实现（vendored） |
| [kotlin-footguns](https://github.com/maxrave-dev/kotlin-footguns) | GPL-3.0 | **仅思路参考**：只借选题，检查项全部重写，未复制文字或代码 |

改写规则：只取可迁移结论与 API 用法，每条要点标注来源文件路径，单段引用 ≤15 行，不搬运整屏代码与品牌资产。

## 快速开始

**环境要求**：Python ≥ 3.10（跑脚本与测试，零第三方依赖）；Node ≥ 22.15（仅 `scripts/palette` 用，`module.registerHooks` 需要，vendor 已内置，不需要 `npm install`）；不需要 JDK / Android SDK——生成的是 `Theme.kt` 源码，编译在你自己的 Android 工程里做。

```bash
# 1. 选一套风格，生成 Compose 主题
python3 scripts/compose-theme styles/m3-baseline.json \
  --out app/src/main/java/com/example/ui/theme
# → Theme.kt：lightColorScheme/darkColorScheme + Typography + Shapes + AppTheme

# 2. 有自己的品牌色？直接生成 24 个 M3 角色，再出主题
python3 scripts/palette --seed '#6750A4' --style-out my-style.json
python3 scripts/compose-theme my-style.json --out app/src/main/java/com/example/ui/theme/theme
python3 scripts/palette --seed '#6750A4' --contrast   # 检查正文对比度是否 ≥4.5

# 3. 从 stringers 的 DESIGN.md 迁移一套 iOS 风格（兼容层保留）
python3 scripts/compose-theme --stringers ~/design-md/1password/DESIGN.md --out theme --json

# 4. 上架前跑一遍预检（Android 原生 / Expo / Flutter 都支持）
python3 scripts/play-preflight ./my-app --json
python3 scripts/play-preflight ./my-app --strict   # 有 HIGH 也失败，适合 CI

# 5. 校验商店素材与文案
python3 scripts/store-assets ./assets --metadata ./fastlane/metadata/android --json

# 6. 跑测试（全量；当前 64 个用例，见第 7 节）
python3 -m unittest discover -s tests -v

# 7. 校验生成的 Theme.kt 真能编译（可选，需 JDK 17 + Android SDK 35 + Gradle 8.7+）
bash scripts/compile-themes                    # 12 套逐套编译 + 负对照
bash scripts/compile-themes --dry-run          # 只生成与搭工程，不调 Gradle
bash scripts/compile-themes --only m3-baseline # 只验一套
```

四个 Python 脚本（play-preflight / compose-theme / palette / store-assets）都是 **标准库、零第三方依赖**（PyYAML 可选，缺失时自动降级）；`scripts/palette` 需要本机有 Node ≥22.15（官方 material-color-utilities 已 vendored，离线可用）。`scripts/compile-themes` 是唯一需要 JDK / Android SDK 的脚本，它只校验生成物，不改动 `compose-theme` 的模板。

## 目录

```
android-stack/
├── README.md
├── LICENSE                 # MIT
├── .gitignore
├── .github/workflows/ci.yml
├── docs/
│   ├── ios-reuse.md        # iOS 可复用说明：逐轨映射、数值对照、决策树
│   ├── samples-map.md      # 安卓同类项目整合地图：来源、许可、改写落点
│   ├── parity.md           # 七轨对照：iOS 有 / 安卓等价 / 本仓库覆盖 / 缺口
│   ├── handoff.md          # 交接书：现状、环境差异、电脑端待办队列、验收命令
│   ├── official-refs.md    # 30 条规则 → 官方依据 URL + 本机核对状态码 + 日期
│   ├── perf-baseline.md    # 真机帧率实测协议 + 基线表（待电脑端填）
│   ├── aso-experiments.md  # Play 商店页 A/B 实验模板（截图顺序/变体/样本量/判定）
│   └── ATTRIBUTION.md      # 许可、第三方引用、免责声明
├── skills/android-stack/
│   ├── SKILL.md            # 技能入口：工程形态判定 + 七轨路由
│   └── references/         # design / motion / code / flows / aso / market / preflight / ads
├── styles/
│   ├── SCHEMA.md           # token 契约（24 色 / 9 文字角色 / 形状 / 间距）
│   ├── index.json          # 12 套风格清单（适合什么、避开什么）
│   └── *.json              # 12 套原创风格
├── rules/play-preflight-rules.json   # 30 条 Play 规则的唯一事实来源
├── scripts/
│   ├── play-preflight      # 30 条规则，3 种工程形态，退出码 0/1/2/3
│   ├── compose-theme       # token → Compose Theme.kt；含 stringers 兼容
│   ├── palette             # 品牌色 → 24 个 M3 角色 → style JSON
│   ├── store-assets        # 图标/feature graphic/截图/fastlane 文案规格校验
│   ├── compile-themes      # Theme.kt 真编译校验：逐套塞进隔离工程编译 + 负对照
│   └── fps-collect.sh      # 真机帧率采集：gfxinfo framestats 3 轮 → P50/P90/P95/janky%
├── vendor/material-color-utilities/  # 官方色板实现（Apache-2.0，已裁剪）
└── tests/                  # unittest + fixtures（坏工程、干净工程、素材、文档一致性）
```

## 七轨

| # | 轨 | 入口 |
|---|---|---|
| 1 | 设计 | [references/design.md](skills/android-stack/references/design.md) + `styles/` + `scripts/palette` |
| 2 | 动效 | [references/motion.md](skills/android-stack/references/motion.md) |
| 3 | 付费墙 | [references/flows.md](skills/android-stack/references/flows.md) |
| 4 | 商店页 ASO | [references/aso.md](skills/android-stack/references/aso.md) |
| 5 | 市场数据 | [references/market.md](skills/android-stack/references/market.md) |
| 6 | 上架预检 | [references/preflight.md](skills/android-stack/references/preflight.md) + `scripts/play-preflight` |
| 7 | 推广视频 | [references/ads.md](skills/android-stack/references/ads.md) |

设计轨动工程结构、状态管理、Compose 测试时，延伸读 [references/code.md](skills/android-stack/references/code.md)（不新增第 8 轨）。

## 12 套内置风格

| slug | 风格 | 模式 | 适合 |
|---|---|---|---|
| `m3-baseline` | M3 基准 | 浅色 | 通用工具/内容/企业内应用的起点 |
| `paper-ink` | 纸墨（衬线、暖白） | 浅色 | 阅读、笔记、杂志、写作 |
| `neon-night` | 霓虹夜（青+品红） | 深色 | 音乐、电竞、AI 工具 |
| `calm-sage` | 素沙（低饱和、大字号） | 浅色 | 健康、冥想、长辈模式、无障碍 |
| `bento-coral` | 珊瑚便当（大圆角） | 浅色 | 消费级工具、社交、电商 |
| `graphite-terminal` | 石墨终端（等宽） | 深色 | 开发者工具、日志面板 |
| `swiss-mono` | 瑞士极简（黑白红、零圆角） | 浅色 | 媒体、作品集、严肃工具 |
| `aurora-glass` | 极光玻璃（蓝紫、大圆角） | 深色 | AI 产品、创作工具、订阅 SaaS |
| `cobalt-fintech` | 钴蓝金融（深蓝+青绿） | 浅色 | 记账、理财、发票、B 端工作台 |
| `retro-arcade` | 复古街机（荧光绿、等宽） | 深色 | 游戏、成绩榜、音乐播放器 |
| `high-contrast-a11y` | 高对比无障碍（黑白+黄色焦点） | 浅色 | 政务、医疗、适老化、公共查询屏 |
| `clay-earth` | 陶土大地（陶土橙+沙色、衬线） | 浅色 | 烘焙、园艺、手作、民宿 |

风格是种子不是成品：上线前至少替换 primary 系与字体。契约见 [styles/SCHEMA.md](styles/SCHEMA.md)。

12 套的 Theme.kt **全部真编译通过**，证据不靠任何人的自述：CI 的 `theme-compile` job 每次 push 都用 [`scripts/compile-themes`](scripts/compile-themes) 把 12 套逐套塞进隔离 Compose 工程真编译，再跑一次「故意写坏的 Kotlin」负对照，确认编译链路真的会报错；日志挂在 Actions 上，可点 [`theme-compile` 最近一次运行](https://github.com/YcEnablade/android-stack/actions/workflows/ci.yml) 复看。

## 30 条上架预检规则

单一事实来源：[rules/play-preflight-rules.json](rules/play-preflight-rules.json)。分组：构建 9（B01–B09）、Manifest 10（M01–M10）、合规 6（C01–C06）、支付 3（P01–P03）、商店素材 2（D01–D02）；严重度 HIGH 16 / MEDIUM 10 / CRITICAL 3 / LOW 1。

```bash
python3 scripts/play-preflight <project> --json      # exit 0/1/2/3
```
- `0`：无问题
- `1`：存在 CRITICAL
- `2`：`--strict` 且存在 HIGH
- `3`：参数或内部错误

支持行内豁免 `// play-preflight-ignore: PLAY-XX` 与项目根 `.play-preflight.json`（`{"ignore": [...], "exclude": [...]}`）。

## 验证结果（本机实测，2026-12-13）

| 项 | 结果 |
|---|---|
| `python3 -m unittest discover -s tests -v` | **64 tests OK** |
| `play-preflight tests/fixtures/bad-app --json` | exit 1，命中 **30/30** 个规则 ID |
| `play-preflight tests/fixtures/clean-app --json` | exit 0，0 findings（`--strict` 也 0） |
| `play-preflight tests/fixtures/bad-app --strict` | exit 2 |
| `compose-theme styles/*.json`（12 套风格，`index.json` 是清单需排除） | 12/12 `coverage: full`，生成 12 个 Theme.kt |
| `compose-theme --stringers 1password/DESIGN.md` | `coverage: full` |
| `compose-theme --stringers 032c/DESIGN.md`（散文） | `coverage: partial`，抽 5 色 + M3 字阶补齐，不崩 |
| **CI 全绿**（2026-12-13，GitHub Actions run [49072120201](https://github.com/YcEnablade/android-stack/actions/runs/49072120201)，提交 `f0a267e`） | `测试与 CLI 冒烟`、`palette（node 22）`、`Theme.kt 真编译` 三个 job 全部 success；`theme-compile` 实跑 **12/12 PASS** + 负对照 `PASS(rc=1, e:=1)`，日志/摘要公开可查 |
| **12 套 Theme.kt 真编译**（2026-12-13，`scripts/compile-themes`，Linux JDK 17.0.21 + Gradle 8.9 + AGP 8.7.3 + Kotlin 2.0.21 + Compose 1.7.5 / material3 1.3.1 / compileSdk 35） | **12/12 PASS**，0 个 `e:`（首套含依赖下载 299s，其余 18–37s）；负对照注入 `Int = "字符串"` 后**恰好 1 条** `e: Initializer type mismatch`，编译真失败。CI `theme-compile` job 每次 push 复跑同一脚本，结果写进 job summary。 |
| `store-assets` good / bad | exit 0 / exit 1（8 条发现） |
| `palette --seed '#6750A4' --json` | light/dark 各 24 角色；与官方 MCU tonal-spot 逐角色 0 差异（7 个 seed × 2 模式校验） |
| `palette --contrast` | 6 个正文对全部 ≥4.5（light onSurface/surface 16.20） |
| `palette --style-out` → `compose-theme` | coverage full，生成 Theme.kt |
| `docs/official-refs.md` 30 条官方链接 | 2026-12-13 本机能直连时 curl 全部 200；但 `developer.android.com` 在部分网络/地区不可达（同日晚些时候本机复测该域返回 000），返回 000 属网络问题，可换 `support.google.com`/代理复核，规则以 Play Console 实时提示为准 |
| `docs/handoff.md` | 电脑端接手队列 P0–P4 + 验收命令，README 已链接 |
| `bash scripts/fps-collect.sh --help` / 无 adb 时 | 帮助可读；无 adb 退出码 3、stderr 提示（预期行为） |
| `docs/perf-baseline.md` / `docs/aso-experiments.md` | 协议与模板就绪；实测数值与 Play 数据待电脑端填（`docs/handoff.md` P1/P2） |
| 全仓库 markdown 链接 | 0 broken（含 docs/ 与 references/） |

## 现状与局限（2026-12-13 复核）

- **新项目、单一维护者**：仓库 2026-12 才公开，目前没有 star / fork / 外部 issue——这不代表内容被验证过，只代表还没等到第三方来碰。欢迎直接开 issue 指出过期政策、跑不通的命令或写错的数值。
- **数据类项仍是空模板**：真机帧率基线（`docs/perf-baseline.md`）与 Play 商店实验（`docs/aso-experiments.md`）只有协议与表头，实测数值要电脑端跑完才有。
- **规则有时效**：30 条预检规则是 Play 公开政策的工程化摘要，政策每年调整（targetSdk、Billing、Data safety 都在变）；发现过期就改 `rules/play-preflight-rules.json` + `references/preflight.md` + 脚本三处并跑测试。
- **官方链接可达性看网络**：`developer.android.com` 在部分网络不可达，链接复检失败不等于链接失效；本仓库的「curl 全部 200」是在能直连的时段测的。
- **编译证据现在可自查**：README 不再依赖「某台电脑上编过」的自述——CI 每次 push 都会把 12 套 `Theme.kt` 重新生成并真编译，失败即红，日志与 job summary 公开。

## 边界（明确不做）

- 不搬运 stringers.io 的付费数据、文章、截图、814 条视频素材；不调用其私有 API。
- 不内置 300 套设计（版权 + 散文格式无法机械转写），内置 12 套原创种子 + 转换器 + 任意品牌色生成器。
- Kotlin 编译：**12 套 Theme.kt 全部验证通过**——`scripts/compile-themes` 把每一套生成物塞进隔离 Compose 工程逐套真编译，并接入 CI `theme-compile` job 每次 push 复跑（日志与 job summary 公开）；负对照注入坏 Kotlin 后编译确实失败，证明链路真的执行。`references/` 里主题结构类片段已标注为同批次验证，motion/Flow 片段仍未单独编译。真机帧率基线、Play 实验数据仍待补齐——统一排进 [docs/handoff.md](docs/handoff.md)。
- kotlin-footguns 为 GPL-3.0，只作选题思路参考，未复制其正文；若你自行搬用其内容，需遵守 GPL-3.0。
- 不做实时榜单承诺；市场数据必须现场采集并注明日期。
- 规则是 Play 公开政策的工程化摘要，不是法律意见，提交前以 Play Console 实时提示为准。

## 装成技能（可选）

```bash
cp -a skills/android-stack ~/.agents/skills/android-stack   # 安装
rm -rf ~/.agents/skills/android-stack                         # 回滚（删掉即可）
```

装好后在支持 skills 的代理里说「给这个安卓应用换套 Material 3 风格」「帮我过一遍 Play 上架预检」会直接命中。

## 许可

MIT（见 [docs/ATTRIBUTION.md](docs/ATTRIBUTION.md)）。第三方引用仅链接，不含其资产。
