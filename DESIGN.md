# Design: a multi-agent coder for university genAI policies

## The problem

Project 2 built a dashboard of how 26 US computer science departments and universities handle generative AI in coursework. One Claude session, guided by a codebook, coded each policy on four questions:

| Dimension | Question | Labels |
|---|---|---|
| `stance` | What is the default for student use of genAI? | prohibited_by_default, instructor_decides, permitted_with_conditions, encouraged |
| `tone` | Does the text lead with benefits or risks? | positive, balanced, cautious |
| `ai_collaboration` | Is AI framed approvingly as a partner (tutor, coach, collaborator)? | yes, no |
| `disclosure` | Must students disclose or cite AI use? | required, instructor_sets, not_stated |

Every label must be backed by a quote that appears word for word in the policy. This is qualitative content analysis: the kind of coding that social science and education researchers do by hand with two human coders and an adjudication meeting.

Project 2 exposed the weak spots of doing this with one agent in one pass:

1. **Rules interfere with each other.** The stance tie-break ("if there is both a default and an instructor override, code the default") is easy to forget when the same prompt is also juggling tone and disclosure. Cornell's policy says both "individual faculty have authority to determine" and "only allowed when expressly permitted"; a single pass is tempted to pick `instructor_decides`.
2. **Nobody checks the coder.** A blind second Claude session agreed with the main labels on stance 10/10 but on tone only 5/10. There was no built-in step that challenged a label.
3. **Evidence can drift.** A model can return a paraphrase that looks like a quote. In Project 2's live spot check, one of eight excerpts (Stony Brook) had left out a condition (Undergraduate Program Director approval) that was on the real page. Nothing in the pipeline caught it automatically.

## Why multi-agent rather than single-agent

The human gold standard for this task is already a multi-person process: independent coders, a disagreement step, an adjudicator. The multi-agent design copies that structure, and each split has a specific reason:

| Design choice | Why it should help | What would show it does not |
|---|---|---|
| One coder per dimension, each seeing only its own rule | Smaller, focused context; a rule cannot be crowded out by three others | Per-dimension agreement no better than the single agent |
| A critic that did not produce the labels | Separates generation from evaluation, so the reviewer is not anchored on its own reasoning | Critic rubber-stamps (disagree rate near 0) or flips correct labels |
| An adjudicator only on disputes | Disagreements get a focused second look instead of a coin flip | Adjudicator always sides with whoever argued last |
| A deterministic quote checker (code, not an LLM) | Grounding is a yes/no fact; no model should grade it | (Cannot fail by design; it is the measuring stick) |
| Separate processes (`claude -p` per agent) | Real context isolation: the critic truly never sees the coder's instructions, only its output | |

The honest counter-argument is cost: the multi-agent pipeline makes about 7 calls per document instead of 1. The evaluation therefore always reports cost next to quality, and the single-agent baseline runs on every version so the comparison stays fair.

## Agents (roles)

```
policy text ──> [extractor] ──evidence per dimension──┐
                                                      ├─> [coder_stance]     ─┐
                                                      ├─> [coder_tone]        │  (run in parallel)
                                                      ├─> [coder_collab]      ├─> quote check (code)
                                                      └─> [coder_disclosure] ─┘          │
                                                                                         v
                                                       [critic] reviews all four labels against the codebook
                                                                                         │
                                                  agree ──> keep coder label             │ disagree
                                                                                         v
                                                       [adjudicator] reads both arguments, picks final label
```

| Agent | Sees | Returns | Spec file |
|---|---|---|---|
| extractor | policy text | sentences sorted by dimension (no labels) | `agents/<v>/extractor.md` |
| coder_stance / _tone / _collab / _disclosure | its own decision rule, extractor evidence, full text | label, verbatim quote, one-sentence rationale | `agents/<v>/coder_*.md` |
| critic | whole codebook (short form), text, four labels | per dimension: agree/disagree, suggested label, quote, reason | `agents/<v>/critic.md` |
| adjudicator | one dimension's rule, text, coder argument, critic argument | final label, quote, reason | `agents/<v>/adjudicator.md` |
| single_agent (baseline) | whole codebook, text | four labels and quotes in one call | `agents/<v>/single_agent.md` |

Outputs are forced into JSON schemas with enum-constrained labels (`--json-schema`), so an agent cannot invent a label outside the codebook. Orchestration switches that are not prompt text (for example "re-ask a coder whose quote failed the check") live in `agents/<v>/config.json`, so a whole version of the system is one folder.

## How the agents were specified

1. **Start from the codebook, not from a blank prompt.** Each coder spec is the Project 2 codebook table for its dimension, nearly verbatim, plus a one-paragraph role statement. This keeps the multi-agent and single-agent systems on the same rules, so differences come from the architecture and not from different wording.
2. **One responsibility per agent.** The extractor is told explicitly that it does not label. The critic is told it did not make the labels and that its job is to find mistakes.
3. **Contracts in code.** Every agent's output schema is defined in `src/pipeline.py` (`schema_for`). The orchestrator, not the agents, decides who sees what.
4. **Version every change.** `agents/v1`, `agents/v2`, ... are complete copies. Each refinement in `REPORT.md` points at the exact file diff.
5. **Smoke test, then corpus.** Each version was first run on one document (Cornell, the known tie-break case) before the full 26-document run.

## Evaluation plan

There is no human gold standard. The Project 2 labels were made by a single Claude coder, so agreement with them measures consistency with a single-agent judgment, not truth. The evaluation therefore leans on measures that need no gold:

- **Grounding**: share of quotes found verbatim in the text (checked by code).
- **Rule compliance**: share of labels whose own quote contains the language the decision rule requires (for example, `ai_collaboration = yes` needs a partner word in the quote; `stance = prohibited_by_default` needs restriction language such as "unless" or "only ... when"). Checked by regex in `src/evaluate.py`.
- **Stability**: each configuration runs twice (r1, r2); the share of identical labels.
- **Agreement and Cohen's kappa vs the Project 2 reference**, with every disagreement listed in `results/disagreements_*.md` and judged by hand (system error, reference error, or genuinely ambiguous).
- **Cost**: calls, tokens, USD and agent-seconds per document.

## Known threats (examined in REPORT.md)

- Same model family for every agent: the critic may share the coder's blind spots.
- 26 documents: one label flip moves a per-dimension score by almost 4 points.
- The policy texts are excerpts Project 2 selected, so the extractor's job is easier than it would be on full web pages.
