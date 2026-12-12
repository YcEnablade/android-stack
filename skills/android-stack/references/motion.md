# 安卓动效：Compose 与 Expo/RN 的可执行参数

动效问题先分两类：**参数不对**（时长、缓动、位移距离）查表改；**掉帧**（jank）按第 4 节流程测，不要靠「感觉卡」。所有数值是设计基线，不是平台强制值。

## 1. Compose 动效分类

| API | 用途 | 何时用 |
|---|---|---|
| `animate*AsState` | 单个值随状态变化（`animateDpAsState` / `animateFloatAsState` / `animateColorAsState` / `animateOffsetAsState`） | 展开高度、透明度、颜色、位移 |
| `animateContentSize()` | 容器尺寸变化时自动补间 | 折叠卡片、Accordion、文字展开 |
| `AnimatedVisibility` | 内容进出场（`fadeIn` / `slideInVertically` / `expandVertically` / `scaleIn` 组合） | 提示条、错误文案、浮动按钮 |
| `AnimatedContent` | 同一区域内容切换（`targetState` + `transitionSpec`） | 步骤切换、数字变化、Tab 内容 |
| `Crossfade` | 简单的两态淡入淡出 | 图片/骨架屏切换 |
| `updateTransition` | 多属性共用一条时间轴、按状态插值 | 复杂卡片展开（高度+圆角+颜色同步） |
| `Animatable` | 命令式、可中断、可 `snapTo` | 手势驱动的拖拽、回弹 |
| `rememberInfiniteTransition` | 循环动画 | 呼吸光晕、加载占位（慎用，耗电） |
| `Modifier.animateItem()` | `LazyColumn` 列表项增删/移动 | 列表重排、删除动画 |
| `SharedTransitionLayout` + `sharedElement` / `sharedBounds` | 跨屏共享元素 | 列表图 → 详情大图 |

- 优先声明式（`animate*AsState`），只有需要「跟手 + 松手回弹」时才用 `Animatable` + `anchoredDraggable`。
- 列表用 `Modifier.animateItem()`，不要手动 `animateItemPlacement`（已废弃）。
- 动画做在 `graphicsLayer` / `Modifier.offset` 上，避免触发布局重排：`Modifier.graphicsLayer { scaleX = s; scaleY = s }`。
- 共享元素在 Compose 1.7+ 仍是实验 API，跨 Navigation 支持有限；不稳定时退化为「目标页 scaleIn + 源页 fadeOut」。

## 2. 手势与预测性返回

| 需求 | 做法 |
|---|---|
| 拖拽跟手 | `Modifier.draggable(orientation, state = rememberDraggableState { ... })` |
| 拖到阈值吸附 | `anchoredDraggable` + `DraggableAnchors`（BottomSheet 内部已用） |
| 列表内跟手滚动 | `nestedScroll` + `NestedScrollConnection` |
| 侧滑返回 | 系统手势，不要自绘；自绘会与系统冲突 |
| 预测性返回 | `PredictiveBackHandler(enabled) { progress -> ... }`，Android 14+ 生效 |
| 长按拖拽排序 | 组合 `detectDragGesturesAfterLongPress` + `animateItem()` |
| 下拉刷新 | `PullToRefreshBox(isRefreshing, onRefresh)` |

## 3. 标准时长与缓动（M3）

| 类型 | 时长 | 典型场景 |
|---|---|---|
| 短（Short） | 100–200ms，默认 150ms | 按钮状态、图标切换、ripple、chip 选中 |
| 中（Medium） | 200–300ms，默认 250ms | 卡片展开、BottomSheet、页面内切换 |
| 长（Long） | 300–500ms，默认 400ms | 全屏转场、共享元素、复杂编排 |

