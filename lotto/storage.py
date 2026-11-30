"""Save results as CSV (full history), JSON and a readable Markdown page."""
import csv
import json
from pathlib import Path

FIELDS = ["date", "game", "draw", "combination", "prize", "winners"]
DRAW_ORDER = {"11AM": 1, "2PM": 2, "4PM": 3, "5PM": 4, "9PM": 5}


def _key(r):
    return r["date"], r["game"], r["draw"]


def _order(r):
    return r["date"], r["game"], DRAW_ORDER.get(r["draw"], 9)


def load(path):
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def merge(old, new):
    """Combine records; newer data replaces older for the same draw."""
    merged = {_key(r): r for r in old}
    changed = 0
    for record in new:
        if merged.get(_key(record)) != record:
            changed += 1
        merged[_key(record)] = record
    return sorted(merged.values(), key=_order), changed


def markdown(records):
    latest = max(r["date"] for r in records)
    lines = [
        "# Latest PCSO Lotto Results", "",
        f"Draw date: **{latest}**", "",
        "| Game | Draw | Combination | Prize (PHP) | Winners |",
        "|---|---|---|---:|---:|",
    ]
    for r in records:
        if r["date"] == latest:
            lines.append(
                f"| {r['game']} | {r['draw']} | {r['combination']} "
                f"| {float(r['prize']):,.2f} | {r['winners']} |"
            )
    lines += ["", "Unofficial copy. Verify with PCSO before relying on it.", ""]
    return "\n".join(lines)


def save(root, records):
    root = Path(root)
    data = root / "data"
    data.mkdir(parents=True, exist_ok=True)
    with open(data / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    latest = max(r["date"] for r in records)
    (data / "latest.json").write_text(
        json.dumps([r for r in records if r["date"] == latest], indent=2) + "\n",
        encoding="utf-8",
    )
    (root / "RESULTS.md").write_text(markdown(records), encoding="utf-8")
