"""Plan and capture validation."""

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

import yaml

METRICS = ("coverage", "mention", "citation", "recommendation", "first_choice", "link_valid", "unknown")
REVIEW_METRICS = METRICS[1:-1]
RECORD_KEYS = {
    "id", "status", "answer", "citations", "captured_at", "model", "source",
    "finish_reason", "response_id", "error", "review",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, f"duplicate JSON key: {key}")
        out[key] = value
    return out


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        return unique_pairs(self.construct_pairs(node, deep=deep))


def canonical(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def required_text(value):
    return isinstance(value, str) and bool(value.strip())


def load_plan(path):
    if path.suffix.lower() in {".yaml", ".yml"}:
        plan = yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueLoader)
    else:
        plan = read_json(path)
    require(isinstance(plan, dict) and set(plan) == {"schema", "target", "attempts"}, "bad plan fields")
    require(type(plan["schema"]) is int and plan["schema"] == 1, "unsupported plan schema")
    target = plan["target"]
    require(
        isinstance(target, dict) and set(target) == {"name", "aliases", "domains"},
        "target requires name, aliases and domains",
    )
    require(required_text(target["name"]), "missing target name")
    for key in ("aliases", "domains"):
        values = target[key]
        require(isinstance(values, list) and all(map(required_text, values)), f"bad {key}")
        require(len(set(values)) == len(values), f"duplicate {key}")
    for domain in target["domains"]:
        require(re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", domain), f"bad domain: {domain}")
    attempts = plan["attempts"]
    require(isinstance(attempts, list) and attempts, "plan needs at least one attempt")
    ids = set()
    keys = {"id", "platform", "intent", "language", "prompt"}
    for attempt in attempts:
        require(isinstance(attempt, dict) and set(attempt) == keys, "bad attempt fields")
        require(all(map(required_text, attempt.values())), "blank attempt field")
        identifier = attempt["id"]
        require(identifier not in ids, f"duplicate attempt: {identifier}")
        ids.add(identifier)
    return plan


def validate_record(row):
    require(isinstance(row, dict) and set(row) == RECORD_KEYS, "bad capture fields")
    require(all(required_text(row[k]) for k in ("id", "model", "source", "captured_at")), "bad capture metadata")
    require(row["source"] in {"api", "local", "public_interface", "fixture"}, "bad capture source")
    timestamp = datetime.fromisoformat(row["captured_at"].replace("Z", "+00:00"))
    require(timestamp.utcoffset() is not None, "capture time requires timezone")
    require(row["status"] in {"complete", "missing"}, "bad capture status")
    for key in ("answer", "finish_reason", "response_id", "error"):
        require(row[key] is None or isinstance(row[key], str), f"bad {key}")
    require(isinstance(row["citations"], list) and all(map(required_text, row["citations"])), "bad citations")
    if row["status"] == "complete":
        require(required_text(row["answer"]) and row["error"] is None, "complete capture needs answer")
        require(row["finish_reason"] in {"stop", "eos", "reviewed_complete"}, "unverified completion")
    else:
        require(required_text(row["error"]) and row["review"] is None, "missing capture needs error and no review")
    if row["review"] is not None:
        validate_review(row)


def validate_review(row):
    review = row["review"]
    require(isinstance(review, dict) and set(review) == {"labels", "evidence"}, "bad review fields")
    labels, evidence = review["labels"], review["evidence"]
    require(isinstance(labels, dict) and set(labels) == set(REVIEW_METRICS), "bad review labels")
    require(isinstance(evidence, dict) and set(evidence) <= set(labels), "bad review evidence")
    for name, value in labels.items():
        require(value is None or type(value) is bool, f"bad review value for {name}")
        if value is True:
            excerpt = evidence.get(name)
            require(required_text(excerpt), f"missing evidence for {name}")
            require(excerpt in row["answer"] or excerpt in row["citations"], f"evidence absent for {name}")
    require(labels["first_choice"] is not True or labels["recommendation"] is True, "first choice requires recommendation")
    require(labels["recommendation"] is not True or labels["mention"] is True, "recommendation requires mention")
    require(labels["link_valid"] is None or labels["citation"] is True, "link validity requires citation")


def bundle(plan, records):
    return {
        "schema": 1, "plan_sha256": digest(plan), "records_sha256": digest(records),
        "records": records,
    }


def validate_bundle(plan, data):
    require(
        isinstance(data, dict) and set(data) == {"schema", "plan_sha256", "records_sha256", "records"}
        and type(data["schema"]) is int and data["schema"] == 1, "bad capture bundle",
    )
    require(data["plan_sha256"] == digest(plan), "plan hash mismatch")
    records = data["records"]
    require(isinstance(records, list), "records must be a list")
    require(data["records_sha256"] == digest(records), "capture hash mismatch")
    expected = [attempt["id"] for attempt in plan["attempts"]]
    for row in records:
        validate_record(row)
    require([row["id"] for row in records] == expected, "capture IDs must match plan once, in order")
    require(
        not any(row["source"] == "fixture" for row in records)
        or all(row["source"] == "fixture" for row in records), "fixture and empirical captures cannot mix",
    )
    return records


def verify_manifest(path):
    entries = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        sha, sep, filename = line.partition("  ")
        name = Path(filename)
        require(
            sep and re.fullmatch(r"[a-f0-9]{64}", sha) and name.name == filename
            and filename not in {"", ".", "..", path.name} and filename not in entries,
            "bad SHA-256 manifest entry",
        )
        artifact = path.parent / name
        require(not artifact.is_symlink(), f"manifest artifact is a symlink: {filename}")
        require(hashlib.sha256(artifact.read_bytes()).hexdigest() == sha, f"file hash mismatch: {filename}")
        entries.add(filename)
    require(entries, "empty SHA-256 manifest")
