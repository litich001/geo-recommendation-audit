# Dataset v1 data dictionary

| Artifact | Key fields |
|---|---|
| `panel.json` | `schema` is 1. `target` has name, aliases and bare domains. Each ordered attempt has a unique ID, platform, intent, language and exact prompt. |
| `capture.json` | Schema, canonical plan SHA-256, canonical capture SHA-256, and ordered records matching the planned attempt IDs. |
| `raw.csv` | Plan fields, capture fields, extracted HTTP(S) links, and all seven computed indicators. Empty nullable cells mean unknown or inapplicable. Formula-like CSV cells are prefixed with an apostrophe for spreadsheet safety. JSON preserves exact strings. |
| `summary.csv/json` | Slice dimension and value, metric, planned, valid, applicable, known, unknown, positive, rate and Wilson bounds. Rates are fractions 0–1. |
| `SHA256SUMS` | SHA-256 of exact artifact bytes using the conventional hex, two spaces and basename format. |

A capture record has `id`, `status` (`complete` or `missing`), `answer` (raw assistant text), `citations` (native URLs), `captured_at` (UTC offset required), `model`, `source`, `finish_reason`, `response_id`, `error` and `review`. A review has `labels` and an `evidence` map of excerpts copied exactly from the answer or native citations. Link validity should be based on a separately preserved URL check. Original response IDs and complete raw texts can be sensitive when benchmarking proprietary inputs.

| Indicator | Applicable denominator | Positive evidence |
|---|---|---|
| Coverage | All attempts | Complete answer with a valid finish signal |
| Mention | Complete answers | Visible entity name, alias or textual domain |
| Citation | Complete answers | Linked source on a target domain, native or reviewed |
| Recommendation | Complete answers | Explicit suggestion to adopt or use the target for the question |
| First choice | Complete answers | Explicitly ranks the target ahead of alternatives |
| Link validity | Confirmed citations | Reviewed evidence that at least one target cited link resolves and supports the source claim |
| Unknown | All attempts | Missing answer or unresolved applicable classification |

Only judged applicable values contribute to the metric rate. A zero positive count with some judged responses yields 0%; no judged responses gives null. A first choice requires recommendation and visible mention, even when a linked citation is absent. A zero link-valid denominator is normal when no citations exist.

Canonical object hashes use sorted keys, compact separators, UTF-8 and literal Unicode. They detect mismatches and edits relative to the published artifacts. Authenticity requires a trusted upstream commit or independently retained reference hash.