```kotlin
// 示例片段，未单独编译；M3 常用曲线，直接复用（缓动 API 经 compose-theme 编译链路同版本 Kotlin 验证）
val EmphasizedDecelerate = CubicBezierEasing(0.05f, 0.70f, 0.10f, 1.0f) // 进入，快起慢停
val EmphasizedAccelerate = CubicBezierEasing(0.30f, 0.00f, 0.80f, 0.15f) // 退出，慢起快走
val StandardEasing       = CubicBezierEasing(0.20f, 0.00f, 0.00f, 1.0f)  // 通用
val FastOutSlowIn        = CubicBezierEasing(0.40f, 0.00f, 0.20f, 1.0f)  // M3 标准
```

- 进入用 decelerate，退出用 accelerate；同一元素同时进出的容器（如 BottomSheet）用 `StandardEasing`。
- 位移距离：小元素 ≤ 16dp，卡片 ≤ 32dp，全屏 ≤ 屏高 1/4；超过 1/3 屏高改用淡入淡出。
- 弹性：`spring(dampingRatio = 0.8f, stiffness = Spring.StiffnessMedium)` 起步；`DampingRatioLowBouncy` 只用于游戏化反馈。
- 同一屏动画不超过 3 组，错峰用 `delayMillis` 20–40ms，别超过 80ms。

## 4. 60fps 判定与 jank 排查

| 刷新率 | 单帧预算 | 判定 |
|---|---|---|
| 60Hz | 16.67ms | 任意帧 >16.67ms 记为 1 次 jank |
| 90Hz | 11.1ms | 同上 |
| 120Hz | 8.33ms | 同上 |

排查顺序（由浅入深）：

1. **复现并抓基线**：`adb shell dumpsys gfxinfo <package> reset` → 操作 10 秒 → `adb shell dumpsys gfxinfo <package> framestats`。看 `Janky frames` 比例和 P50/P90/P95 帧耗时；经验上 P95 应压在单帧预算内，超过就该查。
2. **Perfetto 看帧**：`adb shell perfetto -o /data/misc/perfetto-traces/trace -t 10s sched freq idle am wm gfx view binder_driver hal dalvik camera input res`，然后 `trace_processor` / Perfetto UI 看 `Choreographer#doFrame`、`RenderThread`、`measure/layout/draw`。
3. **Compose 重组**：Layout Inspector 打开 recomposition counts；高频重组的 Composable 用 `derivedStateOf`、`remember`、稳定 `key`、`ImmutableList` 修。
4. **RN/Expo**：`npx react-native log-android`、`adb shell dumpsys gfxinfo`、Flipper / React DevTools Profiler；Reanimated 动画必须跑在 UI 线程（worklet），`Animated` 用 `useNativeDriver: true`。
5. **基线化**：用 Macrobenchmark + `FrameTimingMetric` 固化成 CI 门槛（例如冷启动 P95 不超过自定阈值），不要引用别家数字当标准。

常见 jank 原因：主线程做 JSON/DB/图片解码；`LazyColumn` 无 `key`；每帧 `Modifier.fillMaxWidth()` 触发重排；`rememberInfiniteTransition` 常驻；在 `onDraw` 里 new 对象；深色模式下重复 `Modifier.shadow`。

> 实测基线表见 [docs/perf-baseline.md](../../../docs/perf-baseline.md)（待电脑端按该文采集后填写）；采集脚本 `scripts/fps-collect.sh`。

## 5. Expo / React Native 动效（可直接跑安卓）

| 工具 | 安装 | 要点 |
|---|---|---|
| Reanimated | `npx expo install react-native-reanimated` | v3+ 用 worklet 跑 UI 线程；`babel.config.js` 最后加 `'react-native-reanimated/plugin'`；v4 需新架构 |
| Moti | `npm i moti` | `MotiView` 声明式 `from`/`animate`，底层 Reanimated；适合入场/循环 |
| Gesture Handler | `npx expo install react-native-gesture-handler` | 根组件包 `GestureHandlerRootView`；手势 + `withSpring` 组合 |
| LayoutAnimation | 内置 | 仅 Android 需 `UIManager.setLayoutAnimationEnabledExperimental(true)`，新架构下优先 Reanimated Layout |
| Animated | 内置 | 位置/透明度动画加 `useNativeDriver: true`；`layout` 属性不能 native driver |

