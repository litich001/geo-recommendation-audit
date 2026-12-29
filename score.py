"""Score one brand and one fixed query panel per CSV. Python 3.9+, no network."""
import csv, json, sys
from urllib.parse import urlparse

def score(rows):
    seen, groups = set(), {}
    for line, r in enumerate(rows, 2):
        engine, query, run, state, label, source, evidence = (
            (r[k] or '').strip() for k in 'engine query run state label source evidence'.split())
        key = engine, query, run
        if not all(key) or key in seen:
            raise ValueError(f'missing or duplicate id at line {line}')
        seen.add(key)
        g = groups.setdefault(engine, dict(attempts=0, valid=0, mentions=0,
                                          recommendations=0, first=0, citations=0))
        g['attempts'] += 1
        if state == 'missing' and not (label or source):
            continue
        if (state != 'valid' or not evidence or label not in ('absent','mention','recommend','first')
                or (source and (urlparse(source).scheme not in ('https','http') or not urlparse(source).hostname))):
            raise ValueError(f'inconsistent evidence at line {line}')
        g['valid'] += 1
        g['mentions'] += label != 'absent'
        g['recommendations'] += label in ('recommend','first')
        g['first'] += label == 'first'
        g['citations'] += bool(source)
    for g in groups.values():
        for k in ('mentions','recommendations','first','citations'):
            g[k+'_rate'] = g[k]/g['valid'] if g['valid'] else None
        g['coverage'] = g['valid']/g['attempts']
    return groups

if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8-sig', newline='') as f:
        print(json.dumps(score(csv.DictReader(f)), ensure_ascii=False, indent=2))
