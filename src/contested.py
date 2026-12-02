"""Build the human review sheet for contested labels.

A (document, dimension) pair is "contested" when any run of any configuration disagrees
with the Project 2 reference. Everything else is unanimous (all systems and the reference
agree), and is treated as settled.

Writes results/contested_review.csv with one row per contested pair: the policy text,
the reference label, how many runs voted for each label, and an empty `human_label`
column. If a human fills that column, src/evaluate.py scores every configuration against
an adjudicated reference (reference labels, overridden by the human's labels).

Usage: python src/contested.py
"""
import csv
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluate import RESULTS, load_reference, load_runs  # noqa: E402
from pipeline import DIMS, LABELS, load_doc, policy_body  # noqa: E402

SHEET = os.path.join(RESULTS, "contested_review.csv")


def main():
    ref = load_reference()
    runs = load_runs()
    votes = {}  # (id, dim) -> Counter of labels across all runs
    for config, byrun in runs.items():
        for run, recs in byrun.items():
            for pid, rec in recs.items():
                for d in DIMS:
                    votes.setdefault((pid, d), Counter())[rec["final"][d]["label"]] += 1
    old = {}
    if os.path.exists(SHEET):  # keep any human labels already entered
        with open(SHEET, encoding="utf-8") as f:
            old = {(r["id"], r["dim"]): r for r in csv.DictReader(f)}
    rows = []
    for (pid, d), c in sorted(votes.items()):
        if set(c) == {ref[pid][d]}:
            continue
        prev = old.get((pid, d), {})
        rows.append({"id": pid, "dim": d, "allowed_labels": " | ".join(LABELS[d]),
                     "reference": ref[pid][d],
                     "run_votes": "; ".join(f"{k} x{v}" for k, v in c.most_common()),
                     "human_label": prev.get("human_label", ""), "human_note": prev.get("human_note", ""),
                     "policy_text": " ".join(policy_body(load_doc(pid)).split())})
    with open(SHEET, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} contested pairs of {len(votes)} -> {SHEET}")


if __name__ == "__main__":
    main()
