"""Score every run in runs/ and write results/metrics.json and results/RESULTS.md.

Metrics (per configuration = pipeline + version; r1 and r2 are repeated runs):
  grounding    share of labels whose quote appears word for word in the policy text
  compliance   share of labels that pass a mechanical decision-rule check (see RULE_CHECKS)
  agree_ref    share of labels equal to the Project 2 reference (a single Claude coder, NOT human gold)
  kappa_ref    Cohen's kappa vs the reference, per dimension
  stability    share of labels identical between run r1 and run r2
  cost         calls, tokens, USD and agent-seconds per document
  process      (multi only) critic disagreement rate and how often the adjudicator sided with the critic

Usage: python src/evaluate.py
"""
import csv
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pipeline import DIMS, ROOT, load_doc  # noqa: E402

RESULTS = os.path.join(ROOT, "results")

PARTNER = r"partner|collaborat|colleague|coach|tutor|pair[- ]program|assistant|helper|teammate"
DISCLOSE = r"disclos|cite|citation|attribut|acknowledg|identif|document|transparen|credit|statement indicating|indicate"
RESTRICT = (r"unless|only (?:be )?(?:allowed|permitted|if|when|with)|if and only if|not allowed|disallowed|"
            r"may not|prohibit|expressly|explicit")

# A label fails a check when its own quote does not contain the language its decision rule requires.
RULE_CHECKS = {
    ("ai_collaboration", "yes"): PARTNER,
    ("disclosure", "required"): DISCLOSE,
    ("disclosure", "instructor_sets"): DISCLOSE,
    ("stance", "prohibited_by_default"): RESTRICT,
}


def complies(dim, label, quote):
    pat = RULE_CHECKS.get((dim, label))
    return None if pat is None else bool(re.search(pat, quote, re.I))


def kappa(a, b):
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(a) | set(b)) / (n * n)
    return 1.0 if pe == 1 else round((po - pe) / (1 - pe), 3)


