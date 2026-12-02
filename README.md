# policy-agents: a multi-agent coder for university genAI policies

Project 3b for *Generative AI for Software Development* (Dr. Jillian Aurisano, University of Cincinnati), by Abhishek. The system was built with Claude Code, which also ran it.

The system reads a university or CS department policy on generative AI and labels it on four codebook dimensions (stance, tone, AI-as-collaborator, disclosure). Every label must cite a quote that appears word for word in the policy. It reuses the 26-policy corpus from Project 2 ([cs-ai-policy](https://github.com/AbhiChanGit/cs-ai-policy)).

Repository: https://github.com/AbhiChanGit/policy-agents (release tag v1.0.0). A 7-minute presentation deck is in the course submission folder, not in this repo.

| Document | What is in it |
|---|---|
| [DESIGN.md](DESIGN.md) | The problem, why multi-agent instead of a single agent, agent roles, how the agents were specified |
| [REPORT.md](REPORT.md) | Test and evaluate, weaknesses, each refinement round with measured impact, summative evaluation |
| [results/RESULTS.md](results/RESULTS.md) | Generated metrics table for every version and run |
| `results/disagreements_*.md` | Every label that differs from the reference, for error analysis |
| `agents/v1`, `agents/v2`, ... | The complete agent specs for each version (diff them to see each refinement) |

## Pipeline

```
extractor -> 4 dimension coders (parallel) -> quote check (code) -> critic -> adjudicator (disputes only)
```

Each agent is a markdown spec that becomes the system prompt of a separate headless Claude Code process (`claude -p`), with no tools, no project settings and a JSON schema that restricts labels to the codebook. A single-agent baseline (`single_agent.md`) codes all four dimensions in one call. It runs on every version for comparison.

## Run it

Requirements: Python 3.10+ (standard library only) and Claude Code CLI 2.x, logged in (`claude` on PATH). No API key is needed, because calls go through the CLI.

```bash
python src/run.py --pipeline multi  --version v3 --run r1     # 26 docs, about 7 agent calls each
python src/run.py --pipeline single --version v3 --run r1     # baseline, 1 call each
python src/run.py --pipeline multi  --version v3 --run r1 --ids cornell,harvard   # a subset
python src/evaluate.py                                        # rescores everything in runs/
python -m unittest discover tests                             # deterministic parts, no agent calls
```

The model defaults to `sonnet`; set `POLICY_AGENT_MODEL` to change it. Runs are resumable, because finished documents are skipped. Every run record in `runs/<pipeline>_<version>_<run>/<id>.json` keeps the final labels, every agent's raw output (`trace`) and per-call tokens, cost and time.

## Reusing it for another codebook

1. Replace `data/raw/*.txt`. Keep an `EXCERPTS:` line before the policy text, because only text after it is quotable.
2. Edit `DIMS` and `LABELS` in `src/pipeline.py` and the matching coder specs.
3. Put your reference labels in `data/reference_p2.csv` (same columns as `DIMS`).

## Honest limits

The reference labels are Project 2 labels made by a single Claude coder, not a human gold standard. Agreement with them is a consistency signal, not accuracy. See REPORT.md, "Summative evaluation".
