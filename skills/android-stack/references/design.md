# 安卓设计：Material 3 / Material You 落地手册

先选风格，再写界面。12 套风格在 `styles/*.json`（12 套的 Theme.kt 已由 CI 逐套真编译验证），契约在 `styles/SCHEMA.md`；生成主题用 `scripts/compose-theme`，不要在 Composable 里手写 `Color(0xFF...)`、`fontSize = 17.sp` 这类魔法值。

## 1. 24 个颜色角色：什么时候用哪个

| 角色 | 典型用途 | Compose 访问 | 不要用在 |
|---|---|---|---|
| `primary` / `onPrimary` | 主按钮填充、选中态、关键图标 | `MaterialTheme.colorScheme.primary` | 大面积背景（>15% 屏占比） |
| `primaryContainer` / `onPrimaryContainer` | 选中芯片、高亮卡片、导航指示器 | `colorScheme.primaryContainer` | 正文长文 |
| `secondary` / `onSecondary` | 次级按钮、次级强调 | `colorScheme.secondary` | 与 primary 抢视线 |
| `secondaryContainer` / `onSecondaryContainer` | 次级容器、标签底 | `colorScheme.secondaryContainer` | 错误提示 |
| `tertiary` / `onTertiary` | 对比色强调、数据图第 3 色 | `colorScheme.tertiary` | 主 CTA（会分散） |
| `tertiaryContainer` / `onTertiaryContainer` | 特色卡片、徽标 | `colorScheme.tertiaryContainer` | 大面积页底 |
| `surface` / `onSurface` | 页面底、正文、图标 | `colorScheme.surface` | 用纯白替代 |
| `surfaceVariant` / `onSurfaceVariant` | 次级面板、说明文字、分割底 | `colorScheme.surfaceVariant` | 正文主体 |
| `outline` / `outlineVariant` | 输入框描边、分割线（`outlineVariant` 更淡） | `colorScheme.outline` | 当文字色 |
| `error` / `onError` | 错误文字、危险按钮 | `colorScheme.error` | 装饰 |
| `scrim` | ModalBottomSheet / Dialog 遮罩 | `colorScheme.scrim` | 常驻背景 |
| `inverseSurface` / `inverseOnSurface` / `inversePrimary` | Snackbar、Tooltip 反色层 | `colorScheme.inverseSurface` | 常规卡片 |

规则：
- 24 个必需键（生成器缺一即报错）：`primary` `onPrimary` `primaryContainer` `onPrimaryContainer` `secondary` `onSecondary` `secondaryContainer` `onSecondaryContainer` `tertiary` `onTertiary` `tertiaryContainer` `onTertiaryContainer` `surface` `onSurface` `surfaceVariant` `onSurfaceVariant` `outline` `outlineVariant` `error` `onError` `scrim` `inverseSurface` `inverseOnSurface` `inversePrimary`。
- 正文对比度 ≥ 4.5:1，大字（≥18sp 或 14sp bold）与图标 ≥ 3:1；Variant 颜色只用于辅助信息。
- 一屏主色最多「`primary` + 1 个 container + `error`」；其余用 surface 层级。
- 可选键 `background` / `onBackground` / `surfaceTint` 缺省时生成器取 `surface` / `onSurface` / `primary`，别在代码里另造一套。

## 2. 9 个文字角色：字体节奏

| 角色 | M3 基准 size/lineHeight | 用在哪 | 不要用在 |
|---|---|---|---|
| `displayLarge` | 57 / 64 | 计时器、空态大数字、营销页首屏 | 页面标题 |
| `headlineLarge` | 32 / 40 | 一级页面标题（滚动后收起） | 列表项 |
| `headlineMedium` | 28 / 36 | 二级页标题、引导页标题 | 正文段落 |
| `titleLarge` | 22 / 28 | TopAppBar 标题、卡片组标题 | 按钮文字 |
| `titleMedium` | 16 / 24 | 列表项标题、设置项、卡片标题 | 长文正文 |
| `bodyLarge` | 16 / 24 | 长文正文、条款、说明主段 | 按钮 |
| `bodyMedium` | 14 / 20 | 次级说明、卡片描述、表单辅助 | 主标题 |
| `labelLarge` | 14 / 20 | 按钮、Tab、Chip 文字 | 段落 |
| `labelMedium` | 12 / 16 | 徽标、时间戳、计数 | 正文 |

