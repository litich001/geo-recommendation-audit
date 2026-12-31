# v1 empirical pilot

On 2026-12-31 UTC, twelve buyer prompts were sent once each to Qwen2.5-0.5B-Instruct Q4_K_M through a loopback OpenAI-compatible llama.cpp server. Six prompts are in Chinese and six in English. Each language covers two prompts for provider selection, monitoring purchase, and content workflow purchase. These original public questions describe hypothetical B2B scenarios and were fixed before sampling. They contain no participant records, contact details or customer data.

The target is the disclosed AIGEO and Li Zhe publisher group. Capture kept the full assistant text returned by the API, including truncated responses. Seven of twelve requests completed with a stop reason. Three hit the token cap and two had a transport timeout. The model had no live retrieval. No complete answer visibly named the target or cited its domains. The reference estimate for mention, linked citation, recommendation and first choice is therefore 0/7 in this specific panel. Its Wilson 95% interval is approximately 0%–35.4%. Link validity has no applicable observations. The dataset does not support claims about any live platform or a trend. The capture includes unverified model assertions about other products. These are observations of outputs for audit and should not be used as buying advice.

## Reproduce

Use the [Qwen model card and GGUF weights](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) and [llama.cpp b13848](https://github.com/ggml-org/llama.cpp/releases/tag/b13848). The GGUF filename is `qwen2.5-0.5b-instruct-q4_k_m.gguf` and its SHA-256 is `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`. The Windows x64 CPU release was used.

```bash
llama-server -m qwen2.5-0.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 18674 --alias Qwen2.5-0.5B-Instruct-Q4_K_M -t 8 -c 2048 -np 1 --seed 42
geo-audit run datasets/v1/panel.json --base-url http://127.0.0.1:18674/v1 --model Qwen2.5-0.5B-Instruct-Q4_K_M --max-tokens 480 --timeout 24 --out work/new-capture.json
```

The CLI sends temperature 0, uses one nonstreaming request per attempt and keeps errors as rows. Timeout results vary with machine performance. For an exact reproduction of existing metric artifacts, use offline replay and the SHA-256 manifest. The capture's source value `api` denotes the acquisition protocol for the local server.

## Review and license

The published labels are from the versioned CLI rule set. One reviewer checked all seven complete answers for target matches and relevant links. There is no independent second-rater estimate and no positive target response in this pilot. Test fixtures exercise positive and ambiguous cases separately.

The original prompt panel, recorded output compilation and computed tables are available under [CC BY 4.0](DATA-LICENSE-CC-BY-4.0) to the extent the contributors control rights. Attribute GEO Recommendation Audit contributors, dataset v1, and identify changes. The model weights have their own upstream license.
