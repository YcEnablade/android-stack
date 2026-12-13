# 上架预检：30 条 Play 规则与修复

规则唯一事实来源是 `rules/play-preflight-rules.json`；下面 30 条的 ID、severity、标题与它逐字一致，改规则时三处同步（JSON、`scripts/play-preflight`、本文）。

## 命令与退出码

```bash
python3 scripts/play-preflight <project>            # 文本报告
python3 scripts/play-preflight <project> --json     # 机器可读
python3 scripts/play-preflight <project> --strict   # 有 HIGH 也失败
```

- `<project>`：Android 原生、Expo、Flutter 项目根目录都可。
- 退出码：`0` 无问题；`1` 存在 CRITICAL；`2` 加了 `--strict` 且存在 HIGH；`3` 参数错误或内部异常。
- `--json` 输出 `{"findings":[{id,severity,file,line,message,fix}],"counts":{...},"exitCode":n}`，可直接进 CI。
- 白名单：项目根放 `.play-preflight.json`，结构 `{"ignore": ["PLAY-M03"], "exclude": ["legacy/**"]}`（`ignore` 按规则 ID，`exclude` 按相对路径 glob）；单行豁免用 `// play-preflight-ignore: PLAY-XX`（XML 用 `<!-- play-preflight-ignore: PLAY-XX -->`）。
- 豁免要有理由：每条白名单写进 PR 说明，别整类关掉。

## 30 条规则


### PLAY-B01 · HIGH · targetSdk 低于 Play 当前要求