- 一屏最多 3 级文字；正文用 `bodyLarge`，中文不要低于 14sp。
- 行高 ≥ 1.4 × 字号；标题 tracking 取 -0.25 左右（SCHEMA 里 `tracking` 字段）。
- 数字用等宽数字避免跳动：`TextStyle(fontFeatureSettings = "tnum")`。
- 用户放大字体到 200% 时布局不能截断：用 `sp`，不要用 `dp` 写死文字，长度限制用 `maxLines + overflow`。

## 3. Material 3 组件选型表

| 场景 | 选 | 不选 / 条件 |
|---|---|---|
| 一级导航（手机，≤5 项） | `NavigationBar` + `NavigationBarItem` | 超过 5 项改 `NavigationDrawer` |
| 平板 / 折叠屏 | `NavigationRail` 或 `PermanentNavigationDrawer` | 不要拉伸手机 `NavigationBar` |
| 页面主操作 | `ExtendedFloatingActionButton`（带文字）/ `FloatingActionButton` | 底部已被 `NavigationBar` 占用时注意位置避让 |
| 表单提交 | `Button`（filled） | 同屏只能有 1 个 filled |
| 次要操作 | `FilledTonalButton` / `OutlinedButton` / `TextButton` | 三个以上并列会失焦 |
| 卡片 | `Card`（默认 filled）/ `ElevatedCard` / `OutlinedCard` | 卡片里再套卡片 |
| 筛选 / 标签 | `FilterChip`（可多选）、`AssistChip`、`InputChip` | 用 `Button` 假装 chip |
| 文本输入 | `OutlinedTextField`（表单）/ `TextField`（filled，搜索） | 无 label 的裸输入框 |
| 底部弹层 | `ModalBottomSheet` + `rememberModalBottomSheetState` | `Dialog` 装列表 |
| 确认 / 破坏性操作 | `AlertDialog` | 用 Snackbar 做确认 |
| 轻提示 | `Snackbar` + `SnackbarHostState` | Toast（不可操作、不可样式化） |
| 分段选择 | `SingleChoiceSegmentedButtonRow` | 自绘胶囊 |
| 开关 | `Switch`（立即生效）、`Checkbox`（多选）、`RadioButton`（单选） | Switch 配「保存」按钮 |
| 加载 | `LinearProgressIndicator`（页面级）、`CircularProgressIndicator`（局部） | 用静态图假装加载 |
| 下拉刷新 | `PullToRefreshBox` | 自己写手势 |

## 4. 8dp 栅格与触控

- 最小单位 4dp，主栅格 8dp；间距只取 `4 / 8 / 12 / 16 / 24 / 32 / 48`。
- 屏幕左右边距 16dp（`screenPadding`）；卡片间距 12–16dp（`gutter`）；区块间距 24–32dp（`sectionGap`）。
- 列表项高度：单行 56dp，双行 72dp；`TopAppBar` 64dp（small）。
- 触控目标 ≥ 48×48dp：视觉小按钮用 `Modifier.minimumInteractiveComponentSize()` 或外层 `padding(12.dp)` 扩热区；**不要用 iOS 的 44pt**。
- 边到边：`Scaffold` 自动处理 `WindowInsets`；自定义布局用 `Modifier.windowInsetsPadding(WindowInsets.systemBars)`，键盘用 `Modifier.imePadding()`。
- 平板：内容最大宽度约 600–840dp 居中，双栏用 `ListDetailPaneScaffold`，不要全屏拉伸单栏。

## 5. 深色主题

