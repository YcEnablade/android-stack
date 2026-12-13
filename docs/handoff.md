# 交接书：android-stack（安卓应用作战手册）→ 电脑端 agent

本文件写给**接手继续做的电脑端 agent**：仓库现在到哪一步、哪些已验证、哪些必须用电脑或真机做、按什么顺序做、验收怎么跑。读完这份再读 [../README.md](../README.md) 和 [parity.md](parity.md)。

## 1. 一句话现状

安卓「做 + 优化 + 上架」作战手册已成型：7 轨技能文档（1,597 行 = SKILL.md 70 行 + references 1,527 行）、5 个零依赖命令行工具 + 1 个挑 JDK/SDK 的编译校验脚本、12 套原创风格（**12 套全部编译验证**）、30 条 Play 预检规则、103 个文件的 MIT 仓库。**内容与脚本已在本机（Android proot Ubuntu）验证；12 套 Theme.kt 均已逐套真编译通过（电脑端 8 套 + `scripts/compile-themes` 12/12，负对照有效），并接入 CI `theme-compile` job 每次 push 复跑、日志公开；真机帧率仍未验证**（本机无 adb 设备）。

## 2. 已确认（本机实测，2026-12-13）

| 项 | 结果 |
|---|---|
| `python3 -m unittest discover -s tests -v` | **64 tests OK**（Node ≥22.15 在 PATH 时 0 skip；否则 `OK (skipped=14)`；见第 7 节，电脑端改完要复跑） |
| `play-preflight tests/fixtures/bad-app` | exit 1，命中 30/30 条规则 |
| `play-preflight tests/fixtures/clean-app --strict` | exit 0，0 findings |
| `compose-theme styles/*.json`（`index.json` 是清单，需排除） | 12/12 coverage full，生成 12 个 Theme.kt |
| `palette --seed` | 24 角色；与官方 MCU tonal-spot 逐值 0 差异（7 seed × 2 模式） |
| `store-assets` good/bad | exit 0 / exit 1（8 条发现） |
| 仓库 markdown 链接检查 | 0 broken |
| 规则/文档三处一致 | JSON、preflight.md、play-preflight 的 30 条 ID+severity+标题逐字一致 |
| **集成后手机端复跑（2026-12-13 晚）** | 63 tests OK（现为 64：新增 1 条「CI 保留 theme-compile job」用例 + compile-themes 存在断言）；markdown 链接 0 broken；`bad-app` 35 findings / 30 unique ID；12/12 coverage full |
| **8 套 Theme.kt 编译（2026-12-13 电脑端）** | **8/8 PASS**：Kotlin 2.0.21 + Compose 1.7.5 + material3 1.3.1，`gradle :app:compileDebugKotlin --rerun-tasks` 逐套强制真编译，每套 6–15s，0 个 `e:`；负对照（故意写坏的 Kotlin）以 3 条 `e:` FAIL，证明编译链路真实执行。（逐套日志含本机路径，未随仓库发布） |
| **CI 三 job 全绿（2026-12-13，GitHub Actions run 49072120201，提交 `f0a267e`）** | python 冒烟、`palette（node 22）`、`theme-compile` 全 success；`theme-compile` 实跑 12/12 PASS + 负对照 `PASS(rc=1, e:=1)`。此前的 palette job 用 node 18 会因 `module.registerHooks` 不存在而红，已把 job 提到 node 22、脚本最低要求提到 22.15 |
| **12 套 Theme.kt 编译（2026-12-13，`scripts/compile-themes`）** | **12/12 PASS**，0 个 `e:`；首套 299s（含依赖下载）、其余 18–37s；负对照注入 `Int = "字符串"` 后恰好 1 条 `e: Initializer type mismatch`，编译真失败。CI `theme-compile` job 复跑同一脚本。 |
| 编译版本矩阵 | JDK 17.0.13 (Temurin/Microsoft) / Gradle 8.9 / AGP 8.7.3 / Kotlin 2.0.21 / compose runtime-ui-foundation 1.7.5 / material3 1.3.1 / compileSdk 35 / buildTools 35.0.0 |

## 3. 未确认（仍需电脑/真机）

1. ~~生成的 Theme.kt 没编译过~~ → **已解决（2026-12-13）**：电脑端 8 套 + `scripts/compile-themes` 12/12 全 PASS，`scripts/compose-theme` 模板未做任何修改；`references/*.md` 里 14 处「未在本机编译」已按实测改写——主题结构类片段标注为已验证，motion/Flow 片段如实保留「未单独编译」。
2. **没有真机帧率基线**：`docs/perf-baseline.md` 给了协议与表格，数值全部待填（本机无 adb 设备）。
3. **Play Console 商店实验没有真实数据**：`docs/aso-experiments.md` 是模板，需有已上架应用才能跑 A/B。
4. **Play 规则时效**：30 条是 2026-12 政策摘要，政策会变；官方依据与核对日期见 `docs/official-refs.md`。

## 4. 环境差异

