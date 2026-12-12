# 规则官方依据：30 条 Play 规则 → 官方文档

`rules/play-preflight-rules.json` 的每条规则都对应 Play / Android 官方文档。本表登记**官方依据链接与本机核对状态码**；核对日期统一为 **2026-12-13**（全表一次性复检，见下节「说明」），未逐行单列日期列；规则是政策摘要，不是法律意见，提交前以 Play Console 实时提示为准。

核对方式：本机（手机，Google 直连）`curl -sL -o /dev/null -w '%{http_code}' -A 'Mozilla/5.0' <url>`，2026-12-13 跑；全部 200。`support.google.com/googleplay/android-developer` 为 Play 政策页，`developer.android.com` 为技术文档。

| 规则 | 官方依据 | URL | 状态 |
|---|---|---|---|
| PLAY-B01 | targetSdk 最低要求（每年上调） | https://developer.android.com/google/play/requirements/target-sdk | 200 |
| PLAY-B02 | Android App Bundle | https://developer.android.com/guide/app-bundle | 200 |
| PLAY-B03 | 64 位 ABI 支持 | https://developer.android.com/ndk/guides/abis | 200 |
| PLAY-B04 | 版本号（versionCode/versionName） | https://developer.android.com/studio/publish/versioning | 200 |
| PLAY-B05 | 发布安全最佳实践（debuggable） | https://developer.android.com/privacy-and-security/security-best-practices | 200 |
| PLAY-B06 | 应用签名与 keystore 管理 | https://developer.android.com/studio/publish/app-signing | 200 |
| PLAY-B07 | R8 代码压缩 | https://developer.android.com/build/shrink-code | 200 |
| PLAY-B08 | 密钥与凭据安全存储 | https://developer.android.com/privacy-and-security/security-best-practices | 200 |
| PLAY-B09 | applicationId 命名 | https://developer.android.com/studio/build/application-id | 200 |
| PLAY-M01 | 网络安全配置（明文流量） | https://developer.android.com/privacy-and-security/security-config | 200 |
| PLAY-M02 | 组件导出与权限（`android:exported`） | https://developer.android.com/guide/topics/manifest/activity-element | 200 |
| PLAY-M03 | allowBackup 与备份范围 | https://developer.android.com/guide/topics/manifest/application-element | 200 |
| PLAY-M04 | 包可见性（QUERY_ALL_PACKAGES） | https://developer.android.com/training/package-visibility | 200 |
| PLAY-M05 | 敏感权限与用途声明 | https://support.google.com/googleplay/android-developer/answer/9888170 | 200 |
| PLAY-M06 | 位置权限（后台定位） | https://developer.android.com/develop/sensors-and-location/location/permissions | 200 |
| PLAY-M07 | Android 13+ 通知权限 | https://developer.android.com/develop/ui/views/notifications/notification-permission | 200 |
| PLAY-M08 | 前台服务类型 | https://developer.android.com/develop/background-work/services/fgs/service-types | 200 |
| PLAY-M09 | 精确闹钟（schedule exact alarm） | https://developer.android.com/develop/background-work/services/alarms/schedule | 200 |
| PLAY-M10 | 存储权限与媒体访问 | https://developer.android.com/training/data-storage/shared/media | 200 |
| PLAY-C01 | 隐私政策要求 | https://support.google.com/googleplay/android-developer/answer/9859455 | 200 |
| PLAY-C02 | Data safety 表单 | https://support.google.com/googleplay/android-developer/answer/10787469 | 200 |
| PLAY-C03 | 广告 ID 声明 | https://support.google.com/googleplay/android-developer/answer/6048248 | 200 |
| PLAY-C04 | 账号删除要求 | https://support.google.com/googleplay/android-developer/answer/13327111 | 200 |
| PLAY-C05 | 家庭政策（Families） | https://support.google.com/googleplay/android-developer/answer/9893335 | 200 |
| PLAY-C06 | 内容分级与广告声明 | https://support.google.com/googleplay/android-developer/answer/9859655 | 200 |
| PLAY-P01 | Play 结算政策（禁止外部支付导流） | https://support.google.com/googleplay/android-developer/answer/10281818 | 200 |
| PLAY-P02 | Play Billing 集成 | https://developer.android.com/google/play/billing/integrate | 200 |
| PLAY-P03 | 订阅与条款/恢复购买 | https://developer.android.com/google/play/billing/subscriptions | 200 |
| PLAY-D01 | 商店文案字符上限 | https://support.google.com/googleplay/android-developer/answer/9859152 | 200 |
| PLAY-D02 | 商店图形素材规格 | https://support.google.com/googleplay/android-developer/answer/9866151 | 200 |

## 说明

- **M05 / C01–C06 / P01 / D01–D02 的「依据」是 Play 政策页**：政策文本随审核实践更新，链接失效或改版时以 Play Console「政策中心」当前条目为准。
- **B08 与 B05 共用安全最佳实践页**：两者分别对应「硬编码密钥」和「release 可调试」，官方没有各自独立页面，摘要时按小节区分。
- 官方页面改版频繁：链接 404 时优先在 `developer.android.com` 站内搜索规则关键词，不要换成第三方博客。
- 核对脚本（电脑端每季度复跑，用于更新本表日期）：

```bash
python3 - <<'PY'
import re,subprocess,pathlib
t=pathlib.Path("docs/official-refs.md").read_text(encoding="utf-8")
for line in t.splitlines():
    m=re.match(r"\| (PLAY-[A-Z]\d{2}) .*?\| (https://\S+) \| 200 \|",line)
    if not m: continue
    rid,url=m.groups()
    code=subprocess.run(["curl","-sL","-o","/dev/null","-w","%{http_code}","-A","Mozilla/5.0",url],capture_output=True,text=True).stdout
    print(rid,code,url)
PY
```

- 与规则同步：改 `rules/play-preflight-rules.json` 时，本表、`references/preflight.md`、`scripts/play-preflight` 三处一起改，`tests/test_docs_alignment.py` 会检查本表覆盖全部 30 条 ID。
