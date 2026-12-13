# 付费墙 / Onboarding / 权限流程（含 Google Play Billing）

三件事放在一篇：怎么让用户愿意付（付费墙与 onboarding）、怎么合法收钱（Billing 实现与政策红线）、什么时候要权限（通知/定位等）。顺序很重要：**先确认能过审，再优化转化**。

## 1. 付费墙设计

### 结构（从上到下）

| 区块 | 内容 | 硬要求 |
|---|---|---|
| 价值主张 | 1 句结果导向标题（「30 天练出…」），不是功能列表 | 与前一步 onboarding 的答案呼应 |
| 社会证明 | 评分/用户数/媒体引用 | 有真实来源才放；没有就不放，别编 |
| 3 条利益点 | 每条「动作 + 结果」，配 1 个图标 | 不超过 3 条，多了没人读 |
| 价格卡 | 月 / 年 / 终身 三档，年付默认选中并标「省 X%」 | X 由真实价格算：`round((月价*12-年价)/(月价*12)*100)` |
| 试用说明 | 「前 3 天免费，之后 ¥XX/年，可随时取消」 | 试用天数、续费周期、金额缺一不可 |
| 主 CTA | 「开始 3 天免费试用」 | 文案写结果，不写「订阅」 |
| 小字 | 自动续费说明 + 服务条款 + 隐私政策 + 恢复购买 | 链接必须可点、可访问 |

### 三条原则

1. **价值前置**：先让用户完成一次核心动作（生成一张图、记录一次、看到一次分析），再弹付费墙。冷启动即弹的转化和留存都差，且容易被判误导。
2. **锚定三档**：年付放中间/高亮，月付做参照，终身做上限锚。不要让月付成为默认选中。
3. **退出可挽留，不能耍赖**：关闭按钮 44dp 以上的「×」常驻；挽留页只能给一次（折扣/延后提醒），不能连续弹 3 层；Android 返回键必须能关掉付费墙。

### do / don't

| do | don't |
|---|---|
| 显示真实本地化价格（来自 `ProductDetails`） | 写死「$4.99」或「限时 5 折」倒计时 |
| 提供「恢复购买」 | 隐藏关闭按钮、伪装系统弹窗 |
| 试用结束前 24h 可取消的说明 | 默认勾选「同意自动续费」 |
| 订阅管理与取消入口（Play 订阅中心深链） | 取消流程比订阅流程多 3 步 |
| 失败态给重试 + 错误码 | 支付失败后无限转圈 |

## 2. Google Play Billing 实现要点

