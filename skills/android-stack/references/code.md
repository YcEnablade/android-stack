# 工程与代码规约：分层、状态、测试、打包

这份是「设计/视觉」轨的工程延伸：界面之外的代码结构、状态管理、测试与打包怎么组织。素材来源为 nowinandroid（Apache-2.0）与 `kotlin-footguns`（GPL-3.0，仅作**思路参考**，正文全部用自己的话重写，不复制其文本）。

## 1. 三层与数据流

官方 Android 架构是 data / domain / UI 三层（来源：`nowinandroid:docs/ArchitectureLearningJourney.md`）：

- **单向数据流（UDF）**：事件向下（UI → ViewModel → repository），数据向上（repository 的 Flow → ViewModel → UI）。
- 下层变化驱动上层：repository 的数据变了，UI 自动重组，不靠手动刷新。
- data 层是**唯一事实来源**（source of truth），默认 offline-first：先读本地，再与远端同步；读本地不期望失败，失败发生在「本地与远端对账」时。
- UI 层 = Compose 界面 + ViewModel；ViewModel 接收 use case / repository 的冷 Flow，`combine` / `map` 成单一 UI state，再 `stateIn` 变热。

```kotlin
// 示例片段，未单独编译（本机 P0 只编译验证了 compose-theme 的 Theme.kt；用法对齐 compose-samples）
val uiState: StateFlow<FeedUiState> = repo.feed
    .map { FeedUiState.Success(it) }
    .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), FeedUiState.Loading)
```

## 2. UiState 与事件

- UI state 用 **sealed interface + 不可变 data class**：`Loading` / `Success` / `Error` 枚举穷尽，UI 的 `when` 不漏分支（来源：ArchitectureLearningJourney.md 的 `NewsFeedUiState`）。
- state 只能由数据流变换产生，不允许在 Composable 里 `var` 持有业务状态。
- 用户交互用**普通方法调用**：屏幕接一个 lambda（`followTopic: (String) -> Unit`），内部调 ViewModel 方法；不要发明 EventBus 或全局单例回调。
- 一个屏幕只暴露一个 `uiState`，避免多个 `StateFlow` 在 UI 里拼装导致中间态闪烁。

```kotlin
// 示例片段，未单独编译（本机 P0 只编译验证了 compose-theme 的 Theme.kt；用法对齐 compose-samples）
sealed interface FeedUiState {
    data object Loading : FeedUiState
    data class Success(val items: List<News>) : FeedUiState
    data class Error(val message: String) : FeedUiState
}
```

状态管理 do / don't：

| 想做 | don't | do |
|---|---|---|
| 展开/选中这类瞬时 UI 态 | 塞进 ViewModel 的 uiState | `rememberSaveable` 留在 Composable |
| 页面加载态 | `var isLoading` 与数据分开摆 | 用 sealed state 一个变量表达 |
| 列表数据 | UI 里 `remember { repo.list }` | 从 uiState 读，repo 只出现在 ViewModel |
| 一次性提示（Snackbar） | 塞进 uiState 变成常驻字段 | `SharedFlow` / `Channel` 单独发事件 |
| 跨屏共享状态 | 全局单例 | 提升到共同父级 ViewModel 或 data 层 |

## 3. 收集状态：collectAsStateWithLifecycle

- Compose 里统一用 `collectAsStateWithLifecycle()`（`androidx.lifecycle:lifecycle-runtime-compose`），它会在 STARTED 之后收集、STOPPED 时停，比裸 `collectAsState()` 省电且避免后台收数据。
- 非 Compose 场景（Service、日志）用 `repeatOnLifecycle(Lifecycle.State.STARTED) { flow.collect { ... } }`。
- 只读暴露用 `StateFlow` 而非 `MutableStateFlow`：内部持有可变、对外 `asStateFlow()`；不要在 getter 里 `stateIn`，否则每次取都新建 Flow（思路参考：`kotlin-footguns:readonly-stateflow-cold-to-hot.md`）。
- `SharingStarted.WhileSubscribed(5_000)` 的 5 秒是「旋转屏幕/短暂切后台」的复用窗口，不是魔法值；常驻后台的流用 `Eagerly`，但要有停用理由。

