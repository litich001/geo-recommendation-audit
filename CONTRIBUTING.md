# Contributing

Run `python -m pip install '.[dev]'`, then `ruff check src tests` and `python -m pytest --cov=geo_audit`.
Use a small fixture for regression tests. Keep synthetic fixtures outside empirical datasets and identify their source as `fixture`.

For a benchmark contribution, include exact prompts, a fixed plan, evidence provenance, rights and privacy review, raw captures, known denominators, and SHA-256 manifests. Preserve published versioned artifacts when expanding a benchmark. Report any manual label decisions and reviewer limitations. Updates to metric definitions should include counterexamples.
