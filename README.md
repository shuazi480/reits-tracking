# 数据中心 REITs 发行进展追踪

在线看板：<https://shuazi480.github.io/reits-tracking/>（**已加密**，打开需输入访问密码，见下方「访问加密」）

追踪国内数据中心 / 智算中心 REITs（公募 + 机构间持有型不动产 ABS）的发行进展：审核状态、估值与倍数、底层资产与容量、募集规模、监管动态。每周更新。

## 文件结构

- `index.html` — 看板页面（纯静态，无外部依赖；读取加密的 `data.enc`，浏览器本地解密后渲染）
- `data.json` — 全部看板数据（唯一数据源，更新页面 = 更新此文件）。**仅本地保存，已 gitignore，不进入公开仓库。**
- `data.enc` — `data.json` 的 AES-256-GCM 加密产物，**这是公开仓库唯一发布的数据文件**。
- `scripts/encrypt_data.mjs` — 加密脚本：`data.json` → `data.enc`（Node 标准库，无第三方依赖）。
- `scripts/fetch_exchanges.py` — 交易所官方数据抓取脚本（Python 标准库，无第三方依赖）
- `snapshots/raw_YYYYMMDD.json` — 每期原始抓取快照（留档备查，均为公开交易所数据）
- `.encrypt_pass` — 访问密码明文，**仅本地保存，已 gitignore，绝不入库**。

## 访问加密

- 机制：`data.json` 用密码经 PBKDF2-SHA256（200000 次）派生密钥，AES-256-GCM 加密为 `data.enc`。页面打开先显示密码门，输入密码后浏览器用 Web Crypto 本地解密再渲染；密码记在 `sessionStorage`，同一会话内刷新/自动更新无需重输。查看网页源码或直链 `data.enc` 都只能拿到密文。
- 密码：存于本地 `.encrypt_pass`（当前由维护者保管，经微信/飞书私下转发给获准查看者）。**改密码**：编辑 `.encrypt_pass` → 重跑 `node scripts/encrypt_data.mjs` → 提交推送 `data.enc`；旧密码随即失效，需把新密码重新发给查看者。
- 局限（务必知悉）：这是**共享密码**前端加密，谁拿到「链接 + 密码」谁就能看，无法按人授权/撤销，也防不住转发。内容本身全部来自公开披露，此层用于「不被随意搜到/看到」。若需严格按人管控，应改用带成员权限的平台（如 QW Pages 指定成员可见 / 飞书文档权限）。
- 历史明文：公开仓库的 **git 历史仍含早期 `data.json` 明文**（内容均为公开信息）。如需彻底清除，须重写历史或迁移到干净仓库——当前未做。

## 每周更新流程

1. 运行 `python3 scripts/fetch_exchanges.py`（默认抓取近 8 天窗口），得到本期快照与上期差异摘要。
2. 结合差异摘要与公开信息检索，核实本周 IDC REITs 进展（万国、润泽、中金数据、世纪互联、奥飞、中联、江天、有孚、汇信、远景等）。**以发改委、沪深交易所官方披露为准，新闻须交叉核验并标注来源。**
3. 更新本地 `data.json`：
   - `weekly` 数组头部新增本期记录：`{date, period, summary, highlights:[{date, tag, text, url, source}]}`；
   - 更新 `public_reits` / `private_reits` / `watchlist` / `valuation_compare` 中变化字段；
   - 更新 `meta.updated_at` / `meta.data_asof` / `meta.issue`；
   - **同步更新顶部看板字段**：`meta.summary` 为简短字符串（1–2 句总结「最新焦点」，句内区分公募/机构间；不重复市场总量与倍数——那些由 stats/KPI 卡片承载；开头简述前缀为「最新焦点」、只写近期事件；进展列表区标题为「最新进展」，因 REITs 进展非每周都有，旧事件保留在列表不占开头）；`meta.market_summary` 为对象 `{overall, public, private}`（原市场总结原文，渲染为焦点简述下方的「市场总览摘要」小区域，`{valuation}/{ev_ebitda}/{premium}/{per_mw}` 占位符由页面按 charts 自动填数，更新数据时同步维护）、`stats`（KPI 大数字：单数、规模、EV/EBITDA 与募集/估值的中位数及区间、`per_mw` 每 MW 估值中位数及区间）、`charts`（竖柱图数值，均降序排列：`size_public` 公募募集规模、`size_private` 机构间发行规模——两图共用刻度可跨类别比较；`valuation` 公募评估值、`multiples` EV/EBITDA 与溢价、`distribution` 分派率、`per_mw` 每 MW 估值）；`private_reits` 每项含 `valuation` 字段、`private_disclosure_note` 说明机构间披露渠道；
   - 估值倍数只能取自招募书/评估报告原文；推算值必须标注「测算」。EV/EBITDA = 评估值 ÷ 预测年度 EBITDA（招募书现金流测算表）；扩募无 EBITDA 时可用 Cap Rate 倒算 NOI 口径并注明。
   - **每 MW 估值** = 评估值 ÷ 设计 IT 负载（MW）。IT 负载取招募书「机柜总功率 / 机柜电力设计容量」（kW÷1000），非含 PUE 的总用电。`charts.per_mw` 每项含 `{label, sub, value_wan(万元/MW), mw, valuation_yi}`，`valuation_compare` 加 `per_mw` 列，`public_reits.assets` 补机柜数与 MW。注意包电（润泽）vs 不包电（万国）口径差异，须在图注/总结标明。
   - **机构间 REITs（持有型不动产 ABS）估值与倍数**：资产估值在《计划说明书》/《招募说明书》披露（如世纪乌兰扩募估值 23.41 亿、首发拟发 27.18 亿）；NOI/EBITDA、可供分配现金流、分派率在《评级报告》《现金流测算报告》披露，可据此推算 EV/EBITDA。**不可断言「未公开披露」**。注意：上交所债券平台可查询公告接口 `BS_ZQ_GGLL` 不索引 ABS 披露文件（只收录国债/公司债等），ABS 计划说明书/评级报告需直接查 PDF 原文；访问受限时具体倍数标「待提取」，不得编造。`private_reits.valuation` 填已核实估值，其余标「见计划说明书」。
   - **页面版本号**：`index.html` 的 `PAGE_BUILD` 与 `data.json` 的 `meta.page_build` 必须同步（当前 `"6"`）。凡改动页面结构/总结模板，两处同时递增；页面检测到不一致会自动带 `?v=` 刷新，防止微信/浏览器旧缓存 HTML 配新数据时显示 `{premium}` 等模板占位符。仅更新数据不改页面结构时无需动版本号。
