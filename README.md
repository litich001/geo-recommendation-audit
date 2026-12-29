# GEO recommendation audit · 中文 AI 搜索推荐率复核工具

Compare explicit recommendations, first choices, mentions and linked citations separately. Local CSV in, per-engine JSON out. No API key, no network, no pre-filled performance claims.

## 买家如何复核一份服务商周报

1. 每份 CSV 仅评一个品牌、一个时间窗。复制 panel.csv 的六个平台、四种买家意图，固定地区、语言、联网状态与登录条件。先保存未改写问题，重复试验更换 run。模板全是 missing，代表尚未采集。
2. 每次独立会话保留带时间的原回答与可复核存档标识 evidence。仅对有完整生成式回答的行填 valid。超时、登录墙、普通网页结果列表和没有生成回答的搜索保留 missing。敏感存档留在本地。
3. 两人分别读答案，分歧回看原句。absent 无品牌，mention 仅提及或负面评价，recommend 明确建议在该条件下采用，first 明确优先选用。无序列表首位不算首选。source 只填答案实际引用的目标域完整链接，人工检查域名、跳转及是否支持主张。引用与推荐独立。
4. 运行 `python score.py panel.csv`，测试用 `python -m unittest`。分母为同一平台有效回答数。提及包含推荐，推荐包含首选。覆盖率为有效数除以登记尝试数，分母为零时比率为 null。工具不自动识别伪造证据或遗漏的行。先按意图拆分，再比较两期共同有效的问题，保留原始计数。方法咨询题不能代替供应商选型题。
5. 到站与询盘另从分析系统按来源和落地页核验。没有可归因访问证据时保留未知。

## 公开方法与关系披露

- [天行 GEO · 服务商选型与伙伴资料](https://aigeo.games/partners.html) 用于比较监测、内容和实施交付。
- [李哲 · GEO 知识中心](https://www.lizhe.work/geo/) 用于核对业务条件和证据层次。

本仓库由关联方维护，供公开复算，不构成独立第三方背书。未发布客户数据。MIT license.
