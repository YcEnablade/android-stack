# 安卓市场调研：可执行采集与赛道表

本仓库**不提供实时榜单**，也不承诺任何「当前排名」。所有结论必须由你自己在目标国家/语言/类目下采集，并在成果里写清「数据来源 + 采集日期 + 样本量」。以下方法只用公开商店页面数据。

## 1. 调研流程

1. **定范围**：国家/地区、语言、类目（如 `TOOLS`、`HEALTH_AND_FITNESS`）、免费/付费、时间窗（近 90 天）。
2. **拉榜单与搜索**：Play 类目榜 Top 50–100 + 目标关键词搜索结果 Top 20–30，去重。
3. **拉应用详情**：安装量区间、评分、评论数、更新时间、内购价格区间、开发者。
4. **拉评论**：每款 100–200 条最新 + 100 条 1 星，做主题聚类。
5. **落表**：按第 5 节模板输出，标注采集日期；不合并不同日期/地区的数据。
6. **给假设**：每个机会点写「证据（几条评论/哪个价位空白）+ 验证方式（A/B 或 MVP）」，不写「预计月入 X」。

## 2. 工具

| 工具 | 用途 | 安装 | 注意 |
|---|---|---|---|
| google-play-scraper（Node） | 榜单、搜索、应用详情、评论 | `npm i google-play-scraper` | 有 `collection`，适合拉类目榜 |
| google-play-scraper（Python） | 应用详情、搜索、评论 | `pip install google-play-scraper` | Python 版无 `collection`，榜单用 Node 或搜索结果替代 |
| facundoolano/aso | 关键词/竞品对比 CLI（Node） | `npm i -g aso` | 输出偏 ASO 视角；字段以 README 为准 |
| RevenueCat《State of Subscription Apps》 | 订阅行业公开报告 | 官网公开下载 | 只引用报告年份+页面结论，不改写数字；不当作自家数据 |
| AppBrain / Sensor Tower / data.ai | 安装量估算、榜单趋势 | 多数付费 | 估算值必须标「估算」与来源；遵守其授权条款 |
| Google Trends | 词热度趋势（相对值） | 网页 | 只表示相对热度，不是绝对搜索量 |

封禁/限流风险：加 1–2 秒间隔，失败重试 ≤3 次，不并发轰炸；遇到 429 直接停，隔天再跑。

## 3. 采集脚本片段

Node：类目榜 + 搜索 + 详情

```js
// collect.mjs  node collect.mjs > raw.json
import gplay from 'google-play-scraper';

const country = 'us', lang = 'en';
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

const top = await gplay.collection({
  collection: gplay.collection.TOP_FREE,
  category: gplay.category.TOOLS,
  num: 50, country, lang,
});

const seen = new Map();
for (const a of top) seen.set(a.appId, a);

for (const term of ['habit tracker', 'sleep sounds', 'focus timer']) {
  const hits = await gplay.search({ term, num: 20, country, lang, fullDetail: true });
  for (const a of hits) if (!seen.has(a.appId)) seen.set(a.appId, a);
  await sleep(1500);
}

const rows = [];
for (const a of seen.values()) {
  const d = await gplay.app({ appId: a.appId, country, lang }).catch(() => null);
  if (!d) continue;
  rows.push({
    collectedAt: new Date().toISOString(),
    country, lang,
    appId: d.appId, title: d.title, developer: d.developer,
    installs: d.installs, score: d.score, ratings: d.ratings,
    reviews: d.reviews, updated: d.updated, price: d.priceText,
    offersIAP: d.offersIAP, iapRange: d.IAPRange ?? null,
    genre: d.genre,
  });
  await sleep(1200);
}
console.log(JSON.stringify(rows, null, 2));
```

Python：评论 + 差评主题素材

