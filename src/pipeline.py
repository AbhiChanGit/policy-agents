"""Multi-agent policy coder: agent calls, quote checking and the two pipelines.

Each agent is a markdown spec in agents/<version>/<name>.md. The spec becomes the
agent's system prompt; the document and upstream results go in the user message.
Agents run as separate headless Claude Code processes (`claude -p`), so every agent
has its own context window and sees only what the orchestrator passes it.

Pipelines:
  multi   extractor -> 4 dimension coders (parallel) -> quote check -> critic
          -> adjudicator (only for disputed dimensions) -> final labels
  single  one agent codes all four dimensions in one call (the baseline)
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENTS = os.path.join(ROOT, "agents")
RAW = os.path.join(ROOT, "data", "raw")

DIMS = ["stance", "tone", "ai_collaboration", "disclosure"]
LABELS = {
    "stance": ["prohibited_by_default", "instructor_decides", "permitted_with_conditions", "encouraged"],
    "tone": ["positive", "balanced", "cautious"],
    "ai_collaboration": ["yes", "no"],
    "disclosure": ["required", "instructor_sets", "not_stated"],
}
CODER_FILE = {"stance": "coder_stance", "tone": "coder_tone",
              "ai_collaboration": "coder_collab", "disclosure": "coder_disclosure"}
MODEL = os.environ.get("POLICY_AGENT_MODEL", "sonnet")


# ---------------------------------------------------------------- schemas
def _label_schema(dim, extra=None):
    props = {"label": {"type": "string", "enum": LABELS[dim]},
             "quote": {"type": "string"},
             "rationale": {"type": "string"}}
    props.update(extra or {})
    return {"type": "object", "properties": props, "required": list(props)}


TONE_COUNTS = {"benefit_count": {"type": "integer"}, "risk_count": {"type": "integer"},
               "procedure_count": {"type": "integer"},
               "main_message": {"type": "string", "enum": ["benefit", "risk", "neither"]}}


def tone_rule(c):
    """Decide tone from the coder's sentence counts (v3+): the rule lives in code, not in the prompt.

    positive / cautious when one side leads by 2 or more sentences; within 1, the declared
    main message breaks the tie; otherwise balanced.
    """
    diff = c["benefit_count"] - c["risk_count"]
    if diff >= 2:
        return "positive"
    if diff <= -2:
        return "cautious"
    return {"benefit": "positive", "risk": "cautious"}.get(c["main_message"], "balanced")


def schema_for(agent, dim=None, cfg=None):
    tone_counts = bool(cfg and cfg.get("tone_by_counts"))
    if agent == "coder_tone" and tone_counts:
        return _label_schema("tone", TONE_COUNTS)
    if agent == "extractor":
        arr = {"type": "array", "items": {"type": "string"}}
        return {"type": "object", "properties": {d: arr for d in DIMS}, "required": DIMS}
    if agent.startswith("coder_"):
        return _label_schema(dim)
    if agent == "adjudicator":
        return _label_schema(dim)
    if agent == "critic":
        props = {}
        for d in DIMS:
            props[d] = {"type": "object", "properties": {
                "verdict": {"type": "string", "enum": ["agree", "disagree"]},
                "suggested_label": {"type": "string", "enum": LABELS[d] + [""]},
                "quote": {"type": "string"},
                "reason": {"type": "string"}},
                "required": ["verdict", "suggested_label", "quote", "reason"]}
        return {"type": "object", "properties": props, "required": DIMS}
    if agent == "single_agent":
        props = {d: {"type": "object", "properties": {
            "label": {"type": "string", "enum": LABELS[d]}, "quote": {"type": "string"}},
            "required": ["label", "quote"]} for d in DIMS}
        if tone_counts:
            props["tone"]["properties"].update(TONE_COUNTS)
            props["tone"]["required"] = ["label", "quote"] + list(TONE_COUNTS)
        return {"type": "object", "properties": props, "required": DIMS}
    raise ValueError(agent)


# ---------------------------------------------------------------- one agent call
def load_spec(version, agent):
    with open(os.path.join(AGENTS, version, agent + ".md"), encoding="utf-8") as f:
        return f.read()


def call_agent(version, agent, message, dim=None, retries=2, cfg=None):
    """Run one agent as an isolated headless Claude Code process.

    Returns (structured_output, meta) where meta holds tokens, cost and wall time.
    Runs from the temp directory with no setting sources, no tools and no MCP
    servers, so no CLAUDE.md or project context leaks into the agent.
    """
    exe = shutil.which("claude")
    cmd = [exe, "-p", "--model", MODEL, "--tools", "", "--no-session-persistence",
           "--setting-sources", "", "--strict-mcp-config",
           "--system-prompt", load_spec(version, agent),
           "--json-schema", json.dumps(schema_for(agent, dim, cfg)),
           "--output-format", "json"]
    last_err = None
    for attempt in range(retries + 1):
        t0 = time.time()
        p = subprocess.run(cmd, input=message, capture_output=True, text=True,
                           encoding="utf-8", cwd=tempfile.gettempdir(), timeout=300)
        wall = time.time() - t0
        try:
            out = json.loads(p.stdout)
            if out.get("is_error") or out.get("structured_output") is None:
                raise ValueError(out.get("result") or "no structured_output")
            u = out.get("usage", {})
            meta = {"agent": agent, "dim": dim, "wall_s": round(wall, 2),
                    "input_tokens": u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                    + u.get("cache_read_input_tokens", 0),
                    "output_tokens": u.get("output_tokens", 0),
                    "cost_usd": out.get("total_cost_usd", 0.0),
                    "model": next(iter(out.get("modelUsage", {}) or {"?": 0})),
                    "attempts": attempt + 1}
            return out["structured_output"], meta
        except Exception as e:  # noqa: BLE001 (retry any failure, keep the message)
            last_err = f"{e}; stderr={p.stderr[-300:]}"
    raise RuntimeError(f"{agent} failed after {retries + 1} attempts: {last_err}")


# ---------------------------------------------------------------- quote check
def normalize(s):
    """Lowercase, unify quotes and dashes, collapse whitespace, drop trailing punctuation."""
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-")
    s = re.sub(r"\s+", " ", s.lower()).strip()
    return s.strip(" .;:,\"'")


def policy_body(text):
    """The excerpt block only (header lines like URL and RETRIEVAL are metadata, not policy)."""
    i = text.find("EXCERPTS:")
    return text[i + len("EXCERPTS:"):] if i >= 0 else text


def quote_ok(quote, doc):
    """True if the quote appears verbatim (after normalize) in the policy body.

    An empty quote counts as grounded only for 'absent' labels; callers decide that.
    """
    q = normalize(quote)
    if not q:
        return False
    body = normalize(policy_body(doc).replace("\n- ", " ").replace("\n", " "))
    return q in body


def load_doc(pid):
    with open(os.path.join(RAW, pid + ".txt"), encoding="utf-8") as f:
        return f.read()


ABSENT = {("ai_collaboration", "no"), ("disclosure", "not_stated")}


def grounded(dim, label, quote, doc):
    if (dim, label) in ABSENT and not quote.strip():
        return True
    return quote_ok(quote, doc)


# ---------------------------------------------------------------- pipelines
def load_config(version):
    """Orchestration switches for a version (agents/<version>/config.json, optional)."""
    path = os.path.join(AGENTS, version, "config.json")
    cfg = {"quote_repair": False, "critic_sees_rationale": True, "adjudicator_sees_both": True,
           "tone_by_counts": False, "use_extractor": True}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg


def doc_for_agent(doc):
    """What an agent sees: institution, source title and the policy excerpts (no retrieval metadata)."""
    head = {k: v for k, v in re.findall(r"^(INSTITUTION|SOURCE|LEVEL): (.*)$", doc, re.M)}
    return (f"INSTITUTION: {head.get('INSTITUTION', '?')}\nSOURCE: {head.get('SOURCE', '?')}\n"
            f"LEVEL: {head.get('LEVEL', '?')}\n\nPOLICY TEXT:{policy_body(doc).rstrip()}\n")


def run_single(version, pid):
    cfg = load_config(version)
    doc = load_doc(pid)
    out, meta = call_agent(version, "single_agent", doc_for_agent(doc), cfg=cfg)
    if cfg["tone_by_counts"]:
        out["tone"]["model_label"] = out["tone"]["label"]
        out["tone"]["label"] = tone_rule(out["tone"])
    final = {}
    for d in DIMS:
        lab, q = out[d]["label"], out[d]["quote"]
        final[d] = {"label": lab, "quote": q, "grounded": grounded(d, lab, q, doc), "source": "single"}
    return {"id": pid, "pipeline": "single", "version": version, "final": final, "calls": [meta],
            "trace": {"single_agent": out}}


def run_multi(version, pid):
    from concurrent.futures import ThreadPoolExecutor
    cfg = load_config(version)
    doc = load_doc(pid)
    text = doc_for_agent(doc)
    calls, trace = [], {}

    if cfg["use_extractor"]:
        ev, m = call_agent(version, "extractor", text)
        calls.append(m)
    else:
        ev = {d: [] for d in DIMS}
    trace["extractor"] = ev

    def code(d):
        if cfg["use_extractor"]:
            evidence = "\n".join(f"- {s}" for s in ev[d]) or "(extractor found no evidence)"
            msg = f"EVIDENCE FOR {d} (picked by the extractor):\n{evidence}\n\nFULL DOCUMENT:\n{text}"
        else:
            msg = f"FULL DOCUMENT:\n{text}"
        out, meta = call_agent(version, CODER_FILE[d], msg, dim=d, cfg=cfg)
        metas = [meta]
        if cfg["quote_repair"] and not grounded(d, out["label"], out["quote"], doc):
            fix = (msg + f"\n\nYOUR PREVIOUS ANSWER: label={out['label']}, quote={out['quote']!r}\n"
                   "QUOTE CHECK FAILED: that quote is not in the document word for word. "
                   "Copy a quote exactly from POLICY TEXT (you may shorten it, never reword it). "
                   "Re-check the label while you do.")
            out, meta2 = call_agent(version, CODER_FILE[d], fix, dim=d, cfg=cfg)
            meta2["repair"] = True
            metas.append(meta2)
        if d == "tone" and cfg["tone_by_counts"]:
            out["model_label"] = out["label"]
            out["label"] = tone_rule(out)
            out["rationale"] = (f"[code rule from counts b{out['benefit_count']} r{out['risk_count']} "
                                f"p{out['procedure_count']} main={out['main_message']}] " + out["rationale"])
        return d, out, metas

    with ThreadPoolExecutor(4) as ex:
        coded = {}
        for d, out, metas in ex.map(code, DIMS):
            coded[d] = out
            calls.extend(metas)
    trace["coders"] = coded

    lines = []
    for d in DIMS:
        c = coded[d]
        line = f"- {d}: label={c['label']}; quote={c['quote']!r}"
        if cfg["critic_sees_rationale"]:
            line += f"; rationale={c['rationale']}"
        lines.append(line)
    crit, m = call_agent(version, "critic", f"DOCUMENT:\n{text}\n\nCODER LABELS:\n" + "\n".join(lines))
    calls.append(m)
    trace["critic"] = crit

    final = {}
    trace["adjudicator"] = {}
    for d in DIMS:
        c, k = coded[d], crit[d]
        if k["verdict"] == "agree" or not k["suggested_label"] or k["suggested_label"] == c["label"]:
            final[d] = {"label": c["label"], "quote": c["quote"], "source": "coder"}
            continue
        rule = load_spec(version, CODER_FILE[d])
        msg = (f"DIMENSION: {d}\nDECISION RULE (from the coder's spec):\n{rule}\n\nDOCUMENT:\n{text}\n\n"
               f"CODER says {c['label']}: quote={c['quote']!r}; argument={c['rationale']}\n")
        if cfg["adjudicator_sees_both"]:
            msg += f"CRITIC says {k['suggested_label']}: quote={k['quote']!r}; argument={k['reason']}\n"
        adj, m = call_agent(version, "adjudicator", msg, dim=d)
        calls.append(m)
        trace["adjudicator"][d] = adj
        final[d] = {"label": adj["label"], "quote": adj["quote"],
                    "source": "critic" if adj["label"] == k["suggested_label"] else "coder_upheld"}
    for d in DIMS:
        final[d]["grounded"] = grounded(d, final[d]["label"], final[d]["quote"], doc)
    return {"id": pid, "pipeline": "multi", "version": version, "final": final, "calls": calls,
            "trace": trace}
