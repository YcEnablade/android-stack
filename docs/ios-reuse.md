# iOS 栈到安卓的复用清单

> 对象：[komako-workshop/stringers](https://github.com/komako-workshop/stringers)（iOS 侧 AI 应用栈，MIT）。
> 结论先给：**方法论和设计 token 可复用，模板与数据不可直接搬。** 本仓库只做「翻译 + 重写」，不做镜像。

## 0. 一页结论

| Stringers 的东西 | 安卓能复用吗 | 复用方式 |
|---|---|---|
| 7 轨结构（设计/动效/付费墙/ASO/市场/预检/视频） | ✅ 可以直接复用 | 本技能沿用同一分轨，references 一一对应 |
| 300 份 `DESIGN.md` 的 YAML token（约 51 份有前置数据） | ✅ 可自动转换 | `scripts/compose-theme --stringers` |
| 249 份散文格式设计规格 | ⚠️ 只能半自动 | 正则抽 hex 与字号，输出 `coverage: partial`，人工补 typography |
| 100 个 Expo 动效 | ✅ 可直接跑 | Expo 构建产物就是原生安卓，RN 动效引擎可选 Reanimated |
| 100 个 SwiftUI 动效 | ⚠️ 要翻译 | 逐条改 Compose 动画 API，时长曲线需重测 |
| 付费墙截图与 `backlash %` | ❌ 不可迁移 | Apple 侧定价/退款/用户情绪数据，Play 口径不同 |
| 1000 份美国 iOS 商店页数据 | ❌ 不可迁移 | Play 无 keyword 字段、榜单算法不同 |
| 26 条 iOS 上架预检 | ❌ 不可迁移 | 另写 30 条 Play 规则：`rules/play-preflight-rules.json` |
| 814 条视频广告 | ❌ 不可搬运 | 素材归 Stringers；只借结构，素材自己拍 |
| 520k 应用库 / 430 赛道 | ⚠️ 仅参考 | iOS 下载量不公开、收入不公开，Play 反之，口径不可混用 |

## 1. Stringers 是什么（一句话版）

给 AI 编码代理的开源 iOS 应用栈：**设计规范 + 动效库 + 付费墙实拍 + ASO 数据 + 上架预检 + 广告素材**，全部机器可读、按目录组织，让代理直接读着干活。代码 MIT；文章、拆解、数据集归 Stringers 所有。

## 2. 设计 token：迁移规则

### 2.1 两套 YAML 命名，先归一

| Stringers 写法 | 含义 | 本仓库 schema |
|---|---|---|
| `appearance: light/dark` | 明暗 | `mode` |
| `type: { display, title, body, label }` | 文字角色 | `typography`（9 角色） |
| `radius: { sm, md, lg }` | 圆角 | `shapes`（5 档） |
| `spacing: { unit, page, gap }` | 间距 | `spacing` |
| `colors: { primary, surface, onSurface, ... }` | 色板 | `colors`（24 角色） |
| `brand / name / slug` | 标识 | 同名 |

转换命令：

```bash
python3 scripts/compose-theme --stringers ~/design-md/1password/DESIGN.md --out app/src/main/java/com/example/ui/theme --json
# → Theme.kt（Material3 colorScheme + Typography + Shapes + AppTheme）
```

### 2.2 数值映射对照

| 维度 | iOS | 安卓 | 处理 |
|---|---|---|---|
| 文字大小 | pt（Large 17 / Title 28） | sp，≈1:1 视觉尺度 | 直接沿用数值，行高 +4~8 |
| 触控目标 | 44pt | 48dp（`minTouchTarget: 48`） | 不足 48 的按钮加内边距 |
| 圆角 | continuous corner（超椭圆） | `RoundedCornerShape`（真圆角） | 同数值视觉略小，+2dp 补偿 |
| 间距 | 8pt 网格 | 4dp 基准 | 8/16/24 全部是 4 的倍数，直接沿用 |
| 页面边距 | 16pt | 16dp | 直接沿用；平板加 WindowSizeClass |
| 字体 | SF Pro / SF Mono | Roboto / Noto Sans SC / Roboto Mono | 见 §5 |
| 图标 | SF Symbols | Material Symbols（outlined 最接近） | 语义映射，不按形状硬凑 |
| 阴影 | 大 blur + 低透明 | M3 elevation 0/1/3/6 | 阴影会被 `surfaceTint` 染色，注意 |
| 分隔线 | 0.5pt hairline | 1dp | 用 `outlineVariant` |
| 安全区 | `safeAreaInsets` | `WindowInsets.systemBars` | targetSdk 35 起强制 edge-to-edge |

### 2.3 组件对照（高频 12 个）

| iOS | Material 3 |
|---|---|
| `TabView` 底部栏 | `NavigationBar` |
| Large title 导航 | `LargeTopAppBar` |
| `List` + inset grouped | `LazyColumn` + `ListItem` + 卡片 `Surface` |
| `UISwitch` | `Switch` |
| `UISlider` | `Slider` |
| `UISegmentedControl` | `SegmentedButton`（M3 1.2+） |
| `UIAlertController` | `AlertDialog` / `BasicAlertDialog` |
| Action Sheet | `ModalBottomSheet` |
| `RefreshControl` | `PullToRefreshBox` |
| `TabView` 顶部分段 | `ScrollableTabRow` / `PrimaryTabRow` |
| 左右滑返回 | 系统返回手势 + Predictive Back（Android 14+） |
| 毛玻璃 `.ultraThinMaterial` | 无系统等价；`Modifier.blur()` 仅 Android 12+ 且耗性能 |

### 2.4 圆角与字阶换算示例（1password 风格）

```json
// DESIGN.md 前置（节选）                 → 本仓库 token
"appearance": "dark"                    → "mode": "dark"
"radius": { "sm": 6, "md": 12, "lg": 20 } → "shapes": { "small": 8, "medium": 14, "large": 22, ... }
"type": { "title": { "size": 28 } }     → "typography.headlineMedium": { "size": 28, "lineHeight": 36 }
```

## 3. 动效：两条来源，两种工作量

### 3.1 Expo / React Native（约一半）

- Expo 构建产物就是原生安卓应用，**RN 动效天然可跑**。
- 推荐栈：`react-native-reanimated`（UI 线程动画）+ `react-native-gesture-handler` + `moti`。
- 迁移成本：**低**。把 iOS 的 `Animated.timing` 换成 `withTiming/withSpring` 即可；布局动画用 `LayoutAnimation`/`entering` 系列。

### 3.2 SwiftUI（约一半）

逐条翻 Compose。常用对应：

| SwiftUI | Compose |
|---|---|
| `withAnimation(.easeInOut(duration:))` | `animate*AsState(animationSpec = tween(...))` |
| `.spring(response:dampingFraction:)` | `spring(dampingRatio, stiffness = Spring.StiffnessMedium)` |
| `.transition(.move(edge:))` | `AnimatedVisibility(enter/exit = slideIn/Out)` |
| `matchedGeometryEffect` | `SharedTransitionLayout` / `AnimatedContent`（1.7+） |
| `.animation(.spring, value:)` | `animateFloatAsState(...)` + key |
| `phaseAnimator` | `rememberInfiniteTransition` 或 `Animatable` |
| `contentTransition(.numericText())` | `AnimatedContent` + 数字滚动 |
| 拖拽 + 回弹 | `Modifier.pointerInput` + `Animatable` 回弹 |

- 时长经验值（不是 iOS 实测的等价）：短 100–200ms、中 200–300ms、长 300–500ms；M3 推荐 `CubicBezierEasing(0.2f, 0f, 0f, 1f)` 作 standard、`(0.05f, 0.7f, 0.1f, 1f)` 作 emphasized。
- **60fps 与 jank 必须重测**：iPhone 实测数据不能当安卓结论。工具：Compose `@Composable` 性能追踪、`Perfetto`、`dumpsys gfxinfo`。
- 别忘无障碍：`Settings.Global.ANIMATOR_DURATION_SCALE`（Animator duration scale）为 0 时动画要能降级。

## 4. 付费墙：结构可借，数据不可借

- **可借**：价值前置、三档锚定、试用前置、取消挽留、年度折价展示顺序、截图的信息层级（标题一句话价值 → 功能三条 → 价格 → CTA）。
- **不可借**：`backlash %`（Apple 退款/差评口径）、166 张截图里的具体定价（美国市场、iOS 用户付费意愿不同）、iOS 的退款政策文案。
- **硬约束（安卓特有）**：数字商品/订阅必须走 **Google Play Billing**；外链支付仅在符合地区性「替代计费」计划并获批时可用。详见 `references/flows.md`。
- 实现要点：`BillingClient` 5.x/7.x、`queryProductDetailsAsync`、`launchBillingFlow`、购买后 `acknowledgePurchase`（3 天内不确认会自动退款）、`queryPurchasesAsync` 做恢复购买、服务端校验 `purchaseToken`。
- 测试：Play Console 内测轨道 + 许可测试账号（License testing），不要用真实支付测。

## 5. 字体与图标

| iOS | 安卓 | 说明 |
|---|---|---|
| SF Pro Text / Display | Roboto / Noto Sans SC | 中文用 Noto Sans SC / 系统默认（思源黑体衍生） |
| SF Mono | Roboto Mono | 等宽场景 |
| SF Pro Rounded | 无系统等价 | 用 `FontFamily.SansSerif` + 圆润字重或自带字体 |
| New York（衬线） | Noto Serif / Serif | `FontFamily.Serif` |
| SF Symbols | Material Symbols | 语义优先：`gear`→`Settings`、`trash`→`Delete`、`chevron.right`→`ChevronRight` |
| 图标线宽 | M3 outlined 约 1.5–2dp | 统一 24dp 网格 |

字重映射：`.ultraLight/.light/.regular/.medium/.semibold/.bold/.heavy` → `100/300/400/500/600/700/900`。

## 6. ASO：口径不同，结论不能搬

| | iOS App Store | Google Play |
|---|---|---|
| 关键词字段 | 100 字符独立关键词 | **无**，只能写进标题/短描述/长描述 |
| 标题 | 30 字符 | 30 字符 |
| 副标题 | 30 字符 | 无（短描述 80 字符替代） |
| 描述 | 4000 字符 | 4000 字符 |
| 促销文本 | 170 字符 | 无（What's new 500 字符） |
| 截图 | 多套设备尺寸（6.9/6.5/5.5…） | 一套规格：短边 ≥320、长边 ≤3840、比例 16:9–9:16、≥2 张、无 alpha |
| 图标 | 1024×1024 | 512×512 |
| Feature graphic | 无 | 1024×500，必填 |
| A/B 测试 | Product Page Optimization | 商店商品详情实验（store listing experiments） |
| 榜单依据 | 下载/收入/留存加权 | 安装量 + 留存 + 评分，且 Play 公开安装量分档 |

因此：Stringers 的 1000 份 iOS 商店页结论（关键词密度、截图顺序）**只能当假设**，要在 Play 上用商店实验验证。详见 `references/aso.md`。

## 7. 上架预检：iOS 26 条 → Play 30 条

iOS 专有项的安卓对应物：

| iOS 检查 | 安卓对应 |
|---|---|
| Info.plist 权限描述字符串 | `AndroidManifest.xml` + 运行时权限请求 |
| `PrivacyInfo.xcprivacy` | Play **Data safety** 表单 + 隐私政策 |
| ATT（App Tracking Transparency） | 广告 ID 声明（`AD_ID` 权限 + Data safety） |
| Sign in with Apple | 无强制等价（可选 Google 登录） |
| App Store 截图尺寸 | Play 单一截图规格 |
| 64 位要求 | 同样要求 arm64-v8a |
| — | **新增**：targetSdk 门槛、App Bundle、导出组件、前台服务类型、通知权限、精确闹钟、存储权限、QUERY_ALL_PACKAGES、Play Billing |

完整 30 条：`rules/play-preflight-rules.json`，说明见 `references/preflight.md`，执行：

```bash
python3 scripts/play-preflight ./my-app --json --strict
```

## 8. 市场数据：能借什么、不能借什么

- **能借**：赛道划分思路、竞品拆解模板（定位/定价/截图/评论主题）、「差评即需求」的挖掘方法。
- **不能借**：`520k 应用库 / 430+ 赛道` 是 App Store 侧数据；`stringers.io` 的 API（`STRINGERS_API_KEY wt_…`）是私有服务，本项目不调用、不转售。
- 安卓侧替代：`google-play-scraper`（MIT，抓公开商店页：评分、安装量分档、评论）、`facundoolano/aso`（2023 后基本停更，仅参考）、Play Console 自带的内测数据。
- **合规**：只抓公开页面、控频、不采集个人数据、遵守目标站条款与当地法律；所有数字必须带采集日期。

## 9. 法律与署名

- Stringers 代码 MIT；文章、拆解、数据集归 Stringers。**不搬正文、不镜像数据、不转售**。
- 本仓库原创内容 MIT；引用第三方处见 [ATTRIBUTION.md](ATTRIBUTION.md)。
- 用 `--stringers` 只读用户本地文件，不下载、不缓存、不再分发。

## 10. 复用决策树

```
拿到一个 iOS 设计/规格
├─ 有 YAML 前置吗？
│   ├─ 有 → compose-theme --stringers → Theme.kt（coverage: full）→ 人工校色/字体
│   └─ 无（散文）→ 正则抽 hex → coverage: partial → 按 SCHEMA.md 补齐 9 个文字角色
├─ 动效是 Expo 还是 SwiftUI？
│   ├─ Expo → Reanimated 直接跑，改 withTiming/withSpring
│   └─ SwiftUI → 对照 §3.2 翻 Compose，重测 60fps
├─ 付费墙 → 只借结构，实现换 Play Billing，定价重做 A/B
├─ 商店页 → 只借信息架构，规格按 Play 重写，用商店实验验证
└─ 上架 → 跑 scripts/play-preflight，按 30 条规则逐项修
```

> 安卓侧同类项目（nowinandroid / compose-samples / animation-samples / material-color-utilities）的整合来源与许可，见 [samples-map.md](samples-map.md)。
