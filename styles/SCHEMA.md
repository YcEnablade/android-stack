# Token Schema v1（风格文件契约）

一套风格 = 一个 JSON 文件，`styles/<slug>.json`。转换器 `scripts/compose-theme` 按本文件校验并生成 Compose 主题；校验失败必须报错而不是猜。

```json
{
  "schema": "android-stack/tokens/v1",
  "slug": "kebab-case，唯一，等于文件名",
  "name": "中文名 / English Name",
  "mode": "light | dark",
  "tags": ["中文或英文标签"],
  "description": "一到三句中文：是什么风格、适合什么产品、禁忌是什么",
  "fontFamily": "default | sans | serif | mono",
  "colors": { "…24 个必需角色…" },
  "typography": { "…9 个必需角色…" },
  "shapes": { "extraSmall": 4, "small": 8, "medium": 12, "large": 16, "extraLarge": 28 },
  "spacing": { "unit": 4, "screenPadding": 16, "gutter": 16, "sectionGap": 24, "minTouchTarget": 48 }
}
```

## colors（24 个必需键）

| 键 | 用途 |
|---|---|
| `primary` / `onPrimary` | 主操作、选中态 |
| `primaryContainer` / `onPrimaryContainer` | 主色容器（芯片、卡片高亮） |
| `secondary` / `onSecondary` / `secondaryContainer` / `onSecondaryContainer` | 次级操作 |
| `tertiary` / `onTertiary` / `tertiaryContainer` / `onTertiaryContainer` | 对比强调 |
| `surface` / `onSurface` | 页面底与正文 |
| `surfaceVariant` / `onSurfaceVariant` | 次级面板与说明文字 |
| `outline` / `outlineVariant` | 分割线、描边 |
| `error` / `onError` | 错误态 |
| `scrim` | 遮罩 |
| `inverseSurface` / `inverseOnSurface` / `inversePrimary` | 反色（Snackbar 等） |

可选：`background` / `onBackground` / `surfaceTint`（缺省时转换器分别取 `surface` / `onSurface` / `primary`）。

值格式：`#RRGGBB` 或 `#AARRGGBB`（不带 alpha 时按不透明处理）。

## typography（9 个必需角色）

`displayLarge`、`headlineLarge`、`headlineMedium`、`titleLarge`、`titleMedium`、`bodyLarge`、`bodyMedium`、`labelLarge`、`labelMedium`

每项：

```json
{ "size": 57, "lineHeight": 64, "weight": 400, "tracking": -0.25 }
```

- `size` / `lineHeight` 单位 sp，整数或一位小数
- `weight` 取 100–900 的百位整数
- `tracking` 单位 sp，可负；缺省 `0`
- 未给出的 M3 角色（如 `bodySmall`）由转换器用 M3 基准值补全，并在输出里注明

## shapes / spacing

- `shapes` 五项均为 dp 整数（圆角半径）
- `spacing.minTouchTarget` 必须 ≥ 48（Android 触控基线）
- `spacing.unit` 一般是 4 或 8，其余间距建议是它的整数倍

## 校验规则

转换器对以下情况直接报错（exit 1），不生成主题：

1. 缺 `schema` / `slug` / `mode` / `colors` / `typography`
2. `colors` 少于 24 个必需键，或含无法解析的颜色值
3. `typography` 少于 9 个必需角色，或 `size`/`lineHeight` 非正数
4. `minTouchTarget < 48`
5. `slug` 与文件名不一致

对 `mode` 缺失取 `light`；对多余键忽略但打印 warning。

## Stringers 兼容

`scripts/compose-theme --stringers <DESIGN.md>` 读取 [komako-workshop/stringers](https://github.com/komako-workshop/stringers) 的 iOS 风格文件，映射到本 schema：

| Stringers 键 | 本 schema |
|---|---|
| `appearance` | `mode` |
| `type` | `typography` |
| `radius` | `shapes` |
| `spacing` | `spacing` |
| `brand` / `name` / `slug` | 同级 |

300 个文件里只有约 51 个带 YAML 前置数据；其余是散文规格，只能启发式提取十六进制色值与字号，输出标记 `coverage: "partial"`，缺的 typography 用 M3 基准补全并在结果里列出缺失项——**不编造**。