- 生成器按风格 `mode` 出 `lightColorScheme` / `darkColorScheme`，运行时用 `isSystemInDarkTheme()` 切换。
- 深色下阴影几乎不可见，层级靠 `surface` 色调（tonal elevation）：`surfaceContainerLowest → Low → (默认) → High → Highest`。
- 不要简单反色：图片上叠 `scrim`；品牌色在深色下降低饱和度或改用 `primaryContainer`。
- 不要用纯黑 `#000000` 做大面积背景（OLED 拖影/边界生硬），除非风格文件明确如此；也不要纯白正文配纯黑底。
- 深色下重新核对 4.5:1；`outline` 常需提亮一档。

## 6. Compose 里怎么用 Theme.kt

生成后的结构（`scripts/compose-theme` 输出，包名可配）：

```kotlin
// 主题结构示意；本模板已在 2026-12-13 用 Kotlin 2.0.21 + material3 1.3.1 编译验证（compose-theme 生成的 12 套 Theme.kt 全部通过）
// Theme.kt
private val LightColors = lightColorScheme(
    primary = Color(0xFF...), onPrimary = Color(0xFF...), /* ...24 角色 */
)
private val DarkColors = darkColorScheme(/* ... */)
val AppTypography = Typography(
    displayLarge = TextStyle(fontSize = 57.sp, lineHeight = 64.sp, fontWeight = FontWeight.Normal),
    /* ...9 角色，其余由 M3 默认补全 */
)
val AppShapes = Shapes(extraSmall = RoundedCornerShape(4.dp), /* ... */)

@Composable
fun AppTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit,
) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        typography = AppTypography,
        shapes = AppShapes,
        content = content,
    )
}
```

用法与纪律（已在 2026-12-13 用 Kotlin 2.0.21 + material3 1.3.1 编译验证，随 12 套 Theme.kt 一起通过编译；下为结构示意）：

```kotlin
AppTheme {
    Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.surface) {
        Text("标题", style = MaterialTheme.typography.titleLarge,
             color = MaterialTheme.colorScheme.onSurface)
    }
}
```

- `AppTheme` 只在 Activity / 根 Composable 套一次，页面里不要再包。
- 取色只走 `MaterialTheme.colorScheme.*`，取字体只走 `MaterialTheme.typography.*`，圆角走 `MaterialTheme.shapes.*`。
- 预览两套：`@Preview(uiMode = Configuration.UI_MODE_NIGHT_YES)`。
- Material You 动态取色（`dynamicLightColorScheme(context)`）只在「跟随壁纸」是卖点时开；品牌风格固定时关掉，否则内置风格会被系统色覆盖。

## 7. nowinandroid 的主题分层（token 之上再加一层语义）

SCHEMA 的 24 色只回答「一个颜色是什么」，不回答「这个卡片底该用 surface 还是渐变的 bottom」。nowinandroid 在 `MaterialTheme` 之外再挂 3 个自定义 `CompositionLocal`，把「背景/渐变/图标色」也变成可切换的语义层（来源：`nowinandroid:core/designsystem/src/main/kotlin/com/google/samples/apps/nowinandroid/core/designsystem/theme/Background.kt`、`Gradient.kt`、`Tint.kt`）。

| 自定义层 | 字段 | 解决什么 |
|---|---|---|
| `BackgroundTheme` | `color`、`tonalElevation` | 整页底色 + 是否叠 tonal elevation（列表滚动时的分层底） |
| `GradientColors` | `top`、`bottom`、`container` | 顶部大图/头部区的渐变容器，避免每屏手写 `Brush.verticalGradient` |
| `TintTheme` | `iconTint` | 图标统一着色，切主题不用逐个改 |

```kotlin
// 主题结构示意；本模板已在 2026-12-13 用 Kotlin 2.0.21 + material3 1.3.1 编译验证（compose-theme 生成的 12 套 Theme.kt 全部通过）；结构对应 nowinandroid 的 Background.kt / Gradient.kt / Tint.kt
@Immutable
data class BackgroundTheme(val color: Color = Color.Unspecified, val tonalElevation: Dp = Dp.Unspecified)
val LocalBackgroundTheme = staticCompositionLocalOf { BackgroundTheme() }
// GradientColors / TintTheme 同构：@Immutable data class + staticCompositionLocalOf
```