| | 本机（手机 proot Ubuntu 24.04） | 电脑端建议 |
|---|---|---|
| JDK | 无 | JDK 17（Temurin） |
| Android SDK | 无 | SDK Platform 35 + Build-Tools 35 + `ANDROID_HOME` |
| Gradle | 无 | 8.7+，或直接用 Android Studio |
| adb / 真机 | 无 | adb + 一台 60Hz、一台 120Hz 设备（低端机最好也有一台） |
| Node / Python | 有（node 24 / python 3） | 需自备（node ≥22.15、python ≥3.10）；注意 `python` 可能是 WindowsApps 存根（exit 9009），用 `python3` 或真实解释器 |
| 网络 | 手机已开 VPN，Google 直连可用 | 常规网络即可 |

## 5. 文件地图

```
android-stack/
├── README.md                  # 门面：来源、快速开始、七轨、验证表、边界
├── docs/
│   ├── handoff.md             # 本文件：接手入口
│   ├── parity.md              # 七轨逐项对照与缺口清单（改完内容要同步）
│   ├── ios-reuse.md           # iOS 可复用/不可复用决策树
│   ├── samples-map.md         # 安卓同类项目来源、许可、改写落点
│   ├── ATTRIBUTION.md         # 许可与免责
│   ├── official-refs.md       # 30 条规则 → 官方 URL + 核对日期
│   ├── perf-baseline.md       # 真机帧率实测协议 + 待填基线表
│   └── aso-experiments.md     # Play 商店实验模板
├── skills/android-stack/
│   ├── SKILL.md               # 技能入口：形态判定 + 七轨路由（70 行）
│   └── references/            # design 218 / motion 239 / code 144 / flows 346 /
│                              # aso 124 / market 140 / preflight 192 / ads 124
├── styles/                    # SCHEMA.md 契约 + index.json + 12 套风格 JSON
├── rules/play-preflight-rules.json   # 30 条规则的唯一事实来源
├── scripts/                   # play-preflight / compose-theme / palette / store-assets / compile-themes / fps-collect
├── vendor/material-color-utilities/  # 官方色板实现（Apache-2.0，已裁到 8 个 js，79,039B ≤ 80KB 预算）
└── tests/                     # unittest + fixtures（bad-app / clean-app / 素材）
```

改文档时记住：**规则改一处要同步三处**——`rules/play-preflight-rules.json`、`skills/android-stack/references/preflight.md`、`scripts/play-preflight`；`tests/test_docs_alignment.py` 会逐字比对，不同步就红。

## 6. 待办队列（建议顺序）

### P0 · 编译验证（✅ 已完成 2026-12-13，结论 8/8 PASS，模板未改）

复验步骤（隔离工程与工具链路径按你电脑实际位置替换，本次验证用的是 JDK 17 + Gradle 8.9）：

1. 生成与编译一条命令搞定：`bash scripts/compile-themes`（自动逐套生成 `Theme.kt`、塞进隔离工程、强制重编译、跑负对照）。要手工复现再按下面 2–3 步做。
2. 逐个拷进隔离工程的 `app/src/main/java/<包路径>/ui/theme/Theme.kt`，跑
   `gradle -p <隔离工程> :app:compileDebugKotlin --rerun-tasks --offline --console=plain`。
3. 期望每套 exit 0、0 个 `e:`；再故意写坏一处 Kotlin 重跑，应以 `e:` 报错 FAIL（负对照，证明编译链路真实执行）。

逐套编译日志含本机绝对路径，未随仓库发布。