依赖：**2026-08-31 起新应用与更新必须使用 Play Billing Library 8 或更高**（PBL 8 的延期窗口已于 2026-11-01 截止，2026-12-13 复核；PBL 7 已不合规），具体以[官方 release notes](https://developer.android.com/google/play/billing/release-notes)为准。8.0.0 发布于 2025-06-30，2025-12 已有 8.3.0；写死版本前先查 release notes。

```kotlin
dependencies {
    implementation("com.android.billingclient:billing-ktx:8.3.0")   // 8.x；升级前读 migration guide
}
```

连接与查询：

```kotlin
val client = BillingClient.newBuilder(context)
    .setListener(purchasesUpdatedListener)
    .enablePendingPurchases()
    .enableAutoServiceReconnection()   // 7.0+，断线自动重连
    .build()

client.startConnection(object : BillingClientStateListener {
    override fun onBillingSetupFinished(result: BillingResult) { /* result.responseCode == OK 才能查商品 */ }
    override fun onBillingServiceDisconnected() { /* 下次操作前重连 */ }
})

// 查询商品：订阅用 ProductType.SUBS，一次性用 INAPP
val params = QueryProductDetailsParams.newBuilder()
    .setProductList(listOf(
        QueryProductDetailsParams.Product.newBuilder()
            .setProductId("sub_annual")
            .setProductType(BillingClient.ProductType.SUBS)
            .build()
    )).build()
// v7/v8 返回 QueryProductDetailsResult（含 productDetailsList / unfetchedProductList），
// 老版本是 List<ProductDetails>，按所用版本调整；查不到商品先检查 Console 是否激活、包名与签名是否一致。
```

发起购买（**订阅必须带 `offerToken`**，否则 `launchBillingFlow` 返回 `ITEM_UNAVAILABLE`/`DEVELOPER_ERROR`）：

```kotlin
val productDetails = details.productDetailsList.first { it.productId == "sub_annual" }
val offerToken = productDetails.subscriptionOfferDetails!!.first().offerToken
val flowParams = BillingFlowParams.newBuilder()
    .setProductDetailsParamsList(listOf(
        BillingFlowParams.ProductDetailsParams.newBuilder()
            .setProductDetails(productDetails)
            .setOfferToken(offerToken)
            .build()
    ))
    .setObfuscatedAccountId(hashedUserId)   // 便于服务端对账，不要传明文邮箱
    .build()
client.launchBillingFlow(activity, flowParams)
```

处理购买结果（必须确认，否则 3 天后自动退款）：

```kotlin
private val purchasesUpdatedListener = PurchasesUpdatedListener { result, purchases ->
    if (result.responseCode != BillingClient.BillingResponseCode.OK) return@PurchasesUpdatedListener
    purchases?.forEach { purchase ->
        when (purchase.purchaseState) {
            Purchase.PurchaseState.PURCHASED -> {
                // 1) 先把 token 发给服务端校验；2) 校验通过后再发权益
                if (!purchase.isAcknowledged) {
                    client.acknowledgePurchase(
                        AcknowledgePurchaseParams.newBuilder()
                            .setPurchaseToken(purchase.purchaseToken).build()
                    ) { /* 记录结果 */ }
                }
            }
            Purchase.PurchaseState.PENDING -> { /* 展示「处理中」，不要发权益 */ }
            else -> Unit
        }
    }
}

// 恢复购买 / 冷启动核对
client.queryPurchasesAsync(
    QueryPurchasesParams.newBuilder().setProductType(BillingClient.ProductType.SUBS).build()
) { result, purchases -> /* 逐条走服务端校验后恢复权益 */ }
```

服务端校验（不能只信客户端）：

- Google Play Developer API：订阅用 `purchases.subscriptionsv2.get`，一次性商品用 `purchases.products.get`；校验 `packageName`、`purchaseState`、`acknowledgementState`、到期时间。
- 接 Real-time developer notifications（RTDN，Pub/Sub）：续费、取消、暂停、到期都以服务端事件为准，别靠客户端轮询。
- 权益存储用「服务端为准 + 客户端缓存」，缓存要带过期时间，离线时给只读权益。

## 3. Play 政策红线（会直接拒审/下架）

1. **数字商品必须用 Play Billing**：解锁功能、去广告、订阅、虚拟币、内容包都算。实体商品、线下服务、P2P 转账、符合地区条件的替代计费计划除外。
2. **不许外链支付**：应用内不能出现「去官网付款」按钮或可点链接，除非获批「替代计费」「reader app」等计划；文案暗示也不行。
3. **订阅披露**：付费墙必须展示价格、计费周期、试用时长与结束后价格、自动续费、取消方式；缺项按 `PLAY-P03` 处理。
4. **不能诱导性设计**：关闭按钮隐藏/缩小、伪装系统 UI、倒计时造假、试用变直接扣费。
5. **取消要对等**：应用内提供订阅管理入口；取消步骤不能多于订阅步骤。
6. **退款与客服**：商店页留支持邮箱；订阅退款走 Play，不在应用内私收。

## 4. Onboarding 流程

| 步骤 | 目的 | 做法 |
|---|---|---|
| 1 价值页 | 3 秒说清「你能得到什么」 | 1 句话 + 1 张真实界面图，≤2 个按钮（继续 / 跳过） |
| 2 个性化（可选） | 收集 2–4 个偏好，用于后续内容 | 单选/多选大按钮，可跳过，答案要真的被用上 |
| 3 核心动作演示 | 让用户完成第一次成功 | 预填示例数据，引导点击，成功态给正反馈 |
| 4 通知/账号时机 | 在用户拿到价值后再要权限 | 见第 5 节 |
| 5 付费墙（可选） | 转化 | 放在价值动作之后，不要放第一步 |

- 总长 ≤ 5 步，进度指示可用但不要用「1/5」制造压力；每步一个决策。
- 首启不要强制登录：先游客可用，付费/跨设备时再引导账号（有账号体系就必做删除入口，见 `PLAY-C04`）。
- 所有 onboarding 文案可远程配置，方便 A/B（见 `market.md` 的采集方法，别拍脑袋）。

## 5. 权限请求时机

| 权限 | 何时请求 | 不要 |
|---|---|---|
| `POST_NOTIFICATIONS`（Android 13+） | 用户完成首个核心动作后，先展示自绘说明页（「开启提醒，不错过 X」），再调系统弹窗 | 冷启动立刻弹；拒绝后每次启动再弹 |
| 定位（前台） | 用户点「附近的 X」「记录路线」时 | 首页加载即要 |
| 后台定位 | 几乎不该要；确需时先前台授权 + 单独说明页，再申请 | 和前台定位一起弹 |
| 相机/相册 | 用户点「拍照/上传」时 | 安装后首屏批量申请 |
| 通讯录/短信/电话 | 核心功能不依赖就不要（`PLAY-M05`） | 「为了更好服务」式的模糊理由 |

```kotlin
// 通知权限：先 rationale，再系统弹窗；被永久拒绝时跳设置
val launcher = rememberLauncherForActivityResult(
    ActivityResultContracts.RequestPermission()
) { granted -> if (!granted) showSettingsHint = true }

if (!NotificationManagerCompat.from(context).areNotificationsEnabled()) {
    // 展示自绘说明页 → 用户点「开启」→ launcher.launch(Manifest.permission.POST_NOTIFICATIONS)
}
```

- Android 13 起 `POST_NOTIFICATIONS` 是运行时权限，targetSdk ≥ 33 必须在 Manifest 声明（`PLAY-M07`）。
- 拒绝两次后系统不再弹窗，只能引导去设置；文案写「去设置开启」并给 `Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)`。
- 权限被拒不能阻断核心功能，降级方案要写清楚（如手动刷新替代推送）。

## 6. 上线前检查

1. 付费墙展示真实价格、周期、试用、续费、条款/隐私链接、恢复购买（`PLAY-P03`）。
2. 购买成功后 `acknowledge`；3 天内未确认会被退款。
3. 服务端校验 + RTDN 已接；权益以服务端为准。
4. 没有站外支付入口或暗示（`PLAY-P01`）。
5. 商品在 Play Console 已激活，License testers 账号可跑通沙盒购买。
6. onboarding 每一步可跳过，冷启动不强制登录。
7. 通知权限在价值动作之后请求，拒绝后不重复骚扰。

## 7. 完整付费墙页模板（Compose）

结构骨架，**未逐条编译**（主题结构已编译验证，本模板需在真项目里替换包名与商品 ID 后跑一次 `./gradlew :app:assembleDebug`）。状态、价格、试用、恢复购买、条款链接、错误重试都在这里，Billing 调用接到第 2 节的 `BillingClient` 实现即可。

```kotlin
sealed interface PaywallUiState {
    data object Loading : PaywallUiState
    data class Error(val message: String) : PaywallUiState
    data class Ready(
        val plans: List<Plan>,
        val selectedPlanId: String?,
        val purchasing: Boolean = false,
    ) : PaywallUiState
}

data class Plan(
    val id: String,                 // Play Console 商品 ID
    val title: String,              // 例如「年付」
    val priceText: String,          // 用 queryProductDetailsAsync 返回的 formattedPrice，别手写
    val periodText: String,         // 「/ 年」
    val badge: String? = null,      // 「省 40%」「7 天免费试用」
    val trialText: String? = null,  // 「试用 7 天，之后 ¥XX/年」
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PaywallScreen(
    state: PaywallUiState,
    onSelectPlan: (String) -> Unit,
    onPurchase: () -> Unit,
    onRestore: () -> Unit,
    onRetry: () -> Unit,
    onTerms: () -> Unit,
    onPrivacy: () -> Unit,
    onClose: () -> Unit,
) {
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("解锁全部功能") },
                navigationIcon = {
                    IconButton(onClick = onClose) {
                        Icon(Icons.Default.Close, contentDescription = "关闭")
                    }
                },
            )
        },
        bottomBar = {
            if (state is PaywallUiState.Ready) {
                Button(
                    onClick = onPurchase,
                    enabled = state.selectedPlanId != null && !state.purchasing,
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 20.dp, vertical = 12.dp)
                        .navigationBarsPadding()
                        .heightIn(min = 52.dp),
                ) {
                    if (state.purchasing) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(20.dp),
                            strokeWidth = 2.dp,
                        )
                    } else {
                        Text("继续")
                    }
                }
            }
        },
    ) { padding ->
        when (state) {
            PaywallUiState.Loading -> Box(
                Modifier.fillMaxSize().padding(padding),
                contentAlignment = Alignment.Center,
            ) { CircularProgressIndicator() }

            is PaywallUiState.Error -> Column(
                Modifier.fillMaxSize().padding(padding).padding(24.dp),
                verticalArrangement = Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Text(state.message, style = MaterialTheme.typography.bodyLarge)
                Spacer(Modifier.height(16.dp))
                OutlinedButton(onClick = onRetry) { Text("重试") }
            }

            is PaywallUiState.Ready -> Column(
                Modifier
                    .fillMaxSize()
                    .padding(padding)
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 20.dp),
            ) {
                // 1) 价值点：3–4 条，用用户能感知的结果描述，不写功能清单
                Text("开通后你将获得", style = MaterialTheme.typography.titleLarge)
                Spacer(Modifier.height(12.dp))
                listOf("无限导出与云端同步", "全部高级模板", "优先客服支持").forEach {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Default.Check, contentDescription = null)
                        Spacer(Modifier.width(8.dp))
                        Text(it, style = MaterialTheme.typography.bodyLarge)
                    }
                }

                Spacer(Modifier.height(24.dp))

                // 2) 方案卡片：默认不预选（政策要求用户明确选择），价格必须来自 Play
                state.plans.forEach { plan ->
                    val selected = plan.id == state.selectedPlanId
                    OutlinedCard(
                        onClick = { onSelectPlan(plan.id) },
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 6.dp),
                        border = if (selected) {
                            BorderStroke(2.dp, MaterialTheme.colorScheme.primary)
                        } else {
                            BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant)
                        },
                    ) {
                        Row(
                            Modifier.padding(16.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            RadioButton(selected = selected, onClick = { onSelectPlan(plan.id) })
                            Spacer(Modifier.width(8.dp))
                            Column(Modifier.weight(1f)) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Text(plan.title, style = MaterialTheme.typography.titleMedium)
                                    plan.badge?.let {
                                        Spacer(Modifier.width(8.dp))
                                        AssistChip(onClick = {}, label = { Text(it) })
                                    }
                                }
                                Text(
                                    "${plan.priceText} ${plan.periodText}",
                                    style = MaterialTheme.typography.headlineSmall,
                                )
                                plan.trialText?.let {
                                    Text(it, style = MaterialTheme.typography.bodySmall)
                                }
                            }
                        }
                    }
                }

                Spacer(Modifier.height(16.dp))

                // 3) 恢复购买 + 法律条款：必须有，缺了会被拒审（PLAY-P03）
                TextButton(onClick = onRestore) { Text("恢复购买") }
                Row {
                    TextButton(onClick = onTerms) { Text("服务条款") }
                    TextButton(onClick = onPrivacy) { Text("隐私政策") }
                }
            }
        }
    }
}
```

接入要点：

- **价格只信 Play**：`plan.priceText` 必须来自 `queryProductDetailsAsync` 的 `formattedPrice`，写死价格一旦改价就与商店不一致（`PLAY-P03`）。
- **不预选**：让用户点一下方案再点「继续」，避免「默认订阅」争议；试用文案必须写清「试用 X 天，之后自动续费 ¥Y」。
- **购买回调**：`onPurchase` 里走 `launchBillingFlow`；成功回调到 `onPurchased` 后再 `acknowledgePurchase`，失败按 `BillingResponseCode` 分支给文案，别只 Toast「购买失败」。
- **埋点**：`paywall_viewed / plan_selected / purchase_started / purchase_succeeded` 四个事件，参数带 `plan_id` 与 `entry_point`，用于判断哪个入口转化最好（第 1 节）。
- **关闭不拦截**：付费墙必须能关，关闭后回到原页面并降级到免费功能；弹窗式付费墙在冷启动时最多出现一次。