4. **重新加密**：`node scripts/encrypt_data.mjs`（读本地 `.encrypt_pass`，把 `data.json` 加密为 `data.enc`）。**每次改完数据都必须重跑，否则线上仍是旧数据。**
5. `git add -A && git commit && git push`，GitHub Pages 自动发布（约 1 分钟生效）。`data.json` 与 `.encrypt_pass` 已 gitignore，`git add -A` 不会把它们入库；提交前 `git status` 确认只有 `data.enc`（及页面/脚本/README）变更，**绝不能把明文数据或密码推上去**。
6. 将本期摘要（3–5 条要点 + 看板链接）发送到飞书「用户 45ce」会话。

## 官方数据接口（2026-12-24 实测可用）

所有接口需带 `Referer` 与浏览器 `User-Agent`。

| 用途 | 接口 |
|---|---|
| 上交所项目审核状态 | `https://query.sse.com.cn/commonSoaQuery.do?isPagination=true&bond_type=4&sqlId=ZQ_XMLB&pageHelp.pageSize=50&pageHelp.pageNo=1&pageHelp.beginPage=1`（Referer: `https://www.sse.com.cn/reits/home/`；状态码映射见脚本 `SSE_STATUS`） |
| 上交所 REITs 公告 | 同上 host，`sqlId=REITS_BULLETIN&fundCode=&startDate=YYYY-MM-DD&endDate=YYYY-MM-DD`（可按 `fundCode` 过滤，如 508060） |
| 深交所项目动态 | `https://reits.szse.cn/api/reits/projectrends/query?pageIndex=0&pageSize=100&keywords=&biztypsb=21&bizType=2`（21=首发，23=扩募；Referer: `https://reits.szse.cn/projectdynamic/index.html`） |
| 深交所信息披露 | `https://reits.szse.cn/api/reits/infodisc/query?pageIndex=0&pageSize=50&keywords=数据中心&bizType=2`（Referer: `https://reits.szse.cn/disclosure/index.html`；PDF 原文 = `https://reportdocs.static.szse.cn` + `dfpth`） |
| 上交所 ABS 发行/上市 | `https://query.sse.com.cn/commonQuery.do?isPagination=true&pageHelp.pageSize=100&sqlId=COMMON_SSEBOND_SY_YWTS_GD_CX_L_NEW&bulletinType=证券公司资产支持证券&actionType=债券上市&STARTDATE=YYYY-MM-DD&ENDDATE=YYYY-MM-DD`（Referer: `https://bond.sse.com.cn/disclosure/more/index.shtml`） |
| 发改委通知列表 | `https://www.ndrc.gov.cn/xxgk/zcfb/tz/`（静态 HTML，正则提取标题/链接；站内搜索接口受限） |

## 已知限制

- 深交所 `infodisc` 仅覆盖审核阶段披露（bizType=2）；上市后的基金公告在深交所主站基金公告频道，脚本未覆盖，需网页检索补充。
- 机构间 REITs 的审核状态（受理/反馈）不在公募 REITs 平台，ABS 简称无法直接区分底层资产，脚本输出为「候选」，需人工确认。
- 机构间 REITs 估值/EBITDA **有公开披露**（计划说明书/评级报告/现金流测算），但债券平台 `BS_ZQ_GGLL` 公告接口不索引 ABS 文件，微信/搜索引擎常有访问墙，原文 PDF 提取受限；未提取到具体值时标「待提取」，不可写成「未披露」。
- 润泽 REIT 基金代码未从官方接口直接核验，页面链接至深交所基金列表页。
- 发改委推荐函以官网列表页为准；新闻转引的推荐信息须待官网核实。

## 数据口径

- 估值：评估报告收益法结果，注明评估基准日。
- Cap Rate = 预测年度运营净收益 / 资产评估价值（招募书口径）。
- 分派率：注明年化区间与计算口径（评估净值 / 实际募集）。
- 「测算」= 按公开数据推算，非官方披露。
