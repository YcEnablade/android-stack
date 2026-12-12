# 来源、许可与免责

## 本仓库

`android-stack` 是原创的安卓侧作战手册与工具集，与 komako-workshop/stringers 的作者无隶属关系。除另有标注外，本仓库内容以 **MIT** 许可发布。

## 方法来源与复用边界（iOS 侧同类项目）

iOS 侧有一个同类开源项目 [komako-workshop/stringers](https://github.com/komako-workshop/stringers)（MIT），本仓库的组织方式参考了它的分轨思路。关系与边界如下：

- **借鉴**其**方法论结构**（按「设计 / 动效 / 付费墙 / 商店页 / 市场数据 / 上架预检 / 推广视频」分轨、预检规则化、风格文件机器可读），仅思想层面，无隶属关系；
- **不搬运**其文章正文、DESIGN.md、付费墙截图、视频素材与 ASO 数据；
- **不调用**其私有数据管道（其市场数据依赖私有 API 与 API key），本项目不包含、不转售、不镜像这些数据；
- `scripts/compose-theme --stringers` 只读取用户**本地已有**的 DESIGN.md，做格式适配（YAML 前置 → 本仓库 token schema），不下载、不缓存、不再分发。
- 依据：该项目代码为 MIT；其文章、拆解内容与数据集按其自身条款授权。文中链接仅为署名与溯源。

## 第三方引用清单

| 对象 | 许可/性质 | 本项目用法 |
|---|---|---|
| [Android Developers — Material 3](https://developer.android.com/develop/ui/compose/designsystems/material3) | 官方文档 | 组件与 token 语义依据 |
| [android/nowinandroid](https://github.com/android/nowinandroid) | Apache-2.0 | 主题分层、架构与截图测试做法：读源码后**改写**进 `references/design.md`、`references/code.md`，每条标来源路径 |
| [android/compose-samples](https://github.com/android/compose-samples) | Apache-2.0 | 关键屏实现（Jetsnack/Jetcaster/JetLagged/Jetchat/Reply）：改写进 `references/motion.md`、`references/design.md`，标来源路径 |
| [android/animation-samples](https://github.com/android/animation-samples) | Apache-2.0 | `MotionCompose` 的 Fade / SharedAxis / SharedTransform / AnimatedVisibility / Loading 写法：改写进 `references/motion.md` |
| [material-foundation/material-color-utilities](https://github.com/material-foundation/material-color-utilities) | Apache-2.0 | ① 方法论参考；② `scripts/palette` 直接**依赖其官方实现**，代码以原样 vendored 在 `vendor/material-color-utilities/`（保留原 LICENSE，仅裁掉 `.d.ts`/`.map`） |
| [maxrave-dev/kotlin-footguns](https://github.com/maxrave-dev/kotlin-footguns) | **GPL-3.0** | 仅作**思路参考**，用于选题与检查清单（如 Compose 状态、导航、Room 边界）；**未复制任何文字或代码**，故不构成 GPL 传染。若你要把其中整篇搬入，请自行遵守 GPL-3.0 |
| [Google Play 政策中心](https://play.google.com/about/developer-content-policy/) | 官方条款 | 预检规则的依据；规则是对政策的工程化摘要 |
| [facundoolano/google-play-scraper](https://github.com/facundoolano/google-play-scraper) | MIT | 市场调研工具（仅链接，不作为依赖） |
| [RevenueCat 公开报告](https://www.revenuecat.com/state-of-subscription-apps/) | 公开报告 | 订阅付费墙经验参考（引用时注明来源与年份） |
| [Material Symbols](https://fonts.google.com/icons) | Apache-2.0 | 图标映射建议（SF Symbols → Material Symbols） |
| Roboto / Noto Sans | Apache-2.0 / OFL | 字体映射建议 |

## 免责声明

- 预检规则是 Google Play **公开政策**的工程化摘要，**不是法律意见**，也不保证覆盖全部审核拒绝原因。政策与最低 API 要求会变，提交前以 [Play Console](https://play.google.com/console) 的实时提示与政策中心为准。
- 市场调研方法与工具只用于公开数据的合规采集；抓取频率、条款与地域法规由使用者自行确认。
- 12 套内置风格是设计种子，不保证与任何品牌无冲突；商用前自行做商标与视觉审查。
- 本仓库不包含任何 Google、Apple、字节跳动的商标资产；文中出现的品牌名仅用于说明。