被拒原因：Play 每年上调最低 target API，未达标的更新会被拒收，老应用也会被逐步下架。
改法：`android { defaultConfig { targetSdk = 36 } }`。当前要求（2026-08-31 起生效）：新应用与更新需 **API 36**，Wear OS / Android Automotive 为 35，Android TV / Android XR 为 34，延期窗口已于 2026-11-01 截止（2026-12-13 复核），未升级的更新已无法提交；数值以 [Play 官方 target API 要求](https://developer.android.com/google/play/requirements/target-sdk) 与 Console 提示为准。升级后回归通知权限、前台服务、精确闹钟、存储访问的行为变化。

### PLAY-B02 · MEDIUM · 只配了 APK，未启用 App Bundle

被拒原因：Play 新应用与更新必须用 App Bundle（`.aab`），只上传通用 APK 会被拒绝。
改法：`./gradlew bundleRelease` 产出 `app/build/outputs/bundle/release/app-release.aab`；上传前用 `bundletool build-apks --bundle=... --output=tmp.apks` 验证能生成 split APK。

### PLAY-B03 · HIGH · 缺少 64 位 ABI 支持

被拒原因：Play 要求同时支持 64 位，只有 `armeabi-v7a` 原生库的包会被拒或下架。
改法：`ndk { abiFilters += listOf("arm64-v8a", "armeabi-v7a") }`，或删掉只留 32 位的过滤器；用 `unzip -l app-release.aab | grep lib/` 确认存在 `arm64-v8a`。

### PLAY-B04 · HIGH · versionCode 缺失或非正数

被拒原因：缺 `versionCode` 或上传非递增，Console 直接拒绝该次上传。
改法：`defaultConfig { versionCode = 42; versionName = "1.4.2" }`；CI 用 `versionCode = (System.getenv("BUILD_NUMBER") ?: "1").toInt()`，每次上传递增 1 以上。

### PLAY-B05 · CRITICAL · release 构建可调试或带 testOnly

被拒原因：release 包带 `android:debuggable="true"` 或 `testOnly="true"` 会被 Play 拒绝，并暴露调试面。
改法：删掉 Manifest 里的 `android:debuggable`（含用 `tools:replace` 掩盖的写法），release 变体设 `isDebuggable = false`；验证：
```bash
$ANDROID_HOME/cmdline-tools/latest/bin/apkanalyzer manifest print app-release.apk | grep -i debuggable
```

### PLAY-B06 · CRITICAL · 签名密钥/keystore 疑似入库

被拒原因：签名私钥或 `key.properties` 进了仓库，等于把应用控制权公开，Play 会拒绝并可能封号。
改法：`*.jks`、`*.keystore`、`key.properties` 写进 `.gitignore`，执行 `git rm --cached` 后**轮换密钥**；改用 Play App Signing + CI secret 注入，仓库只留 `keystore.example.properties`。

### PLAY-B07 · LOW · release 未开启 R8 压缩/混淆

被拒原因：本身不算违规，但未压缩的包体大、易反编译，且常与「功能异常/资源缺失」同现。
改法：`release { isMinifyEnabled = true; isShrinkResources = true; proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro") }`；补 keep 规则后回归反射、Gson/Moshi、WebView JS 桥。

### PLAY-B08 · HIGH · 疑似硬编码密钥

被拒原因：AKIA、sk-、AIza 等硬编码密钥进了仓库，Play 可能按安全/隐私问题拒审，泄漏后还会被滥用。
改法：移到 `local.properties`、CI secret、`BuildConfig` 注入或服务端；用 `git grep -nE 'AKIA|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}'` 排查，已泄漏的立即轮换。

### PLAY-B09 · HIGH · applicationId 仍是占位符

被拒原因：`com.example.*`、`com.android.*` 等占位包名会被 Play 拒绝；**包名上架后不可更改，改名等于新应用**（安装量、评论、订阅全部重置）。
改法：`android { defaultConfig { applicationId = "com.yourco.app" } }`，同步改 `namespace`、Manifest 里的 `package`（AGP 8 用 `namespace`）、Google Services 配置与三方 SDK 的包名绑定；上传前用 `./gradlew :app:properties | grep applicationId` 核对。

### PLAY-M01 · HIGH · 允许明文 HTTP 流量

被拒原因：允许明文 HTTP 会在传输中泄漏用户数据，与 Data safety 声明冲突，安全审查会拒。
改法：`<application android:usesCleartextTraffic="false">`；调试用的内网域名放进 `network_security_config.xml` 的 `<debug-overrides>`，release 变体不要包含。

### PLAY-M02 · HIGH · 导出组件未加权限保护

被拒原因：`android:exported="true"` 的组件可被任意应用调用，属于安全风险；Android 12+ 未显式声明 exported 会直接构建失败。
改法：逐个确认，不需要就 `android:exported="false"`；必须导出的加 `android:permission="com.example.permission.X"`，并在 `<permission>` 中声明 `android:protectionLevel="signature"`。

### PLAY-M03 · MEDIUM · allowBackup 开启且未限定范围

被拒原因：默认允许备份/迁移，账号 token、数据库可能被导出，隐私政策与 Data safety 对不上。
改法：含账号或凭证的应用设 `android:allowBackup="false"`；要保留备份就配 `android:dataExtractionRules="@xml/data_extraction_rules"`，在规则里排除凭证类 SharedPreferences 与数据库。

### PLAY-M04 · HIGH · 声明了 QUERY_ALL_PACKAGES

被拒原因：Play 对 `QUERY_ALL_PACKAGES` 审核极严，非启动器/安全类等核心用途会直接拒。
改法：删权限，改 `<queries><package android:name="com.example.target"/></queries>` 或按 `<intent>` 精确声明；确实无法替代时在 Console 提交用途说明与录屏。

### PLAY-M05 · HIGH · 高危权限缺少用途说明

被拒原因：SMS、CALL_LOG、READ_PHONE_STATE、READ_CONTACTS、BODY_SENSORS 等敏感权限要求核心功能依赖 + 权限声明表，缺了就拒。
改法：能删就删；短信验证码改 SMS Retriever API；确需时在 Console 填权限声明、逐条说明用途，并提供功能录屏。

### PLAY-M06 · HIGH · 请求后台定位

被拒原因：后台定位需要单独审核与显著告知，用途说不清或非核心功能会被拒。
改法：优先改前台定位（`ACCESS_FINE_LOCATION` + 前台服务 `type="location"`）；确需后台时先请求前台权限，再单独引导「始终允许」并解释用途，不要与前台权限一起弹。

### PLAY-M07 · MEDIUM · Android 13+ 未声明通知权限

被拒原因：targetSdk ≥33 时未声明 `POST_NOTIFICATIONS`，通知发不出，依赖通知的功能会被判「功能不可用」。
改法：`<uses-permission android:name="android.permission.POST_NOTIFICATIONS"/>`；运行时在用户完成首个价值动作后请求，拒绝后不反复弹（见 `flows.md` 第 5 节）。

### PLAY-M08 · HIGH · 前台服务缺少 type 声明

被拒原因：targetSdk ≥34 的前台服务必须声明 `foregroundServiceType`，缺失会启动崩溃或被拒。
改法：
```xml
<service android:name=".SyncService"
    android:foregroundServiceType="dataSync"
    android:exported="false" />
```
同时申请 `FOREGROUND_SERVICE_DATA_SYNC` 等对应权限，`startForeground(id, notification, type)` 传一致 type。

### PLAY-M09 · MEDIUM · 使用精确闹钟权限

被拒原因：`SCHEDULE_EXACT_ALARM` 需要用户授权且 Play 限制用途（闹钟、日历、计时等），普通提醒用它会被拒。
改法：优先 `AlarmManager.setWindow()`、`setAndAllowWhileIdle()` 或 WorkManager 的近似调度；确需精确时仅闹钟/日历类应用用 `USE_EXACT_ALARM`，并在 Console 说明核心用途。

### PLAY-M10 · MEDIUM · 使用过时或宽泛的存储权限

被拒原因：`MANAGE_EXTERNAL_STORAGE` 需单独审核，`WRITE_EXTERNAL_STORAGE` 在 Android 13+ 已无效，宽泛存储权限易拒。
改法：用 MediaStore / SAF / 照片选择器；读媒体用 `READ_MEDIA_IMAGES|VIDEO|AUDIO`；文件管理器类确需全盘访问时再申请 `MANAGE_EXTERNAL_STORAGE` 并提交说明。

### PLAY-C01 · HIGH · 缺少隐私政策链接

被拒原因：只要收集任何数据就必须有公开可访问的隐私政策，缺失或在应用内打不开都会拒。
改法：应用内「设置 → 隐私政策」可点，Play Console 商店设置填**同一个** URL；内容覆盖收集的数据类型、用途、第三方 SDK、保留期与删除方式；不要用需要登录的链接。

### PLAY-C02 · HIGH · 收集数据但缺少 Data safety 说明

被拒原因：Play Console 的 Data safety 表单与实际收集/共享（含各类 SDK）不一致，是高频拒审项。
改法：逐个 SDK（统计、崩溃、广告、推送、支付）核对收集项与共享对象后填写；新增/移除 SDK 时同步更新，并与隐私政策措辞一致。

### PLAY-C03 · HIGH · 使用广告 ID 但未声明

被拒原因：Manifest 里有 `com.google.android.gms.permission.AD_ID`，Data safety 却声明「不收集广告 ID」，直接判不一致。
改法：在 Data safety 声明广告 ID 的收集与用途（广告、分析）；不做广告就删掉该权限与广告 SDK，并检查合并后 Manifest 里是否被依赖库带回来。

### PLAY-C04 · HIGH · 有账号体系但缺少账号删除入口

被拒原因：有账号体系就必须提供应用内删除入口 + 网页删除入口，只在设置里「清除数据」不算。
改法：设置页加「删除账号」→ 二次确认 → 服务端删除或匿名化；同时提供公开的 `https://example.com/delete-account` 并在 Console 填写该链接；说明删除范围与时长。

### PLAY-C05 · MEDIUM · 可能面向儿童但缺少 Families 配置

被拒原因：目标受众含 13 岁以下却未走 Families 政策，或仍含个性化广告/未审核 SDK，会被拒。
改法：Console「目标受众与内容」如实选择年龄段；进入 Families 就移除个性化广告、改用 Families 认证 SDK、加家长门，并复核隐私政策。

### PLAY-C06 · MEDIUM · 缺少内容分级/广告声明相关材料

被拒原因：未完成 IARC 内容分级问卷，或含广告未在商店页声明、启动即插全屏广告/诱导点击，都属政策违规。
改法：完成 IARC 问卷；商店页勾选「包含广告」；插屏放自然停顿点，关闭按钮 ≥48dp，不做抖动/误触，激励广告明确给什么奖励。

### PLAY-P01 · CRITICAL · 导流到 Play Billing 之外支付

被拒原因：数字商品、订阅、去广告、虚拟币必须走 Google Play Billing；站外支付或可点外链会直接拒/下架。
改法：移除「去官网购买」按钮、文案暗示与 WebView 收银台；接入 Billing（见 `flows.md` 第 2 节）；只有获批地区性「替代计费」或 reader app 计划才可外链。

### PLAY-P02 · HIGH · 存在订阅/内购文案但无 Billing 依赖

被拒原因：应用里有订阅/内购文案，却没有 Billing 依赖与购买流程，属于空壳付费墙，会被判欺骗性。
改法：加 `implementation("com.android.billingclient:billing-ktx:<当前版本>")`，实现 `queryProductDetails → launchBillingFlow → acknowledge`；没接完前先隐藏付费入口，不要留死按钮。

### PLAY-P03 · MEDIUM · 付费墙缺少条款/恢复购买入口

被拒原因：付费墙缺金额、计费周期、试用结束价格、恢复购买或条款链接，违反订阅披露要求。
改法：付费墙展示本地化价格（来自 `ProductDetails`）、周期、试用天数与结束后价格、自动续费说明、「恢复购买」、隐私政策与服务条款链接；缺一项就补（`flows.md` 第 1 节有结构表）。

### PLAY-D01 · MEDIUM · 商店文案超出字符限制

被拒原因：标题 >30、简短描述 >80、完整描述 >4000、What's new >500 时 Console 报错或截断，影响展示与审核。
改法：用 Console 的实时字符计数精简（中文按字符、全角标点也占位）；先删形容词与重复词，不要把关键词堆到超限。

### PLAY-D02 · MEDIUM · 商店图形素材规格不符

被拒原因：图标、feature graphic、截图规格不符会被拒或展示异常（拉伸、透明底、比例错误）。
改法：图标 512×512 无 alpha、feature graphic 1024×500、截图短边 ≥320 长边 ≤3840、比例 16:9–9:16、至少 2 张、无 alpha；上传前跑 `python3 scripts/store-assets <assets-dir>` 校验。

## 发布前 30 分钟 checklist

1. `python3 scripts/play-preflight <project> --json`：无 CRITICAL，HIGH 已修或有书面豁免。
2. `./gradlew clean bundleRelease` 成功；`versionCode` 比上一版大。
3. `.aab` 上传到内部测试轨道，用 License tester 账号跑通订阅/试用/恢复购买。
4. 真机冷启动 3 次、深色模式、200% 字体、横屏/平板各看一遍，无崩溃与截断。
5. 隐私政策 URL 可匿名打开；Data safety 与实际 SDK 逐项对过。
6. 账号删除入口（应用内 + 网页）可用。
7. 通知权限在价值动作后请求，拒绝后不重复弹。
8. 商店素材过 `python3 scripts/store-assets <assets-dir>`；文案字符数在 Console 无红字。
9. targetSdk、64 位、前台服务 type 与当年 Play 要求一致（以 Console 提示为准）。
10. 发布说明（What's new）≤500 字符，写用户可感知的变化。
