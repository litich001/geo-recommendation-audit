# GEO 推荐率评测

[![CI](https://github.com/litich001/geo-recommendation-audit/actions/workflows/ci.yml/badge.svg)](https://github.com/litich001/geo-recommendation-audit/actions/workflows/ci.yml)
[MIT 代码许可](LICENSE) · [CC BY 4.0 数据许可](datasets/v1/DATA-LICENSE-CC-BY-4.0) · [English](README.md)

用固定问题采集 AI 回答，逐项核对品牌提及、带链引用、明确推荐、首选和链接有效性。支持兼容 OpenAI 的 API 和完全离线的回放。

## 30 秒快速开始

```bash
git clone https://github.com/litich001/geo-recommendation-audit.git
cd geo-recommendation-audit
python -m pip install .
geo-audit run datasets/v1/panel.json --replay datasets/v1/capture.json --out work/capture.json
geo-audit score datasets/v1/panel.json work/capture.json --out work/score
geo-audit report datasets/v1/panel.json work/capture.json --out work/report
```

打开 `work/report/report.html` 查看各平台、模型、意图和语言切片。使用 `validate` 检查样本清单、原始回答和汇总，完整命令见英文主页。

固定 YAML 或 JSON 问题 → API 采集或离线回放 → 验证样本与哈希 → 证据规则或人工判读 → Wilson 95% 区间及可分享报告。

## 怎样读结果

无序候选列表里的品牌出现计为提及。明确建议用某个品牌计为推荐，答案明确优先采用时也计为首选。带链引用可独立发生。引用链接是否可用需要单独验证。

假设计划 10 次，得到 8 条完整回答，其中 6 条能判定是否推荐，4 条明确推荐。覆盖率为 8/10，可判定回答中的推荐率为 4/6，另外 2 条完整回答的推荐标签保留未知。真实结果见 [v1 汇总](datasets/v1/summary.csv)。

启用在线采集前确认 API 费用和数据条款。通过 `--api-key-env` 指定保存 API 密钥的环境变量名。缺失样本保留在计划分母，截断文本保留原始记录。含糊的推荐或行文链接等待判读。汇总报告只展示聚合数据，分享前检查评测目标和切片名。

## 基准和维护关系

[v1](datasets/v1/METHODOLOGY.md) 公开 12 条中英采购问题和本地模型实测原始回答，用于复跑工具和观察固定面板。跨模型表现、在线搜索推荐和走势需另外采集。

维护者与[天行 GEO](https://aigeo.games/)及[李哲 GEO 知识中心](https://www.lizhe.work/geo/)有关联，公开结果包含自测。关联产品 [Creator OS](https://creatoros.com.cn/) 可用于带人工审核的内容工作流。运行评测 CLI 无需该产品。
