# 七轨对照：iOS 参考 ↔ 安卓实现

> 用途：知道自己缺什么、别把 iOS 结论当安卓结论。
> 图例：✅ 已覆盖；🟡 部分覆盖（有说明/工具，但不完整）；⬜ 本仓库不做。
> **2026-12 更新**：安卓侧同类项目已整合（nowinandroid / compose-samples / animation-samples / material-color-utilities），来源与许可逐条见 [samples-map.md](samples-map.md)。

## 总表

| # | 轨 | iOS 参考 | 安卓等价物 | 本仓库 | 状态 |
|---|---|---|---|---|---|
| 1 | 设计 | 300 份 `DESIGN.md` 设计规范 | Compose + Material 3 主题 | `styles/` 12 套原创 token、`scripts/compose-theme`、`references/design.md` | 🟡 种子集 + 转换器，无 300 套 |
| 2 | 动效 | 100 SwiftUI + 97 Expo 动效 | Compose 动画 / RN Reanimated | `references/motion.md` 含映射表与时长曲线 | 🟡 无独立动效库 |
| 3 | 付费墙 | 166 个 iPhone 实拍 + backlash% | Play Billing 付费墙 | `references/flows.md` 结构 + Billing 实现 | 🟡 无实拍与转化数据 |
| 4 | 商店页 ASO | 1000 份美国 iOS 商店页 | Play 商店页 + 商店实验 | `references/aso.md`、`scripts/store-assets` | 🟡 无采集数据集 |
| 5 | 市场数据 | 520k 应用库 / 430+ 赛道（私有 API） | `google-play-scraper` 等 | `references/market.md` 方法与合规 | ⬜ 不做数据镜像 |
| 6 | 上架预检 | 26 条 iOS 规则（Python CLI） | 30 条 Play 规则 | `rules/play-preflight-rules.json` + `scripts/play-preflight` | ✅ 结构对齐，规则重写 |
| 7 | 推广视频 | 814 条 TikTok 素材 | TikTok/Reels/Shorts 竖屏素材 | `references/ads.md` 脚本结构 + 规格 | 🟡 无素材库 |

## 逐轨细节

### 1 设计
- iOS：pt 基准、SF 字体、超椭圆圆角、iOS 组件语义。
- 安卓：dp/sp 基准、Roboto/Noto、真圆角、M3 组件语义与 `MaterialTheme`。
- 缺口：没有 300 套成品设计；`styles/` 是 12 套原创种子，风格转换只到「色板 + 字阶 + 形状 + 间距」，不生成页面布局。
- 为什么不做 300 套：版权（不搬运 DESIGN.md 正文）+ 质量（多数散文格式无法机械转写）+ 边际收益低。
- 2026-12 整合：nowinandroid 的主题分层（`NiaTheme` + `LocalBackgroundTheme`/`LocalGradientColors`）、动态取色（Android 12+）、截图测试（Roborazzi/Paparazzi）做法已改写进 `references/design.md`；平板断点与无障碍专节已补。

### 2 动效
- iOS：SwiftUI 声明式动画 + Expo/RN。
- 安卓：Compose 动画（`animate*AsState`、`AnimatedVisibility`、`AnimatedContent`、`SharedTransitionLayout`）+ RN Reanimated。
- 关键差异：**没安卓实测帧率**。iOS 的 60fps 结论不成立，需 Perfetto / gfxinfo 重测。
- 缺口：无成品动效组件库。
- 2026-12 整合：`android/animation-samples` 的 MotionCompose 动效体系（Fade / SharedAxis / SharedTransform / AnimatedVisibility / Loading）与 compose-samples 关键屏的收敛动效，已改写进 `references/motion.md`；动画 API 用法见 `references/code.md`。

### 3 付费墙
- iOS：实拍图 + 用户情绪数据（backlash%）、StoreKit 2 实现。
- 安卓：Play Billing 5.x+、必须走 Play 结算（数字商品）、3 天内不 ack 自动退款。
- 缺口：没有安卓侧付费墙转化实验数据；结构建议来自通用订阅模式，需自测。
- 2026-12 整合：Billing 断连/重试/待支付（pending purchases）处理、本地缓存与服务器校验收敛写法补进 `references/flows.md` 的骨架。

