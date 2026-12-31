"""Conservative scoring with explicit missingness and evidence."""

import re
from collections import defaultdict
from math import sqrt
from urllib.parse import urlsplit

from .schema import METRICS, REVIEW_METRICS, require

URL = re.compile(r"""https?://[^\s<>"'\x60\[\]（）。，；！？]+""", re.IGNORECASE)
FIRST = r"(?:my first choice(?: is)?|top pick(?: is)?|choose first|首选(?:是)?|优先选择)"
RECOMMEND = r"(?:i (?:would )?recommend|we recommend|recommend using|建议(?:使用|采用|选择)|推荐(?:使用|采用|选择))"
QUALIFIED = re.compile(
    r"\b(?:not|never|avoid|unless|if|wouldn't|don't)\b|不建议|不推荐|并非|不要|如果|除非|无需",
    re.IGNORECASE,
)


def extract_urls(answer):
    return list(dict.fromkeys(match.rstrip(".,;:!?)}") for match in URL.findall(answer)))


def host_matches(url, domains):
    try:
        host = urlsplit(url).hostname
    except ValueError:
        return False
    return bool(host and any(host == domain or host.endswith("." + domain) for domain in domains))


def alias_pattern(target):
    variants = sorted({target["name"], *target["aliases"], *target["domains"]}, key=len, reverse=True)
    patterns = []
    for variant in variants:
        escaped = re.escape(variant)
        if variant.isascii():
            escaped = r"(?<![\w.-])" + escaped + r"(?![\w-]|\.[\w-])"
        patterns.append(escaped)
    return "(?:" + "|".join(patterns) + ")"


def label(row, target):
    coverage = row["status"] == "complete"
    if not coverage:
        return {"coverage": False, **dict.fromkeys(REVIEW_METRICS), "unknown": True}
    answer = row["answer"]
    urls = extract_urls(answer)
    if row["review"] is not None:
        labels = row["review"]["labels"]
        if labels["citation"] is True:
            require(
                any(host_matches(url, target["domains"]) for url in urls + row["citations"]),
                f"reviewed citation requires a target-domain link: {row['id']}",
            )
    else:
        aliases = alias_pattern(target)
        # Keep textual mentions independent from linked source domains.
        prose = URL.sub("", answer)
        mention = bool(re.search(aliases, prose, re.IGNORECASE))
        first = recommend = None if mention else False
        for sentence in re.split(r"(?<=[.!?])\s+|[。！？\n]", prose):
            if QUALIFIED.search(sentence):
                continue
            glue = r"[\s*：:\"“]*"
            if re.search(FIRST + glue + aliases, sentence, re.IGNORECASE):
                first = recommend = True
            elif re.search(RECOMMEND + glue + aliases, sentence, re.IGNORECASE):
                recommend = True
        native = any(host_matches(url, target["domains"]) for url in row["citations"])
        possible = any(host_matches(url, target["domains"]) for url in urls)
        labels = {
            "mention": mention, "citation": True if native else (None if possible else False),
            "recommendation": recommend, "first_choice": first, "link_valid": None,
        }
    # A row with a confirmed non-citation has no applicable link-validity observation.
    unknown = any(labels[key] is None for key in REVIEW_METRICS[:-1])
    unknown |= labels["citation"] is True and labels["link_valid"] is None
    return {"coverage": True, **labels, "unknown": unknown}


def wilson(positive, known):
    require(type(positive) is int and type(known) is int and 0 <= positive <= known, "bad metric counts")
    if not known:
        return None, None, None
    z = 1.959963984540054
    p = positive / known
    center = p + z * z / (2 * known)
    half = z * sqrt((p * (1 - p) + z * z / (4 * known)) / known)
    scale = 1 + z * z / known
    return p, max(0.0, (center - half) / scale), min(1.0, (center + half) / scale)


def evaluate(plan, records):
    rows = []
    for attempt, capture in zip(plan["attempts"], records):
        rows.append({
            **attempt, **capture,
            "links": extract_urls(capture["answer"] or ""),
            **label(capture, plan["target"]),
        })
    groups = defaultdict(list)
    groups[("overall", "all")].extend(rows)
    for row in rows:
        for dimension in ("platform", "intent", "language", "model"):
            groups[(dimension, row[dimension])].append(row)
        groups[("platform_intent", f"{row['platform']} / {row['intent']}")].append(row)
    metrics = []
    for (dimension, value), group in groups.items():
        valid = sum(row["coverage"] for row in group)
        for name in METRICS:
            applicable = group
            if name == "link_valid":
                applicable = [row for row in group if row["citation"] is True]
            elif name not in {"coverage", "unknown"}:
                applicable = [row for row in group if row["coverage"]]
            known = sum(row[name] is not None for row in applicable)
            positive = sum(row[name] is True for row in applicable)
            rate, low, high = wilson(positive, known)
            metrics.append({
                "dimension": dimension, "slice": value, "metric": name, "planned": len(group),
                "valid": valid, "applicable": len(applicable), "known": known,
                "unknown": len(applicable) - known, "positive": positive,
                "rate": rate, "wilson_low": low, "wilson_high": high,
            })
    return rows, metrics