```kotlin
// 示例片段，未单独编译（本机 P0 只编译验证了 compose-theme 的 Theme.kt；用法对齐 compose-samples）
val state by viewModel.uiState.collectAsStateWithLifecycle()
```

## 4. DI：Hilt 还是 Koin

| 维度 | Hilt | Koin |
|---|---|---|
| 机制 | 编译期生成（KSP），依赖图错误编译期暴露 | 运行期 DSL，配置错误运行期才炸 |
| 样板 | 注解 + `@Module` | `module { single { } }` + `startKoin` |
| 测试 | `@HiltAndroidTest` + `HiltAndroidRule` 直接换绑定（nowinandroid 截图测试就这么用） | 测试里重建 module 即可，隔离更轻 |
| 适合 | 多模块、大团队、要编译期保证 | 小应用、快速原型、不想引入 KSP |
| 注意 | 每个 Android 入口都要 `@AndroidEntryPoint` | 启动耗时随 module 数增长 |

默认选 Hilt，模块数 <10 且团队小可换 Koin；两者别混用。ViewModel 注入用 `hiltViewModel()` / `koinViewModel()`，Composable 里不要手动 new repository。

## 5. 错误、重试与超时

- repository 返回值别用「一个 catch-all 包住全函数」：远程解析崩了会被吞成空数据，UI 显示「无内容」。区分网络错误、解析错误、业务错误（思路参考：`kotlin-footguns:repository-flow-conventions.md`）。
- 列表读取用 `Result` 信封或 sealed `LoadResult`；写操作（收藏、已读）直接 `suspend` + 异常交给上层，不要伪造成功。
- 重试只对**幂等读**做，指数退避（1s → 2s → 4s，上限 3 次）；写操作重试要有幂等键。
- 超时用 `withTimeout(10_000)` 包住网络调用，别让转圈无限；UI 侧同时给「重试」按钮。
- 上架前检查：断网启动、超时、500 响应三种情况下界面不白屏、有可操作出口。

## 6. 协程陷阱

- 阻塞 IO（文件、老 SDK）切 `Dispatchers.IO`；CPU 密集切 `Default`；`flowOn` 只影响**上游**，放在 `map` 之后不生效。
- 不要用 `GlobalScope`：用 `viewModelScope` / `lifecycleScope`，页面销毁自动取消。
- `stateIn` 是热化的边界：它需要初始值，且会持有上游；放在属性上，不要放进函数里每次新建。
- 不要在 `suspend` 函数里返回一个「只是构建 Flow」的结果——构建 Flow 本身不挂起，标 `suspend` 会让调用方误以为有 IO（思路参考：`kotlin-footguns:repository-flow-conventions.md`）。
- Compose 里监听非 State 的值用 `snapshotFlow { }`，不要每帧 `LaunchedEffect` 轮询。

## 7. Room 与 DataStore

- Room：查询返回 `Flow<List<T>>` 自动推送；写操作 `suspend`；schema 变更必须写 migration，导出 schema 目录进版本控制，别用 `fallbackToDestructiveMigration()` 上生产。
- DataStore Preferences 存开关/上次选中项；不要用 `SharedPreferences`（同步 IO、无类型安全）。
- 敏感 token 用 EncryptedSharedPreferences 或 Keystore，不要明文进 DataStore。
- 数据库/偏好设置读写都在 data 层，UI 与 ViewModel 不直接碰 DAO。

## 8. 测试三层

| 层 | 工具 | 测什么 | 命令 |
|---|---|---|---|
| 单元 | JUnit + Turbine + coroutines-test | ViewModel 状态流转、repository 映射、纯函数 | `./gradlew test` |
| Compose UI | `createComposeRule` + semantics 查询 | 点击/输入/可见性、状态驱动 UI | `./gradlew connectedAndroidTest` |
| 截图 | Roborazzi（JVM 上跑）+ ATF 无障碍检查 | 像素回归、多尺寸、深色 | `./gradlew recordRoborazziDebug` |

nowinandroid 的截图设施可直接照搬结构（来源：`nowinandroid:core/screenshot-testing/src/main/kotlin/com/google/samples/apps/nowinandroid/core/testing/util/ScreenshotHelper.kt`）：

