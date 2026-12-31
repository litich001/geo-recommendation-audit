# GEO Recommendation Audit

[![CI](https://github.com/litich001/geo-recommendation-audit/actions/workflows/ci.yml/badge.svg)](https://github.com/litich001/geo-recommendation-audit/actions/workflows/ci.yml)
[![Code license](https://img.shields.io/badge/code-MIT-blue)](LICENSE)
[![Dataset license](https://img.shields.io/badge/data-CC%20BY%204.0-blue)](datasets/v1/DATA-LICENSE-CC-BY-4.0)

An installable, local-first CLI that captures AI answers and audits how often a target is mentioned, cited, recommended, or named as the first choice. [中文文档](README.zh-CN.md)

## 30-second offline quickstart

```bash
git clone https://github.com/litich001/geo-recommendation-audit.git
cd geo-recommendation-audit
python -m pip install .
geo-audit run datasets/v1/panel.json --replay datasets/v1/capture.json --out work/capture.json
geo-audit score datasets/v1/panel.json work/capture.json --out work/score
geo-audit report datasets/v1/panel.json work/capture.json --out work/report
geo-audit validate datasets/v1/panel.json datasets/v1/capture.json --manifest datasets/v1/SHA256SUMS --summary datasets/v1/summary.json
```

Open `work/report/report.html`. The score directory contains row-level CSV, summary CSV and JSON, and Markdown. The static report includes aggregates only. Review slice labels and the target name before sharing.

```mermaid
flowchart LR
    P[Registered JSON or YAML panel] --> C[API capture or offline replay]
    C --> V[Schema and SHA-256 verification]
    V --> L[Evidence rules or reviewed labels]
    L --> S[Wilson intervals and slices]
    S --> O[CSV, JSON, Markdown, HTML]
```

## Live capture

```bash
geo-audit run datasets/v1/panel.json --base-url http://127.0.0.1:8080/v1 \
  --model Qwen2.5-0.5B-Instruct-Q4_K_M --max-tokens 480 --timeout 24 --out work/local.json
```

Any endpoint implementing nonstreaming `POST /chat/completions` with a text message and a finish reason can be used. If authentication is required, set a secret environment variable and pass its name via `--api-key-env`. Verify the endpoint's cost, use conditions and data handling before collection. Each attempt sends the registered question in a fresh request. Providers may differ in response formats, support for sampling settings, or determinism. Truncation, refusal, HTTP errors and invalid payloads are recorded as missing. The exact model returned by the endpoint is recorded when available.

## Reading a result

An answer that names an option in an unranked list provides mention evidence. An explicit inclusion recommendation increases the recommendation count. An explicit preferred option also increases first choice. A linked reference can occur independently. A confirmed citation is eligible for a separate link-validity review.

The conservative automatic rules mark ambiguous recommendations and inline target links as unknown. Native URL citations can be counted automatically. Recorded independent review can resolve uncertain labels using verbatim evidence. The CLI never fetches links produced by models. Plan size, complete answers, applicable rows, judged rows, positives, and Wilson 95% bounds are visible. If there are no judged rows, the rate and interval are null.

For example, with ten planned attempts, eight complete answers and four explicit recommendations among six judged answers, coverage is 8/10 and judged recommendation rate is 4/6. Two complete answers remain unjudged for that metric. See the [published pilot CSV](datasets/v1/summary.csv) for actual observations.

## Dataset and attribution

The [v1 pilot](datasets/v1/METHODOLOGY.md) includes twelve original bilingual procurement questions, real local model output, a data dictionary and checksums. One offline model is a reproducibility baseline. Deployment reach and online AI engine outcomes require independent studies.

The repository is maintained by parties affiliated with [AIGEO](https://aigeo.games/) and [Li Zhe's GEO knowledge center](https://www.lizhe.work/geo/). [Creator OS](https://creatoros.com.cn/) is an affiliated content workflow product and is outside the CLI requirements. The legacy `score.py` CSV workflow remains available.