def load_reference():
    with open(os.path.join(ROOT, "data", "reference_p2.csv"), encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def load_adjudicated(ref):
    """Reference with human overrides from results/contested_review.csv, or None if nobody filled it in."""
    path = os.path.join(RESULTS, "contested_review.csv")
    if not os.path.exists(path):
        return None, 0
    adj = {i: dict(r) for i, r in ref.items()}
    n = 0
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["human_label"].strip():
                adj[r["id"]][r["dim"]] = r["human_label"].strip()
                n += 1
    return (adj, n) if n else (None, 0)


def load_runs():
    runs = defaultdict(lambda: defaultdict(dict))  # config -> run -> id -> record
    for d in sorted(glob.glob(os.path.join(ROOT, "runs", "*_*_*"))):
        if not os.path.isdir(d):
            continue
        pipe, ver, run = os.path.basename(d).split("_", 2)
        for f in glob.glob(os.path.join(d, "*.json")):
            with open(f, encoding="utf-8") as fh:
                rec = json.load(fh)
            runs[f"{pipe}_{ver}"][run][rec["id"]] = rec
    return runs


def score_run(recs, ref, adj=None):
    ids = sorted(recs)
    out = {"n_docs": len(ids)}
    g = [recs[i]["final"][d]["grounded"] for i in ids for d in DIMS]
    out["grounding"] = round(sum(g) / len(g), 3)
    comp = [complies(d, recs[i]["final"][d]["label"], recs[i]["final"][d]["quote"]) for i in ids for d in DIMS]
    comp = [c for c in comp if c is not None]
    out["compliance"] = round(sum(comp) / len(comp), 3) if comp else None
    out["agree_ref"], out["kappa_ref"] = {}, {}
    for d in DIMS:
        a = [recs[i]["final"][d]["label"] for i in ids]
        b = [ref[i][d] for i in ids]
        out["agree_ref"][d] = round(sum(x == y for x, y in zip(a, b)) / len(ids), 3)
        out["kappa_ref"][d] = kappa(a, b)
    allm = [recs[i]["final"][d]["label"] == ref[i][d] for i in ids for d in DIMS]
    out["agree_ref"]["all"] = round(sum(allm) / len(allm), 3)
    if adj:
        out["agree_adjudicated"] = {d: round(sum(recs[i]["final"][d]["label"] == adj[i][d] for i in ids) / len(ids), 3)
                                    for d in DIMS}
        hits = [recs[i]["final"][d]["label"] == adj[i][d] for i in ids for d in DIMS]
        out["agree_adjudicated"]["all"] = round(sum(hits) / len(hits), 3)
    calls = [c for i in ids for c in recs[i]["calls"]]
    out["cost"] = {
        "calls_per_doc": round(len(calls) / len(ids), 2),
        "tokens_per_doc": round(sum(c["input_tokens"] + c["output_tokens"] for c in calls) / len(ids)),
        "usd_per_doc": round(sum(c["cost_usd"] for c in calls) / len(ids), 4),
        "agent_seconds_per_doc": round(sum(c["wall_s"] for c in calls) / len(ids), 1),
        "usd_total": round(sum(c["cost_usd"] for c in calls), 3),
    }
    if recs[ids[0]]["pipeline"] == "multi":
        crit = [recs[i]["trace"]["critic"][d]["verdict"] == "disagree" for i in ids for d in DIMS]
        src = Counter(recs[i]["final"][d]["source"] for i in ids for d in DIMS)
        out["process"] = {"critic_disagree_rate": round(sum(crit) / len(crit), 3),
                          "final_source": dict(src),
                          "repairs": sum(1 for c in calls if c.get("repair"))}
    # v3+: how often the code rule for tone overrode the model's own tone label
    tone_src = [(recs[i]["trace"].get("coders", recs[i]["trace"].get("single_agent", {})) or {}).get("tone", {})
                for i in ids]
    with_model = [t for t in tone_src if "model_label" in t]
    if with_model:
        out["tone_rule_overrode_model"] = round(sum(t["model_label"] != t["label"] for t in with_model)
                                                / len(with_model), 3)
    return out


def stability(r1, r2):
    ids = sorted(set(r1) & set(r2))
    same = [r1[i]["final"][d]["label"] == r2[i]["final"][d]["label"] for i in ids for d in DIMS]
    per = {d: round(sum(r1[i]["final"][d]["label"] == r2[i]["final"][d]["label"] for i in ids) / len(ids), 3)
           for d in DIMS}
    per["all"] = round(sum(same) / len(same), 3) if same else None
    return per


def disagreement_report(config, recs, ref):
    """Every label that differs from the reference, with both quotes, for manual error analysis."""
    lines = [f"# {config} r1: labels that differ from the Project 2 reference\n",
             "Reference = Project 2 single-agent Claude labels (not human gold). "
             "Each row needs a judgment: system error, reference error, or genuinely ambiguous.\n"]
    for i in sorted(recs):
        for d in DIMS:
            f = recs[i]["final"][d]
            if f["label"] != ref[i][d]:
                flag = "" if f["grounded"] else " **(quote NOT in text)**"
                lines.append(f"- **{i} / {d}**: system `{f['label']}` vs reference `{ref[i][d]}` "
                             f"(source: {f['source']}){flag}\n  - quote: \"{f['quote']}\"")
    return "\n".join(lines) + "\n"


def main():
    ref = load_reference()
    runs = load_runs()
    os.makedirs(RESULTS, exist_ok=True)
    adj, n_human = load_adjudicated(ref)
    metrics = {}
    for config, byrun in sorted(runs.items()):
        m = {run: score_run(recs, ref, adj) for run, recs in sorted(byrun.items())}
        if "r1" in byrun and "r2" in byrun:
            m["stability_r1_r2"] = stability(byrun["r1"], byrun["r2"])
        metrics[config] = m
        if "r1" in byrun:
            with open(os.path.join(RESULTS, f"disagreements_{config}.md"), "w", encoding="utf-8") as f:
                f.write(disagreement_report(config, byrun["r1"], ref))
    metrics["_meta"] = {"human_adjudicated_pairs": n_human}
    with open(os.path.join(RESULTS, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=1)
    metrics.pop("_meta")

    rows = ["| config | run | docs | grounding | rule compliance | agree w/ ref (all) | stance | tone | collab | disclosure | stability r1/r2 | calls/doc | tokens/doc | agent-s/doc | critic disagree |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for config, m in metrics.items():
        st = m.get("stability_r1_r2", {}).get("all", "")
        for run in [k for k in m if k.startswith("r")]:
            s = m[run]
            a = s["agree_ref"]
            rows.append(f"| {config} | {run} | {s['n_docs']} | {s['grounding']:.3f} | {s['compliance']} | "
                        f"{a['all']:.3f} | {a['stance']:.2f} | {a['tone']:.2f} | {a['ai_collaboration']:.2f} | "
                        f"{a['disclosure']:.2f} | {st} | {s['cost']['calls_per_doc']} | "
                        f"{s['cost']['tokens_per_doc']} | {s['cost']['agent_seconds_per_doc']} | "
                        f"{s.get('process', {}).get('critic_disagree_rate', '')} |")
    if adj:
        rows += ["", f"Agreement with the human-adjudicated reference ({n_human} contested pairs judged by a human):", "",
                 "| config | run | all | stance | tone | collab | disclosure |", "|---|---|---|---|---|---|---|"]
        for config, m in metrics.items():
            for run in [k for k in m if k.startswith("r")]:
                a = m[run]["agree_adjudicated"]
                rows.append(f"| {config} | {run} | {a['all']:.3f} | {a['stance']:.2f} | {a['tone']:.2f} | "
                            f"{a['ai_collaboration']:.2f} | {a['disclosure']:.2f} |")
    with open(os.path.join(RESULTS, "RESULTS.md"), "w", encoding="utf-8") as f:
        f.write("# Results (generated by src/evaluate.py, do not edit by hand)\n\n"
                "Reference = Project 2 labels made by a single Claude coder; agreement with it is "
                "a consistency signal, not accuracy against human gold.\n\n" + "\n".join(rows) + "\n")
    print("\n".join(rows))


if __name__ == "__main__":
    main()
