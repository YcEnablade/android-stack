# 真机帧率实测基线（Android）

> 用途：给「动效 / 滚动是否达标」一个可复现的对照表。没有基线数字，就不要说「优化了 30%」。
> 原则：本文件只放**采集协议与模板**，不预填任何实测值。下文表格里的「待填」，必须在电脑端连真机、按第 3 节采集后填写。
> 官方依据：[检查 GPU 渲染](https://developer.android.com/topic/performance/rendering/inspect-gpu-rendering)、[系统跟踪](https://developer.android.com/topic/performance/tracing)、[Macrobenchmark](https://developer.android.com/topic/performance/benchmarking/macrobenchmark-overview)、[Slow rendering](https://developer.android.com/topic/performance/vitals/render)。

## 1. 什么算数、什么不算数

- 算数：release 或 `profileable` 构建；同一台设备、同一系统版本、同一固定手势；每轮 ≥10 秒；抓 3 轮。
- 不算数：debug 构建下结论；模拟器；跨机型比较绝对值（低端机与旗舰机不可比）；把冷启动耗时混进帧率。
- 记录：每份基线必须带设备、系统、刷新率、构建类型、采集日期，缺一项就不能作为回归对照。

## 2. 设备登记表（每台设备一行）

| 设备型号 | SoC | RAM | Android 版本 | 标称 / 实际刷新率 | 构建类型 | 采集日期 | 备注（低端 / 折叠 / 省电） |
|---|---|---|---|---|---|---|---|
| 待填 | 待填 | 待填 | 待填 | 待填 | release / profileable | 待填 | 待填 |

采集设备信息：

```bash
adb shell getprop ro.product.model
adb shell getprop ro.build.version.release
adb shell getprop ro.build.version.sdk
adb shell pm list packages | grep <your.package>
```

刷新率以**开发者选项 → 显示刷新率**的实时浮层为准（标称 120Hz 不等于 App 跑满 120Hz）；系统设置里的「屏幕刷新率」只能作参考。

## 3. 采集步骤（每台设备、每个待测版本）

1. **准备**：`adb devices` 只接一台设备；关闭省电模式 / 自适应电池；亮度固定 50%；关掉自动深色切换；冷启动 App 后静置 10 秒。
2. **固定手势**：进入被测页面，执行同一段操作并写进记录，例如「首页列表从顶滑到底再回顶 ×3」「播放页循环 10 秒」。不同轮次的操作必须一致。
3. **跑脚本**（本仓库 `scripts/fps-collect.sh`）：

```bash
bash scripts/fps-collect.sh --package com.example.app --rounds 3 --seconds 10
```

每轮脚本会 `dumpsys gfxinfo <package> reset`，提示你在设备上做固定手势，10 秒后抓 `framestats`。输出 3 轮 + 合并的 P50/P90/P95 与 janky%；加 `--json` 给 CI / 表格用。脚本只统计完整帧，不生成任何占位数字。

4. **可选：Perfetto 看时间线**（需要定位到具体线程/阶段时）：

```bash
adb shell perfetto -o /data/misc/perfetto-traces/trace -t 10s sched freq idle am wm gfx view binder_driver hal dalvik camera input res
adb pull /data/misc/perfetto-traces/trace
```

用 [ui.perfetto.dev](https://ui.perfetto.dev) 打开，看 `Choreographer#doFrame`、`RenderThread`、`measure/layout/draw` 的长条。

5. **归档**：把脚本文本输出（或 `--json`）存到 `docs/baselines/<设备>-<日期>.txt`，提交前删掉设备序列号等无关信息。

## 4. 指标定义

- **单帧耗时** = `(FRAME_COMPLETED − INTENDED_VSYNC) / 1e6` ms，即端到端帧耗时，包含排队等待。
- **只统计完整帧**：`FLAGS` 最低位为 1（已完成输出）的行；不完整帧不计入分位数，避免把丢帧当成「很快」。
- **P50 / P90 / P95**：对每轮帧耗时升序排列后按 nearest-rank 取；表中给 3 轮合并值，合并前先确认各轮帧数相近（差得太多就分轮看）。
- **janky%**：优先取 `dumpsys gfxinfo` 头部 `Janky frames` 的百分比；脚本同时给「超过单帧预算的帧占比」作为 fallback。两者差 >2 个百分点时，在记录里注明原因（如系统掉帧统计口径不同）。
- **不要用平均帧率代替分位数**：偶发长帧会被平均掉，而 jank 恰恰发生在尾部。

## 5. 验收阈值（本仓库默认，不是 Google 官方标准）

| 刷新率 | 单帧预算 | P95 目标 | janky% 目标 |
|---|---|---|---|
| 60Hz | 16.67ms | ≤16.67ms | ≤5% |
| 90Hz | 11.11ms | ≤11.11ms | ≤5% |
| 120Hz | 8.33ms | ≤8.33ms | ≤5% |

阈值写在基线表里，按产品类型调整：低端机允许 P95 超出一档，但必须在备注里写原因与机型；调整过的阈值要保留修改记录。

## 6. 基线表模板（电脑端按第 3 节采集后填写）

| 设备 | 场景 | 轮次 | 帧数 | P50(ms) | P90(ms) | P95(ms) | Janky% | 达标 | 归因 / 备注 |
|---|---|---|---|---|---|---|---|---|---|
| 待填 | 待填 | 1 | 待填 | 待填 | 待填 | 待填 | 待填 | 是 / 否 | 待填 |
| 待填 | 待填 | 2 | 待填 | 待填 | 待填 | 待填 | 待填 | 是 / 否 | 待填 |
| 待填 | 待填 | 3 | 待填 | 待填 | 待填 | 待填 | 待填 | 是 / 否 | 待填 |
| 待填 | 待填 | 合并 | 待填 | 待填 | 待填 | 待填 | 待填 | 是 / 否 | 待填 |

> 说明：以上全部为占位，禁止直接引用或对外发布；必须用真机采集结果替换。

## 7. 掉帧归因分类

| 现象 | 先看哪段时间 | 常见原因 | 动作 |
|---|---|---|---|
| 帧开始晚、输入到绘制间隔大 | `HANDLE_INPUT_START − INTENDED_VSYNC` | 主线程忙（同步 IO、JSON、DB、图片解码） | 把耗时操作移出主线程 / 预取 |
| 绘制阶段长 | `DRAW_START → SYNC_QUEUED` | 布局层级深、重组过多、无 `key` 的列表 | Layout Inspector 看重组计数与层级 |
| GPU 阶段长 | `SYNC_START → FRAME_COMPLETED` | 过度绘制、大图、阴影/模糊、着色器 | 开发者选项「调试 GPU 过度绘制」 |
| 周期性卡顿 | 固定间隔的长帧 | GC、定时任务、日志刷盘 | Perfetto 对齐 GC / 线程唤醒 |
| 只有首屏卡 | 首帧/前几帧 | 冷启动初始化、同步读配置 | 延迟初始化、启动阶段专项优化 |
| 只有深色模式卡 | 深色场景 | 重复 `Modifier.shadow` / elevation、对比度绘制 | 减少阴影层数与离屏渲染 |

## 8. 复测触发条件

- 升级 targetSdk / AGP / Kotlin / Compose / Reanimated 等渲染相关依赖；
- 主题、布局大改，或列表结构、图片加载策略变化；
- 新增动画库或改动画实现方式；
- 系统大版本或厂商 ROM 更新；
- 每次 release 前至少跑一次，结果写进发布记录；
- 线上反馈卡顿且可复现时，按同一协议补测。

## 9. Android 14+ / 低端机注意

- **高刷自适应**：App 不一定会跑满屏幕标称刷新率，阈值按实测刷新率选，不按包装参数选。
- **可变刷新率（VRR）**：同一场景刷新率可能跳变，记录实际值；测试期间不要改系统显示设置。
- **Android 14+**：升级 targetSdk 后不要新增同步初始化；后台限制本身不直接影响前台帧率，但会影响「切回前台」的首帧。
- **低端机**：以 ≥4GB RAM、60Hz 档位单独登记；release 构建 + 关闭 GPU 调试层后再测（「GPU 渲染模式分析」会明显拖慢结果，测完关掉）。
- **折叠屏 / 平板**：窗口尺寸变化会触发重建与大图加载，单独一行记录。
- 不要在省电模式或机身发烫时测；两轮之间至少间隔 1 分钟。

## 10. 与 CI 的关系

- 长期门槛用 Macrobenchmark + `FrameTimingMetric` 固化到 CI 的固定机型；本文件负责人工真机基线，两者不互相替代。
- 本文件的阈值不要直接硬编码成 CI 断言：先在 CI 跑两周拿到分布，再定机器可用的门槛。

## 11. 参考

- [Inspect GPU rendering speed and overdraw](https://developer.android.com/topic/performance/rendering/inspect-gpu-rendering)
- [System tracing（Perfetto）](https://developer.android.com/topic/performance/tracing)
- [Macrobenchmark overview](https://developer.android.com/topic/performance/benchmarking/macrobenchmark-overview)
- [Slow rendering](https://developer.android.com/topic/performance/vitals/render)