- `DefaultTestDevices`：phone `640×360dp`、foldable `673×841dp`、tablet `1280×800dp`，dpi 480；`captureMultiDevice` 一次跑三档。
- `DefaultRoborazziOptions`：`changeThreshold = 0f`（像素级对比）、`resizeScale = 0.5`（PNG 减半）。
- 每个设备截图前跑 ATF：`AccessibilityCheckPreset.LATEST`、`failureLevel = Error`，能抓对比度/触控尺寸/标签缺失。
- 尺寸矩阵示例：`NiaAppScreenSizesScreenshotTests` 覆盖宽 400/610/900dp × 高 400/500/1000dp，断言 compact 用 `NavigationBar`、medium/expanded 用 `NavigationRail`（来源：`nowinandroid:app/src/testDemo/.../NiaAppScreenSizesScreenshotTests.kt`）。

注意：截图测试在 JVM/Robolectric 跑，不依赖真机；新增界面先补「默认 + 深色 + 大字体」三张基线，再提交。
截图基线维护流程：

1. 新增/改界面：先跑 `./gradlew recordRoborazziDebug` 生成基线，人工看一遍 diff 再提交。
2. 只改文案/颜色时允许刷新基线，但 diff 必须只落在预期区域；出现整屏位移先查 insets，不要直接接受。
3. CI 跑 `./gradlew verifyRoborazziDebug`，失败即阻断合并；基线图与代码同仓、同 PR 更新。
4. 无障碍失败先修标签/对比度，不要用 suppression 白名单绕过；确属工具误报才写注释说明原因。

## 9. 模块化与 convention plugin

模块类型（来源：`nowinandroid:docs/ModularizationLearningJourney.md`）：

- `app`：装配、顶层导航、`MainActivity`；依赖全部 feature 与所需 core。
- `feature`：按功能拆 `api`（导航 key）+ `impl`（实现与 UI）；impl 只能依赖别人的 api，不能依赖别人的 impl。
- `core`：跨 feature 的公共库（`data` / `database` / `network` / `ui` / `model` / `designsystem`）；core 之间可依赖，但 core 不依赖 feature。
- 杂项：`sync`、`benchmark`、`test`、`app-nia-catalog`（设计系统预览 App）。

convention plugin：把「Compose 开关、Kotlin 版本、compileSdk、测试依赖」收进 `build-logic` 的 Gradle convention plugin，各模块 `plugins { id("app.android.library.compose") }` 一行接入，避免 20 个模块各抄一份 `build.gradle.kts`。规则：新模块只能通过 convention plugin 拿公共配置，模块自己的依赖写在自己文件里。

## 10. R8、versionCode 与 baseline profile

- release 开 `isMinifyEnabled = true` + `isShrinkResources = true`；保留规则至少覆盖：`kotlinx.serialization` 的 `@Serializable` 类、Gson/Moshi 反射模型、Billing 回调、WebView JS 接口。
- `versionCode` 每次发版严格 +1，不复用、不回退；`versionName` 给用户看，两者别混。
- `targetSdk` 跟随 Play 当年要求（每年 8 月前后提高下限），上架前跑 `play-preflight` 确认；不要为省事停在旧版本。
- baseline profile：用 Macrobenchmark 录制启动/滚动关键路径，生成 `baseline-prof.txt` 打进 APK/AAB，减少首帧 JIT；属于「有则更好」，先保证冷启动可测（`./gradlew :benchmark:connectedCheck`）。

## 11. 代码自检

1. UI 层没有直接访问 DAO/网络；ViewModel 只依赖 use case / repository。
2. 每个屏幕一个 `uiState`，`Loading` / `Success` / `Error` 三态都有 UI。
3. 收集状态用 `collectAsStateWithLifecycle`，没有裸 `collectAsState`。
4. 网络调用有超时与重试上限；断网时界面可操作。
5. Room 有 migration，没开破坏性迁移。
6. 每个新界面至少一张截图基线 + 深色 + 大字体。
7. 新模块通过 convention plugin 接入，没有复制粘贴 `build.gradle.kts`。
8. release 构建能过 R8，序列化/Billing 类未被裁掉。
