# 样本与来源地图：安卓侧同类项目是怎么整合进来的

> 这份文档回答三个问题：**从哪来、怎么改写、许可能不能这样用**。
> 规则：只改写「思路、结构、数值、API 用法」，不整段搬运第三方正文。每条整合内容在对应 reference 里都标了来源仓库与文件路径，可回查。
> 核对时间：2026-12-13（GitHub raw / API 直连抓取）。

## 一、来源总表

| 来源 | 许可 | 取了什么 | 落在本仓库 |
|---|---|---|---|
| [android/nowinandroid](https://github.com/android/nowinandroid) | Apache-2.0 | 主题分层（`NiaTheme` + `LocalBackgroundTheme` / `LocalGradientColors`）、动态取色与降级、类型化 token、组件层（Background / Button / Chip / LoadingWheel）、截图测试（Roborazzi）与屏幕尺寸参数化 | `skills/android-stack/references/design.md`、`references/code.md` |
| [android/compose-samples](https://github.com/android/compose-samples) | Apache-2.0 | 关键屏实现：Jetsnack（克制配色 / 筛选屏）、Jetcaster（播放器 / 关键线）、JetLagged（仪表盘卡片）、Jetchat（FAB 收敛动效）、Reply（响应式布局） | `references/design.md`、`references/motion.md`、`references/code.md` |
| [android/animation-samples](https://github.com/android/animation-samples) | Apache-2.0 | MotionCompose 动效体系：Fade、SharedAxis、SharedTransform、AnimatedVisibility（尺寸/内容）、Loading 指示器、自定义动效入口 | `references/motion.md` |
| [material-foundation/material-color-utilities](https://github.com/material-foundation/material-color-utilities) | Apache-2.0 | ① 色板生成方法论（HCT、tonal palette、dynamic scheme）；② **直接依赖**其官方 JS 实现做 `scripts/palette` | `references/design.md`、`scripts/palette`、`vendor/material-color-utilities/`（原样 vendored，保留 LICENSE） |
| [maxrave-dev/kotlin-footguns](https://github.com/maxrave-dev/kotlin-footguns) | **GPL-3.0** | **仅思路参考**：选题与检查清单（Compose 状态、导航、Room 边界、协程、Gradle 构建问题）。未复制任何文字或代码 | `references/code.md`（只写我们自己的检查项，不引用其正文） |
| Android 官方文档（Compose / Material 3 / Play 政策） | 官方文档 | 组件语义、token 名、API 签名、政策条目 | 全部 references + `rules/` |

## 二、逐来源改写细节

### 1. nowinandroid（Apache-2.0）

取用文件（raw 路径，均可公开核对）：

- `core/designsystem/src/main/kotlin/com/google/samples/apps/nowinandroid/core/designsystem/theme/Theme.kt`：`NiaTheme` 的组合方式（`MaterialTheme` + `CompositionLocal`）、动态取色开关 `supportsDynamicTheming() = Build.VERSION.SDK_INT >= Build.VERSION_CODES.S`、无障碍字号缩放时的降级。
- 同目录 `Color.kt` / `Type.kt` / `Gradient.kt` / `Tint.kt` / `Background.kt`：token 分层（原始色 → 角色色 → 组件色）与渐变 token 的写法。
- `core/designsystem/src/main/kotlin/com/google/samples/apps/nowinandroid/core/designsystem/component/`：Background、Button、Chip、LoadingWheel 的组件层封装。
- `app/src/testDemo/.../NiaAppScreenSizesScreenshotTests.kt`、`core/screenshot-testing/.../ScreenshotHelper.kt`：截图测试按「设备尺寸参数化」的组织方式。
- `docs/ArchitectureLearningJourney.md`、`docs/ModularizationLearningJourney.md`：模块化分层与依赖方向的表述（我们改成检查清单，不搬全文）。

改写方式：把「分层 + 动态取色 + 截图测试」写成规则与代码骨架；不复制其 UI 文案与品牌色；`NiaTheme` 的具体实现按 Android 官方 API 重写，标注来源路径。

### 2. compose-samples（Apache-2.0）

取用文件：

- Jetsnack：`Jetsnack/app/src/main/java/com/example/jetsnack/ui/home/Home.kt`、`ui/filter/FilterScreen.kt`
- Jetcaster：`Jetcaster/mobile/src/main/java/com/example/jetcaster/ui/player/PlayerScreen.kt`、`ui/home/Home.kt`、`Keylines.kt`
- JetLagged：`JetLagged/.../JetLaggedScreen.kt`、`HomeScreenCards.kt`
- Jetchat：`Jetchat/.../AnimatingFabContent.kt`
- Reply：`Reply/.../MainActivity.kt`

改写方式：提取「一屏一个焦点、收敛动效、关键线内容驱动布局、响应式双栏」这些可迁移的结论，写成 Compose 写法与验收点；不搬运其完整屏幕代码。

### 3. animation-samples（Apache-2.0）

取用文件（`MotionCompose/`）：

- `MainActivity.kt`、`ui/Main.kt`、`ui/home/Home.kt`、`demo/fade/FadeInitial.kt`（`AnimatedVisibility` + `fadeIn/fadeOut` 的三种用法）、`demo/sharedaxis/`、`demo/sharedtransform/`、`demo/visibility/`、`demo/loading/Loading.kt`、`demo/custom/`。

改写方式：把每种动效的「API + 时长规则 + 何时用/何时不用」写成映射表条目；时长以 M3 motion spec 为准（与 animation-samples 的示例值交叉核对），不复制整段示例代码。

### 4. material-color-utilities（Apache-2.0，含 vendored 依赖）

- 方法论：HCT 色彩空间、tonal palette（0–100 tone）、dynamic scheme（TonalSpot / Fidelity / Content / Expressive …）、对比度层级。
- 工具：`scripts/palette` 用 npm 包 `@material/material-color-utilities`（0.4.0）的 **Material Design 版实现**生成 24 个 M3 角色色；Node 依赖已 vendored 到 `vendor/material-color-utilities/`（保留原 LICENSE 与 package.json），确保离线可用。
- 降级：Node 缺失或 vendor 损坏时，脚本报错并提示 `--fallback`，不静默输出错色。

### 5. kotlin-footguns（GPL-3.0，只作思路参考）

- 这是**唯一 GPL 来源**。GPL-3.0 与 MIT 主仓库不兼容，因此：**不复制其任何文字、代码、阈值**。
- 只借鉴「哪些算高频坑」这一选题方向（如 Compose 可组合状态、导航、Room、协程取消、Gradle 配置），检查项全部由我们按 Android 官方文档与常见事故重写。
- 若要引用其具体文章，请遵守 GPL-3.0：仅链接 + 明确作者与许可。

## 三、明确没取的部分

| 没取 | 原因 |
|---|---|
| stringers 的 300 份 DESIGN.md 正文、166 个付费墙实拍、814 条视频素材、1000 份 ASO 数据 | 版权与条款；仅借鉴方法论结构（见 [ios-reuse.md](ios-reuse.md)） |
| stringers.io 私有 API / `STRINGERS_API_KEY` | 不镜像、不转售、不内置凭据 |
| compose-samples / nowinandroid 的整屏 UI 代码与品牌资产 | 不搬运；只取可迁移结论，且以官方 API 重写 |
| 任何 GPL 项目的正文 | 许可冲突 |

## 四、怎么核对

1. 本仓库每条整合内容在 `references/*.md` 里带 `<来源仓库> / <文件路径>` 标注，可对照 GitHub 原文。
2. `vendor/material-color-utilities/` 是原样 vendor，逐文件比对 SHA 即可确认未改。
3. 调研时抓取的原始文件快照只在 `/tmp/as-src`（临时目录，不随仓库分发），用于比对改写幅度；不构成分发。
4. 许可与免责总则见 [ATTRIBUTION.md](ATTRIBUTION.md)。