RN 参数与 Compose 对齐：`withTiming(1, { duration: 250, easing: Easing.bezier(0.2, 0, 0, 1) })`；`withSpring({ damping: 18, stiffness: 180 })`。手势结束用 `withSpring` 回弹，不要 `withTiming` 回弹。

## 6. SwiftUI → Compose 映射表（目标覆盖 100 个常用动效，先落地高频 24 条）

| # | SwiftUI | Compose 等价 |
|---|---|---|
| 1 | `.animation(.easeInOut(duration: 0.3), value:)` | `animate*AsState(target, tween(300, easing = FastOutSlowInEasing))` |
| 2 | `withAnimation { state.toggle() }` | 改 state 即可（`animate*AsState` 自动补间）或 `updateTransition` |
| 3 | `.transition(.opacity)` | `AnimatedVisibility(visible, enter = fadeIn(), exit = fadeOut())` |
| 4 | `.transition(.move(edge: .bottom))` | `slideInVertically { it }` + `slideOutVertically { it }` |
| 5 | `.transition(.scale.combined(with: .opacity))` | `scaleIn(initialScale = 0.9f) + fadeIn()` |
| 6 | `.matchedGeometryEffect(id:in:)` | `SharedTransitionLayout` + `Modifier.sharedElement(...)`；不稳定时用 bounds 手写 |
| 7 | `.scaleEffect(1.1)` 动画 | `animateFloatAsState` + `Modifier.graphicsLayer { scaleX = s; scaleY = s }` |
| 8 | `.rotationEffect(.degrees(90))` | `graphicsLayer { rotationZ = deg }` + `animateFloatAsState` |
| 9 | `.offset(x:y:)` 动画 | `Modifier.offset { IntOffset(x.roundToInt(), y.roundToInt()) }` |
| 10 | `.blur(radius:)` | `Modifier.blur(radius.dp)`（API 31+ 有性能注意） |
| 11 | `.opacity()` | `Modifier.alpha(a)` 或 `animateFloatAsState` |
| 12 | `.spring(response:dampingFraction:)` | `spring(dampingRatio = damping, stiffness = Spring.StiffnessMedium)` |
| 13 | `.interpolatingSpring(stiffness:damping:)` | `spring(stiffness = stiffness, dampingRatio = damping)` |
| 14 | `.symbolEffect(.bounce)` | `Animatable` + `LaunchedEffect(key)` 播放 scale 序列 |
| 15 | `.phaseAnimator([...])` | `rememberInfiniteTransition` 或 `LaunchedEffect` 循环 `Animatable` |
| 16 | `.contentTransition(.numericText())` | `AnimatedContent(targetState = value, transitionSpec = { slideInVertically() togetherWith slideOutVertically() })` |
| 17 | `.contentTransition(.opacity)` | `Crossfade(targetState = value)` |
| 18 | `.sheet(isPresented:)` | `ModalBottomSheet` + `rememberModalBottomSheetState` |
| 19 | `.fullScreenCover` | `Dialog(properties = DialogProperties(usePlatformDefaultWidth = false))` 或独立 Nav 目的地 |
| 20 | `.safeAreaInset(edge:)` | `Modifier.windowInsetsPadding(WindowInsets.navigationBars)` |
| 21 | `.scrollTransition` | `LazyListState` 派生值 + `graphicsLayer`（按 item offset 算进度） |
| 22 | `.sensoryFeedback` | `LocalHapticFeedback.current.performHapticFeedback(HapticFeedbackType.LongPress)` |
| 23 | `.navigationTransition(.zoom)` | Navigation Compose `enterTransition = { scaleIn(0.9f) + fadeIn() }` |
| 24 | `Animation.repeatForever(autoreverses:)` | `rememberInfiniteTransition` + `animateFloat(..., infiniteRepeatable(tween(), RepeatMode.Reverse))` |