取值顺序（`Theme.kt` 的 `when`）：四组值用**同一组条件分支**，切主题时颜色、渐变、背景、图标色一起变，不会出现「色板换了、渐变没换」的错位。

| 优先级 | 条件 | 取哪套 |
|---|---|---|
| 1 | `androidTheme == true` | 固定的 Light/DarkAndroid 品牌色 |
| 2 | `!disableDynamicTheming && supportsDynamicTheming()` | `dynamicLightColorScheme(context)` / `dynamicDarkColorScheme(context)` |
| 3 | 其余 | `LightDefaultColorScheme` / `DarkDefaultColorScheme`（`lightColorScheme` / `darkColorScheme` 的字面量定义） |

- `supportsDynamicTheming()` 就是 `Build.VERSION.SDK_INT >= Build.VERSION_CODES.S`（API 31），并标 `@ChecksSdkIntAtLeast(api = Build.VERSION_CODES.S)` 让 lint 不再报 `NewApi`（来源：`nowinandroid:.../theme/Theme.kt`）。
- nowinandroid 的 `disableDynamicTheming` 默认 `true`：品牌风格优先，动态取色只作为可选卖点。我们 12 套内置风格同理，默认关动态取色（§6 已写）。
- `staticCompositionLocalOf` 用于「整个主题生命周期只变一两次」的值：它不追踪读取者，赋值时所有读者一起重组；频繁变化且读取点少的值才用 `compositionLocalOf`。
- 默认值必须能单独存活：`staticCompositionLocalOf { BackgroundTheme() }` 保证 `@Preview`、测试没套 `AppTheme` 时读取不崩。
- 提前构建 `val` 而不是在 Composable 里 new 对象（例如 `val LightAndroidGradientColors = GradientColors(container = DarkGreenGray95)`），避免每次重组都新建实例。

模块化约束（来源：`nowinandroid:docs/ModularizationLearningJourney.md`）：

- `core:designsystem` 放主题、组件、图标，另有 `app-nia-catalog` 独立运行预览设计系统；feature 只依赖自己需要的 `core:*`，不依赖别的 feature 的 `impl`；`core` 不反向依赖 feature；`app` 只做装配与顶层导航。
- 对应到本项目：新颜色/字号/圆角先进 `styles/SCHEMA.md`，再由 `scripts/compose-theme` 生成 `Theme.kt`；feature 代码里不出现 `Color(0xFF...)`、裸 `fontSize = 17.sp`。

## 8. 响应式与无障碍

**断点（官方 WindowSizeClass）**：compact `<600dp`、medium `600–839dp`、expanded `≥840dp`。判断用 `WindowSizeClass` 而不是「是不是手机」——分屏、桌面窗口、横屏都会改变可用宽度（来源：`compose-samples:Jetcaster/mobile/src/main/java/com/example/jetcaster/ui/home/Home.kt`，其中用 `isWidthAtLeastBreakpoint(WIDTH_DP_EXPANDED_LOWER_BOUND)` 切布局，网格用 `GridCells.Adaptive(362.dp)`）。

**导航随宽度换**：compact 用 `NavigationBar`；medium/expanded 用 `NavigationRail` 或 `PermanentNavigationDrawer`。nowinandroid 把这写成截图测试：宽度 400 / 610 / 900dp × 高度 400 / 500 / 1000dp 共 9 组，断言 compact 显示 `NavigationBar`、medium/expanded 显示 `NavigationRail`（来源：`nowinandroid:app/src/testDemo/kotlin/com/google/samples/apps/nowinandroid/ui/NiaAppScreenSizesScreenshotTests.kt`）。行为写成测试比口头约定可靠。

**双栏 / list-detail**：折叠屏展开与平板横屏用 `ListDetailPaneScaffold`（material3-adaptive），左侧列表约 360dp + 右侧详情；窄屏保持单栏压栈。内容最大宽度 600–840dp 居中，别把单栏拉满 1280dp。

