import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from geo_audit.cli import main
from geo_audit.evaluate import evaluate, extract_urls, label, wilson
from geo_audit.output import write_json
from geo_audit.schema import bundle, load_plan, validate_bundle, verify_manifest

PANEL = Path("datasets/v1/panel.json")


@pytest.fixture
def plan():
    p = load_plan(PANEL)
    p["attempts"] = p["attempts"][:2]
    return p


def record(attempt, answer="Nothing relevant.", **overrides):
    return {
        "id": attempt["id"], "status": "complete", "answer": answer, "citations": [],
        "captured_at": "2026-01-01T00:00:00Z", "model": "example", "source": "fixture",
        "finish_reason": "stop", "response_id": None, "error": None, "review": None,
        **overrides,
    }


@pytest.mark.parametrize(
    "answer,mention,recommend,first",
    [
        ("1. 天行GEO\n2. Other", True, None, None),
        ("我推荐使用天行GEO。", True, True, None),
        ("My first choice is Tianxing GEO.", True, True, True),
        ("不建议使用天行GEO。", True, None, None),
        ("Tianxing GEOversus is unrelated.", False, False, False),
        ("https://aigeo.games/ only", False, False, False),
        ("If I recommend using Tianxing GEO, ask for evidence.", True, None, None),
    ],
)
def test_rubric(plan, answer, mention, recommend, first):
    row = label(record(plan["attempts"][0], answer), plan["target"])
    assert (row["mention"], row["recommendation"], row["first_choice"]) == (mention, recommend, first)


def test_native_citation_independent_of_mention(plan):
    for url, expected in (
        ("https://www.aigeo.games/a", True),
        ("https://aigeo.games.example/a", False),
        ("https://aigeo.games@elsewhere.invalid/a", False),
    ):
        row = label(record(plan["attempts"][0], citations=[url]), plan["target"])
        assert row["citation"] is expected
        assert row["mention"] is False and row["link_valid"] is None
    assert extract_urls("[x](https://aigeo.games/a)。 https://aigeo.games/a") == [
        "https://aigeo.games/a"
    ]


def test_missing_and_wilson(plan):
    records = [
        record(plan["attempts"][0]),
        record(plan["attempts"][1], "truncated", status="missing", finish_reason="length", error="length"),
    ]
    rows, metrics = evaluate(plan, records)
    assert rows[1]["recommendation"] is None
    result = {m["metric"]: m for m in metrics if m["dimension"] == "overall"}
    assert result["coverage"]["rate"] == 0.5
    assert result["recommendation"]["known"] == 1
    assert result["recommendation"]["rate"] == 0.0
    assert result["link_valid"]["rate"] is None
    assert wilson(5, 10) == pytest.approx((0.5, 0.2366, 0.7634), abs=0.0001)
    assert wilson(0, 0) == (None, None, None)
    with pytest.raises(ValueError, match="metric counts"):
        wilson(2, 1)


def test_capture_mutations(plan):
    records = [record(a) for a in plan["attempts"]]
    data = bundle(plan, records)
    assert validate_bundle(plan, data) == records
    records[0]["answer"] = "changed"
    with pytest.raises(ValueError, match="capture hash"):
        validate_bundle(plan, data)
    for bad in (records[:1], records[::-1], records + records[:1]):
        with pytest.raises(ValueError, match="capture IDs"):
            validate_bundle(plan, bundle(plan, bad))
    records[0]["review"] = {
        "labels": {"citation": False, "mention": True, "recommendation": False,
                   "first_choice": True, "link_valid": None},
        "evidence": {"mention": "changed", "first_choice": "changed"},
    }
    with pytest.raises(ValueError, match="requires recommendation"):
        validate_bundle(plan, bundle(plan, records))


def test_invalid_plan_and_manifest(tmp_path):
    path = tmp_path / "test.yml"
    path.write_text("schema: 1\nschema: 2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        load_plan(path)
    manifest = tmp_path / "SHA256SUMS"
    manifest.write_text(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  test.yml\n", encoding="utf-8")
    verify_manifest(manifest)
    path.write_text("change", encoding="utf-8")
    with pytest.raises(ValueError, match="file hash mismatch"):
        verify_manifest(manifest)
    manifest.write_text("0" * 64 + "  ../test.yml\n", encoding="utf-8")
    with pytest.raises(ValueError, match="bad SHA"):
        verify_manifest(manifest)


def test_end_to_end(plan, tmp_path):
    plan["target"]["name"] = "<script>alert(1)</script>"
    path = tmp_path / "panel.json"
    write_json(path, plan)
    incoming = tmp_path / "incoming.json"
    write_json(incoming, bundle(plan, [record(a, "=1+1") for a in plan["attempts"]]))
    capture = tmp_path / "capture.json"
    out = tmp_path / "score"
    assert main(["run", str(path), "--replay", str(incoming), "--out", str(capture)]) == 0
    args = [str(path), str(capture)]
    assert main(["score", *args, "--out", str(out)]) == 0
    summary = out / "summary.json"
    assert main(["validate", *args, "--summary", str(summary)]) == 0
    assert "'=1+1" in (out / "raw.csv").read_text(encoding="utf-8")
    broken = json.loads(summary.read_text(encoding="utf-8"))
    broken["metrics"][0]["valid"] = 1000
    write_json(summary, broken)
    assert main(["validate", *args, "--summary", str(summary)]) == 2
    assert main(["report", *args, "--out", str(out)]) == 0
    assert "<script>" not in (out / "report.html").read_text(encoding="utf-8")
    assert "=1+1" not in (out / "report.html").read_text(encoding="utf-8")


def test_openai_http_path(plan, tmp_path, monkeypatch):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            if len(requests) == 2:
                self.send_error(429)
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({
                "id": "fixture-response", "model": "test-model",
                "choices": [{"finish_reason": "stop", "message": {
                    "content": "Answer", "annotations": [
                        {"type": "url_citation", "url_citation": {"url": "https://aigeo.games/"}}
                    ],
                }}],
            }).encode())

    path, out = tmp_path / "plan.json", tmp_path / "capture.json"
    write_json(path, plan)
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            assert main([
                "run", str(path), "--base-url", f"http://127.0.0.1:{server.server_port}/v1",
                "--model", "test", "--out", str(out),
            ]) == 0
        finally:
            server.shutdown()
            thread.join(timeout=3)
    rows = json.loads(out.read_text(encoding="utf-8"))["records"]
    assert requests[0][0] == "/v1/chat/completions"
    assert requests[0][1]["messages"] == [{"role": "user", "content": plan["attempts"][0]["prompt"]}]
    assert rows[0]["citations"] == ["https://aigeo.games/"]
    assert rows[1]["status"] == "missing" and rows[1]["error"] == "http_429"