扩展方法：找 SwiftUI 修饰符 → 找 Compose 对应能力 → 统一套第 3 节时长/缓动 → 在真机上用第 4 节验证。不要为了「像 iOS」引入 iOS 的 0.35s 默认值，安卓用 250ms 更贴合。

## 7. 减少动效（无障碍）

- 系统级「移除动画」会通过 `Settings.Global.ANIMATOR_DURATION_SCALE` 生效，Compose 的 `animate*AsState` / `AnimatedVisibility` 会自动尊重，**不要用 `tween` 自己算时间**。
- 需要强制忽略系统设置时（几乎不需要）用 `@OptIn(ExperimentalComposeUiApi::class) LocalMotionDurationScale`，且要有产品理由。
- RN：`AccessibilityInfo.isReduceMotionEnabled()` 或 Reanimated 的 `useReducedMotion()`，为 `true` 时把时长设 0、只保留透明度切换。
- 循环动画（呼吸、跑马灯）在减少动效时停掉；自动播放视频改为静态首帧 + 播放按钮。
- 动画不是唯一反馈：状态变化同时给文字/图标，避免只靠动效传达。

## 8. MotionCompose 六种模式骨架（可对照改写）

来源：`animation-samples:MotionCompose/` 的 6 个 demo。每个骨架只交代「模式怎么搭」，图片/文案换成你自己的业务。

**Fade**（同区域内容替换，旧内容保持到新内容不透明）：

```kotlin
// 示例片段，未单独编译；对应 animation-samples:MotionCompose/FadeDemo.kt
AnimatedContent(targetState = index, transitionSpec = {
    ContentTransform(
        initialContentExit = fadeOut(snap(delayMillis = 300)),
        targetContentEnter = fadeIn(tween(300, easing = LinearOutSlowInEasing)),
    )
}) { i -> Image(painters[i], contentDescription = null) }
```

**SharedAxis**（步骤前进/后退，位移 + 淡入，进出不重叠）：

```kotlin
// 示例片段，未单独编译；对应 SharedAxisDemo.kt
val exit = 80; val enter = 220
ContentTransform(
    initialContentExit = fadeOut(tween(exit, easing = FastOutLinearInEasing)) +
        slideOutVertically(tween(exit, easing = FastOutLinearInEasing)) { -30.dp.roundToPx() },
    targetContentEnter = fadeIn(tween(enter, delayMillis = exit, easing = LinearOutSlowInEasing)) +
        slideInVertically(tween(enter, delayMillis = exit, easing = LinearOutSlowInEasing)) { 30.dp.roundToPx() },
)
```

方向：比较 `initialState` 与 `targetState`（状态类型需 `Comparable`），前进从下入、后退从上入；滑 30dp，退出 80ms 先走、入场延后 80ms 再 220ms。

**SharedTransform**（卡片展开/折叠，多属性同步 + 共享图标）：

```kotlin
// 示例片段，未单独编译；对应 SharedTransformDemo.kt
val transition = updateTransition(expanded, label = "card")
transition.AnimatedContent(transitionSpec = { fadeThrough() }) { e -> CardContent(e) }
val dividerColor by transition.animateColor(label = "divider") { e ->
    if (e) onSurface.copy(alpha = 0.12f) else Color.Transparent
}
```

要点：`AnimatedContent` 作为 `transition` 的扩展函数调用，与其它属性动画共用一条时间轴；图标/按钮放在 `AnimatedContent` 外面（共享元素不参与内容替换）；`ConstraintLayout` 的引用让高度变化期间仍能连续布局。

**AnimatedVisibility**（提示条/错误文案进出场）：