原始队列（已执行完毕，留档）：
1. 把整个仓库复制到一个 Android 工程旁（Windows：`Copy-Item -Recurse android-stack <工程目录>\` 或 `robocopy android-stack <工程目录>\android-stack /E`；Unix：`cp -a`）。
2. 新建空 Compose 工程（`implementation "androidx.compose.material3:material3:1.3.x"`），把 `scripts/compose-theme` 生成的 `Theme.kt` 放进 `app/src/main/java/.../ui/theme/`。
3. `gradle :app:compileDebugKotlin --rerun-tasks`（实际用 compileDebugKotlin 逐套强制重编译，比 assembleDebug 快且够用）。
4. 实测结论：**模板无需修改**，12 套在 Kotlin 2.0.21 + material3 1.3.1 下全部编译通过；README 验证表与 `references/*.md` 标注已按实测更新（2026-12-13）。
5. 顺手跑一次 `python3 -m unittest discover -s tests` 防回归（本次未改动 scripts，预期 64 tests OK）。

### P1 · 真机帧率基线（半天）
按 `docs/perf-baseline.md`：`scripts/fps-collect.sh --package <你的包名> --json` 跑 3 轮，填 `docs/perf-baseline.md` 的基线表；把结论（P95 是否超 16.67ms / janky% 是否 >1%）回填 `motion.md` §4 锚点处。

### P2 · Play 商店实验（有已上架应用再做）
按 `docs/aso-experiments.md`：先换截图顺序，一次一变量，样本够了再判；结果与教训写回该文档「实测记录」节。

### P3 · 可选扩展（有需求再做）
- `scripts/palette` 支持 content/fidelity 的官方 tone 动态调整（现在结构可用、非逐值一致，见 vendor/VERSION.md）。
- ~~更多风格~~ → **已完成（12 套，2026-12-13）**：新增 cobalt-fintech / retro-arcade / high-contrast-a11y / clay-earth，`coverage: full`，且已由 `scripts/compile-themes` 编译通过。
- ~~付费墙模板~~ → **已完成**：`references/flows.md` §7 整页 Compose 模板（状态/价格/试用/恢复购买/条款/重试），未编译。
- 子技能拆分、推广视频素材库、Play Developer API 自动上架（需要服务账号，别默认做）。

### P4 · 时效维护（每季度）
`docs/official-refs.md` 里 30 条官方链接复检一次；Play 政策变更时同步 JSON + preflight.md + 脚本 + 测试。

## 7. 验收命令（电脑端照抄）

本节按 **Windows PowerShell** 写（电脑端默认环境）。macOS/Linux 上把 `$env:TEMP` 换成 `/tmp`、`$LASTEXITCODE` 换成 `echo $?` 即可；不要照抄 Unix 命令到 Windows——本机没有 `grep`/`head`，`bash` 是 WSL 且默认不可用，`/tmp` 也不存在。

```powershell
cd android-stack

# 前置：Node 加入 PATH，否则 palette 的 14 个用例会 skip（见第 4 节）
$env:PATH = "<node 安装目录>;" + $env:PATH
node --version                                  # v24.21.0

# 1) 全量测试：期望 Ran 64 tests、OK（0 skip；无 Node 时 OK (skipped=14)）
python3 -m unittest discover -s tests -v

# 2) bad-app：期望退出码 1，且**唯一规则 ID 数 = 30**
#    注意 findings 是 35 条、--json 是单行，`grep -c '"id"'` 会数成 1，别用
python3 scripts/play-preflight tests/fixtures/bad-app --json > $env:TEMP\bad-app.json
$LASTEXITCODE                                   # 1
python3 -c "import json,os; d=json.load(open(os.path.join(os.environ['TEMP'],'bad-app.json'),encoding='utf-8')); print(len({f['id'] for f in d['findings']}))"   # 30

# 3) clean-app：期望 0 findings、退出码 0
python3 scripts/play-preflight tests/fixtures/clean-app --strict
$LASTEXITCODE                                   # 0

# 4) compose-theme：期望 coverage full（styles/ 下 index.json 是清单，要排除）
python3 scripts/compose-theme styles/m3-baseline.json --out $env:TEMP\theme --json

# 5) palette：期望 light/dark 各 24 角色
python3 scripts/palette --seed '#6750A4' --json

# 6) fps-collect：需 Git Bash / WSL；本机 WSL 实例创建被拒（E_ACCESSDENIED），该项不可验证
#    Git Bash 下：bash scripts/fps-collect.sh --help    # 无 adb 时退出码 3（预期）

# 7) Theme.kt 编译校验：一条命令跑完 12 套 + 负对照（需 JDK 17 + Android SDK 35 + Gradle 8.7+）
#    Git Bash / WSL / macOS / Linux 下：bash scripts/compile-themes
#    期望：12/12 PASS、0 个 e:；负对照 PASS(rc=1, e:=1)
#    没有 JDK/SDK 时先跑 bash scripts/compile-themes --dry-run，只验生成与工程结构
#    该脚本已接入 CI 的 theme-compile job，每次 push 自动复跑，结果见 job summary
```

## 8. 不要做的事

- 不复制 stringers（iOS 侧）的文章、截图、设计文件；只参考其结构，复用边界见 `ios-reuse.md`。
- 不复制 kotlin-footguns 正文（GPL-3.0）；它的选题可以借鉴，文字与代码必须自己写。
- 不伪造实测数据：没有跑过的命令不写「已通过」，基线表留「待填」。
- 不加第三方依赖到 4 个 Python 脚本（标准库、零依赖是设计约束），`palette` 的 Node 依赖已 vendored。
- 不承诺实时榜单/数据（market.md 只给采集方法与合规边界）。

## 9. 回滚

仓库无 git 历史时：改前整目录备份——Unix `cp -a android-stack android-stack.bak-$(date +%Y%m%d)`；Windows `Copy-Item -Recurse android-stack "android-stack.bak-$(Get-Date -Format yyyyMMdd)"`（或 `robocopy`）。本次已备份到 `_handoff_android\android-stack.bak-20261213-0216`。文档改动可单文件还原；若改了规则，三处一起回滚并跑测试。生成的 zip 在 `/sdcard/Download/DSH-Go/android-stack.zip`（手机端，2026-12-13 最后一版 103 文件 / 229114 B），完整 git 历史在 `/sdcard/Download/DSH-Go/android-stack.bundle`；电脑端解压或 `git clone android-stack.bundle` 后即可开工。
