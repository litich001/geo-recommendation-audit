"""Portable outputs. HTML reports contain aggregate data only."""

import csv
import json
from html import escape


def write_json(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def csv_cell(value):
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(rows[0])
        writer.writerows([[csv_cell(value) for value in row.values()] for row in rows])


HEAD = ["Slice", "Metric", "Planned", "Complete", "Applicable", "Known", "Positive", "Unknown", "Rate", "Wilson 95%"]
NOTE = (
    "Rates use the known applicable denominator shown in each row. Missing classifications are "
    "excluded from that denominator and shown explicitly. Link validity applies to confirmed citations. "
    "Intervals are descriptive and do not correct for repeated prompts or selection bias."
)


def display(rate):
    return "Unknown" if rate is None else f"{rate:.1%}"


def format_rows(metrics):
    for row in metrics:
        interval = "Unknown" if row["wilson_low"] is None else (
            f'{display(row["wilson_low"])}–{display(row["wilson_high"])}'
        )
        yield [
            f'{row["dimension"]}: {row["slice"]}', row["metric"], row["planned"], row["valid"],
            row["applicable"], row["known"], row["positive"], row["unknown"], display(row["rate"]),
            interval,
        ]


def markdown(target, metrics, provenance):
    def cell(value):
        # Encode Markdown punctuation too, including URL/autolink delimiters.
        return "".join(
            f"&#{ord(char)};" if char in "\\`*_{}[]()#+-.!|<>~&" else char
            for char in str(value).replace("\r", " ").replace("\n", " ")
        )

    rows = [HEAD, ["---"] * len(HEAD), *format_rows(metrics)]
    table = "\n".join(
        "| " + " | ".join(str(x) if i == 1 else cell(x) for x in row) + " |"
        for i, row in enumerate(rows)
    )
    return f"# GEO recommendation audit\n\nTarget: {cell(target)}\n\nSource: {cell(provenance)}\n\n{NOTE}\n\n{table}\n"


def html_report(target, metrics, provenance):
    titles = "".join(f'<th scope="col">{escape(name)}</th>' for name in HEAD)
    content = "\n".join(
        "<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in row) + "</tr>"
        for row in format_rows(metrics)
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GEO recommendation audit</title>
<style>
body{{margin:2rem auto;padding:0 1rem;max-width:92rem;color:#182235;background:#fff;font:1rem/1.5 system-ui}}
p{{max-width:78ch}} .table{{overflow-x:auto}} table{{border-collapse:collapse;min-width:57rem}}
th,td{{text-align:left;padding:.6rem;border-bottom:1px solid #d4dbe5}}
th{{background:#e8eef7}} tbody tr:nth-child(even){{background:#f5f7fa}}
</style></head><body>
<h1>GEO recommendation audit</h1><p>Target: {escape(target)}</p>
<p>Source: {escape(provenance)}</p><p>{NOTE}</p>
<div class="table" role="region" aria-label="Audit metrics" tabindex="0">
<table><thead><tr>{titles}</tr></thead><tbody>{content}</tbody></table></div>
</body></html>
"""