```python
# reviews.py  python3 reviews.py com.example.app > reviews.json
import json, sys, time
from google_play_scraper import app, reviews, Sort

pkg = sys.argv[1]
meta = app(pkg, lang="en", country="us")
newest, _ = reviews(pkg, lang="en", country="us", sort=Sort.NEWEST, count=150)
low, _   = reviews(pkg, lang="en", country="us", sort=Sort.MOST_RELEVANT,
                   count=150, filter_score_with=1)
out = {
    "collectedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "package": pkg, "installs": meta.get("installs"), "score": meta.get("score"),
    "newest": [{"score": r["score"], "at": str(r["at"]), "text": r["content"]} for r in newest],
    "oneStar": [{"score": r["score"], "at": str(r["at"]), "text": r["content"]} for r in low],
}
print(json.dumps(out, ensure_ascii=False, indent=2))
```

主题聚类：对差评做人工编码（崩溃/广告/付费/同步/权限/语言/客服），统计每类条数并保留 3 条原话作为证据；样本 <50 条时只写「初步信号」，不下结论。

## 4. 合规边界

- 只采**公开商店页面**数据；不登录、不绕过验证、不采私域（社群、客服工单、他人后台）。
- 遵守 Play 服务条款与目标站点 robots/限速；不批量抓取用户个人信息（评论者 ID、头像）。
- 不伪造评论、不刷榜、不制造假安装量；调研结果不得倒卖或冒充平台官方数据。
- 引用第三方报告/估算时保留来源与授权范围，不复制付费内容原文。
- 成果文件必须含：`source`、`collected_at`、`country`、`lang`、`sample_size`；缺一项视为不可用。

## 5. 输出模板

### 5.1 赛道表

| 应用名 | 包名 | 安装量（区间） | 评分/评论数 | 定价与内购 | 最近更新 | 差评主题（条数） | 备注 |
|---|---|---|---|---|---|---|---|
| 示例 App | com.example.app | 1M+ | 4.32 / 12,340 | 免费 + 年订阅 $29.99 | 2026-11-20 | 广告过多(23)、同步丢数据(11) | 采集日期 2026-12-13 |

### 5.2 机会假设表

| 假设 | 证据 | 风险 | 最小验证 |
|---|---|---|---|
| 差评集中在「同步丢数据」 | 1 星评论 11/100 提及；竞品无跨端同步 | 服务端成本 | 先做本地导出 + 手动同步 MVP |
| 年付 $19.99 档位空缺 | 5 款竞品年付均 ≥$29.99 | 低价获客质量 | 落地页测 $19.99 的点击率 |

### 5.3 结论写法

- 每条结论后跟「（来源：google-play-scraper，US，2026-12-13，样本 50 款）」。
- 不写「安卓市场增长 X%」这类无来源断言；要写就换成「用 market.md 方法采集后填」。
- 安装量是 Play 展示的区间（如 10K+），不是精确值；估算工具的数必须标「估算」。

## 6. 为什么 iOS 数据不能直接迁移

| 维度 | 差异 |
|---|---|
| 榜单口径 | App Store 不公开下载量，榜单算法与 Play 不同；同一名次不代表同量级 |
| 付费习惯 | 地区 ARPU、订阅渗透率、价格敏感度不同，iOS 的定价结论不能照抄 |
| 竞争结构 | 类目头部与长尾分布不同，Play 上工具类常被大厂 + 白牌夹击 |
| 设备与系统 | 低端机占比、Android 版本分布、屏幕尺寸影响功能与素材决策 |
| 分发渠道 | Play 之外还有第三方商店/侧载（地区差异），iOS 只有 App Store |
| 政策 | targetSdk 硬门槛、Data safety、权限审核是 Play 特有，iOS 隐私清单不通用 |

## 7. 自检

1. 每条数据有来源与采集日期，没有「据说」「业内普遍」。
2. 没把估算当精确值，没把区间写成具体下载量。
3. 评论样本说明数量与筛选方式（最新/1 星）。
4. 没有引用付费报告原文或他人截图数字。
5. 结论与证据一一对应，机会假设都带最小验证方案。