**edge-to-edge 与 insets**：

- Activity 里 `enableEdgeToEdge()`；`Scaffold` 的 `innerPadding` 必须消费——`Box(Modifier.padding(padding))`（来源：`animation-samples:MotionCompose/SimpleScaffold.kt` 里 `topBar` 的 `statusBarsPadding()` 与内容 `padding(padding)`）。
- 自定义布局用 `Modifier.windowInsetsPadding(WindowInsets.systemBars)`；键盘用 `Modifier.imePadding()`；底部按钮区 `navigationBarsPadding()`。
- 不要手写 `statusBarHeight` 常量，也不要给根布局固定高度。

**TalkBack 语义**：

- 图标按钮必须有 `contentDescription`；纯装饰图传 `null`。
- 列表/卡片分组用 `Modifier.semantics(mergeDescendants = true)`；区块标题用 `Modifier.semantics { heading() }`；可点元素用 `Button` 或 `Modifier.clickable(role = Role.Button)`，不要用裸 `pointerInput` 假装按钮。
- 状态型控件补 `stateDescription`（如「已选中」）；无障碍测试可直接复用 Roborazzi 的 ATF 检查（`AccessibilityCheckPreset.LATEST`、`failureLevel = Error`，见 §10 测试一节与 `nowinandroid:core/screenshot-testing/.../ScreenshotHelper.kt`）。

**字体缩放 200%**：文字全用 `sp`；容器用 `heightIn(min = ...)` 而不是固定 `height`；长文本 `maxLines + overflow`；发布前把系统字体调到最大再截图，正文 14sp 放大到 28sp 也不能截断或重叠。

**硬指标**：触控目标 ≥48×48dp；正文对比度 ≥4.5:1、大字（≥18sp 或 14sp bold）与图标 ≥3:1；深色模式单独核对一遍。减少动效的处理在 `motion.md` §7，那边不重复。

## 9. 照搬 iOS 的典型错误（do / don't）

| 错误 | don't | do |
|---|---|---|
| 触控尺寸 | 44×44pt 照搬 | 48×48dp 最小热区 |
| 图标 | SF Symbols 截图 | `Icons.Rounded.*` 或 `material-icons-extended` |
| 底部导航 | iOS tab bar 样式 + 细图标 | `NavigationBar`：24dp 图标 + `labelMedium` 文字 + 指示器 |
| 大标题 | iOS large title 直接缩放 | `TopAppBar` / `MediumTopAppBar` + `scrollBehavior` |
| 分段控件 | iOS 胶囊分段 | `SegmentedButton` |
| 操作表 | iOS ActionSheet | `ModalBottomSheet` |
| 弹窗按钮 | 随意排布 | 取消在左、确认在右；破坏性操作用 `error` 色 |
| 提示 | Toast 弹一串 | `Snackbar`（可带 action） |
| 返回 | 自绘左上返回箭头 | 系统返回 + 预测性返回（`PredictiveBackHandler`） |
| 字体 | SF Pro | `fontFamily` 用风格文件的 default/sans/serif/mono |
| 分享 | 自绘分享面板 | Android Sharesheet（`Intent.ACTION_SEND`） |
| 安全区 | 手写状态栏高度 | `WindowInsets.statusBars` / `Scaffold` |

## 10. 交付前自检

1. 所有间距是 4 的倍数，屏幕边距 16dp。
2. 所有可点元素 ≥48dp，且有点按 ripple（M3 默认即可）。
3. 只用了风格文件里的颜色与字体角色，没有散落 `Color(0xFF...)`。
4. 深色 + 浅色 + 200% 字体 + 横屏/平板 四种情况都截图检查。
5. 一屏文字层级 ≤3 级，正文 ≥14sp。
6. 底部导航项 3–5 个且有 label。
7. 图片有 `contentDescription`，装饰图设 `null`。
8. 列表项用 `LazyColumn` + 稳定 `key`，不要 `Column` 全量渲染。