```kotlin
// 示例片段，未单独编译；对应 AnimatedVisibilityExample.kt
AnimatedVisibility(visible, enter = fadeIn(), exit = fadeOut()) { Banner() }
```

默认淡入淡出即可；想强调出现再叠 `expandVertically() + fadeIn()`，位移别超过自身高度。

**Loading**（骨架屏 + 高光扫过 + 内容淡入）：

```kotlin
// 示例片段，未单独编译；对应 LoadingDemo.kt
val shimmer = rememberInfiniteTransition(label = "shimmer")
placeholderFadeTransitionSpec = { tween(durationMillis = 200) }
contentFadeTransitionSpec = { tween(durationMillis = 200) }
```

高光扫动用 `keyframes { durationMillis = 800 }` 控节奏；占位→内容用 200ms 淡入，不要整屏跳变；`rememberInfiniteTransition` 每屏最多一处，离开屏幕即停。

**CustomCanvas**（自绘 + 顺序动画，走绘制阶段）：

```kotlin
// 示例片段，未单独编译；对应 CustomCanvasAnimation.kt
val y = remember { Animatable(0f) }; val s = remember { Animatable(1f) }
LaunchedEffect("loader") { y.animateTo(0.5f, spec); s.animateTo(3f, spec) }
Circle(Modifier.graphicsLayer { scaleX = s.value; scaleY = s.value; translationY = y.value * size.height })
```

`Animatable.animateTo` 是挂起函数，按顺序写就是顺序动画；多属性一起动放进 `graphicsLayer`，只走绘制阶段、不触发重组/重排。弹簧用 `spring(dampingRatio = Spring.DampingRatioMediumBouncy, stiffness = Spring.StiffnessLow)`。

## 9. 共享元素与预测性返回

Compose 用 `SharedTransitionLayout` + `Modifier.sharedElement` / `sharedBounds`：

```kotlin
// 示例片段，未单独编译；Compose 1.7+ 共享元素 API
SharedTransitionLayout {
    AnimatedContent(targetState = selected, label = "list-detail") { item ->
        if (item == null) List(onSelect = { selected = it }) else Detail(
            item,
            Modifier.sharedBounds(
                rememberSharedContentState(key = "detail-${item.id}"),
                animatedVisibilityScope = this, // AnimatedContentScope 实现了 AnimatedVisibilityScope
            ),
        )
    }
}
```

- 列表图 → 详情大图用 `sharedElement`；容器尺寸变化（卡片 → 全屏）用 `sharedBounds`；`key` 必须全局唯一且两端一致。
- 跨 Navigation 支持有限，不稳定时降级为「目标页 `scaleIn + fadeIn`、源页 `fadeOut`」，别为共享元素硬改导航结构。
- Views 时代的 `GridToPager` / `Motion` 用 `MotionLayout` + `SharedElementTransition`，Compose 里对应上面的写法，两套不要混用。

预测性返回（Android 13 / API 33 起）：

- `PredictiveBackHandler(enabled = true) { progress -> /* progress: Flow<Float>，0→1 */ }`，按进度移动/缩放被退出的内容；系统默认转场已覆盖大多数场景，不要为「更炫」覆盖它。
- Manifest 里 `android:enableOnBackInvokedCallback="true"`；开启后旧的 `onBackPressed()` 在 API 33+ 可能收不到，统一用 `BackHandler` / `OnBackPressedDispatcher`。

## 10. 动效自检

1. 时长落在 150 / 250 / 400ms 三档，有例外就写注释说明。
2. 进入 decelerate、退出 accelerate，没有全用 linear。
3. `dumpsys gfxinfo` 的 P95 在单帧预算内，Janky frames 没有明显尖峰。
4. 动画只改 `graphicsLayer`/`offset`，没有每帧触发 measure/layout。
5. 打开系统「移除动画」后界面仍可用、不空白。
6. Expo 项目确认 Reanimated 插件在 babel 配置最后一项，且手势根容器存在。
