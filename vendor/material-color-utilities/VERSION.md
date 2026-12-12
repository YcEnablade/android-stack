# @material/material-color-utilities（vendored）

- **版本**：`0.4.0`
- **来源**：<https://www.npmjs.com/package/@material/material-color-utilities>（包内 `package.json` 的 repository 指向 <https://github.com/material-foundation/material-color-utilities>，目录 `typescript`）
- **获取方式**：`npm pack @material/material-color-utilities@0.4.0 --registry=https://registry.npmmirror.com`
- **tarball SHA-256**：`2f0b759749846357dd2d9ce0e1d5e8071e5b51bda24178b3d24ba75afa7f723d`
- **许可证**：Apache-2.0，原始 `LICENSE` 已随包保留。

## 裁剪说明

只保留了 `scripts/palette` 计算 Material 3 色板所需的模块，按包内原目录结构存放：

```
hct/cam16.js  hct/hct.js  hct/hct_solver.js  hct/viewing_conditions.js
palettes/tonal_palette.js
temperature/temperature_cache.js
utils/color_utils.js  utils/math_utils.js
```

未包含：`*.js.map`、`*.d.ts`、`quantize/`、`score/`、`blend/`、`scheme/`、`dynamiccolor/`、`dislike/`、`index.js` 等与本工具无关的模块。vendor 文件内容逐字节未改。

## 运行时注意（重要）

0.4.0 的包是 ESM（`"type": "module"`），且部分内部相对导入没写 `.js` 扩展名（例如 `scheme/*.js` 里的 `'../dynamiccolor/dynamic_scheme'`）。Node 原生 ESM 解析这类导入会抛 `ERR_MODULE_NOT_FOUND`。

`scripts/palette` 在运行时用 `node:module` 的 `registerHooks()` 为无扩展名的相对导入补 `.js`，再动态 import 本目录，**不需要修改 vendor 文件**。要求 Node ≥ 18（实测 Node 24.22.1）。

## 对照结果

- `tonal-spot`：24 个角色与官方 `SchemeTonalSpot(seed, isDark, 0)` 在 7 个 seed 上逐值一致（含 `surface` 的 98/6 等 2021 规范值）。
- `content` / `fidelity`：调色板构造与官方一致；官方这两个变体会对部分角色做动态 tone 调整，本工具不复刻该调整，使用与 `tonal-spot` 相同的固定 2021 tone 映射，因此仅保证结构可用、不保证逐值一致。

## 与仓库契约对齐（typography 只输出 9 个角色）

`scripts/palette --style-out` 的 typography 严格取下面两个来源的交集，只输出 9 个角色：

- `styles/SCHEMA.md:40`「## typography（9 个必需角色）」：`displayLarge`、`headlineLarge`、`headlineMedium`、`titleLarge`、`titleMedium`、`bodyLarge`、`bodyMedium`、`labelLarge`、`labelMedium`；
- `styles/SCHEMA.md:67` 校验规则「`typography` 少于 9 个必需角色」直接报错；
- `styles/m3-baseline.json` 的 `typography` 对象恰好是这 9 个键；
- `scripts/compose-theme` 的必需角色集合也是这 9 个。

官方 M3 type scale 是 15 个角色，但本仓库契约取 9 个，`palette` 以仓库为准（早前输出 15 个的版本已收紧，见变更记录）。

## 体积预算

- vendor 内 `.js`：8 个文件，合计 **79,039 B（77.2 KiB）**，在 80KB 预算内；
- `LICENSE` 10,755 B、本 `VERSION.md` 另计，不属于代码预算；
- `scripts/palette` 启动时若发现 `.js` 总量超过 80KB，会在 `--json` 的 `warnings` 与文本报告里报警；
- 该预算由 `tests/test_palette.py` 的 `test_vendor_budget_under_80kb` 固化。

## 变更记录

- 2026-12-13：首次 vendor `0.4.0`（裁掉 `.map`/`.d.ts`/`quantize`/`score`/`dynamiccolor` 等，只留 8 个 `.js`）。
- 2026-12-13：`--style-out` 的 typography 由 15 个角色收紧为 SCHEMA 要求的 9 个；增加 vendor 80KB 预算告警与对应测试。