### 4 ASO
- iOS：100 字符关键词字段 + 多尺寸截图 + Product Page Optimization。
- 安卓：**无关键词字段**；标题 30 / 短描述 80 / 完整描述 4000；截图一套规格；Feature graphic 1024×500 必填；商店商品详情实验做 A/B。
- 缺口：无 Play 商店页数据集；`scripts/store-assets` 只做规格校验，不做关键词建议。

### 5 市场数据
- iOS：Stringers 私有 API（`STRINGERS_API_KEY`）为 `cli/stringer` 提供下载/收入估算。
- 安卓：Play 公开安装量分档、评分、评论；收入不公开。工具：`google-play-scraper`（MIT）。
- 本仓库：只写方法与合规，不内置 API key、不镜像数据、不做实时榜单承诺。

### 6 上架预检
- iOS：26 条（Info.plist、PrivacyInfo、ATT、Sign in with Apple、截图尺寸…）。
- 安卓：30 条，`rules/play-preflight-rules.json` 单一规则源；检测器支持原生 / Expo / Flutter；退出码 0/1/2/3；支持忽略与白名单。
- 这是**唯一接近 1:1 对齐**的一轨。

### 7 推广视频
- iOS：814 条 TikTok 素材（素材本身归 Stringers）。
- 安卓：同样发 TikTok/Reels/Shorts，但落地页是 Play 商店深链；素材规格 1080×1920、9:16。
- 缺口：无素材库、无投放数据。

## 技术栈差异速查

| 维度 | iOS 常见做法 | 安卓 / 本仓库 |
|---|---|---|
| UI 框架 | SwiftUI / Expo RN | Jetpack Compose（Kotlin） |
| 主题机制 | `Color` / `Font` 硬编码或 asset catalog | `MaterialTheme` + `ColorScheme` + `Typography` + `Shapes` |
| 构建产物 | .ipa | .aab（Play 必须）/ .apk |
| 发布 | App Store Connect | Play Console |
| 审核敏感点 | ATT、隐私清单、Sign in with Apple、IAP | targetSdk、Data safety、账号删除、Billing、导出组件 |
| 分发实验 | TestFlight | 内测轨道（internal/closed testing） |
| 深链 | Universal Links | App Links（`intent-filter` + assetlinks.json） |

## 已知缺口与优先级

> 2026-12 整合后的状态：品牌色生成（palette）、平板断点、无障碍、Compose 实现细节（code.md）、主题分层与架构（nowinandroid）、关键屏动效（compose-samples / animation-samples）已补；剩余缺口如下。

1. **高（本机无法完成）**：动效帧率实测基线——协议、采集脚本（`scripts/fps-collect.sh`）与待填基线表已给（[perf-baseline.md](perf-baseline.md)），**数值仍需真机**；执行顺序见 [handoff.md](handoff.md)。
2. **已补模板**：Play 商店页实验——截图顺序 3 套、标题/短描述变体规则、样本量与判定标准见 [aso-experiments.md](aso-experiments.md)；`play.google.com` 抓取工具仍未做（合规 + 非必需）。
3. **中**：更多风格种子（目标 20+ 套）：现有 12 套 + 任意品牌色一键生成（`scripts/palette`），但成品风格包仍少。
4. **中**：付费墙组件（Compose 版 paywall 模板）——`references/flows.md` 有 Billing 代码骨架，无整页 paywall 模板。
5. **低**：视频素材库（受版权与拍摄成本限制）。
6. **低**：`skills/android-stack` 的编排层只做了「七轨路由 + 不做什么」，子技能拆分（每轨独立 skill）未拆。

## 交接

剩余缺口已不是「缺内容」，而是「缺本机环境（JDK / 真机 / Play Console）」；电脑端执行队列与验收命令见 [handoff.md](handoff.md)，规则官方依据见 [official-refs.md](official-refs.md)。
