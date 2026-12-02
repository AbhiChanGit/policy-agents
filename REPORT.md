# Report: designing, testing and refining a multi-agent policy coder

Project 3b, *Generative AI for Software Development*, University of Cincinnati. Built and run with Claude Code (Claude Opus 5.5 as the developer agent; Claude Sonnet 5.5 as the model inside every pipeline agent), December 2, 2026.

Read [DESIGN.md](DESIGN.md) first for the problem, the agent roles and the reasons for a multi-agent design. This report covers what happened when the system ran: four versions, 14 full runs over 26 policies, 1,456 labels and about 1,400 agent calls. Every number below comes from `results/metrics.json`, which `python src/evaluate.py` regenerates from the saved run records in `runs/`.

## 1. Summary

| Version | What changed | Multi-agent agreement with reference (r1 / r2) | Single-agent baseline (r1 / r2) | Tokens per doc (multi / single) |
|---|---|---|---|---|
| v1 | first specification | 0.923 / 0.904 | 0.885 / 0.894 | 13,230 / 2,307 |
| v2 | tone procedure in prompt, stricter disclosure evidence, blind-first critic | 0.904 / 0.904 | 0.894 / 0.904 | 14,688 / 2,571 |
| **v3 (final)** | **tone label computed by code from the coder's counts** | **0.942 / 0.923** | 0.885 / 0.904 | 14,694 / 2,863 |
| v4 | ablation: remove the extractor to save cost | 0.894 / 0.894 | (not rerun) | 12,421 / n.a. |

Agreement is over 104 labels per run (26 policies x 4 dimensions), so one label is about 1 percentage point. Grounding (quotes found word for word in the policy) was 100% for every configuration and every run.

What I learned, in three sentences. The multi-agent system wins mainly because **dedicated coders with focused evidence** avoid two errors the single agent makes every time (Harvard's sample syllabus text read as a university rule; Georgia Tech's "AI assistant" framing missed). The **critic and adjudicator** add only a small net gain (about +1 label per run) for most of the extra cost. And **rules that matter should be enforced in code, not in prompts**: telling the tone coder to count sentences changed nothing, while having code apply the rule to its counts gave the best version.

## 2. Implementation

### 2.1 Agents and roles

| Agent | Role | Calls per doc |
|---|---|---|
| extractor | sorts the policy's sentences by which dimension they are evidence for; never labels | 1 |
| coder_stance, coder_tone, coder_collab, coder_disclosure | each labels one dimension using only its own decision rule; returns label, verbatim quote, rationale | 4 (parallel) |
| quote checker | Python, not an LLM: is the quote in the policy text, word for word? | 0 |
| critic | independent second coder over all four labels; agrees or disagrees with a suggested label and quote | 1 |
| adjudicator | runs only for disputed dimensions; reads both arguments and picks the label the rule supports | 0 to 4 (mean 0.2) |
| single_agent | the baseline: all four dimensions in one call | 1 |

Each agent is a markdown file in `agents/<version>/` that becomes the system prompt of its own `claude -p` process. The orchestrator (`src/pipeline.py`) runs each process with `--tools ""` (no tools), `--setting-sources ""` and `--strict-mcp-config` (no project or user context), and `--json-schema` (labels restricted to the codebook's values), from a neutral working directory. This gives real context isolation: the critic never sees the coders' instructions, only the outputs the orchestrator chooses to pass on.

### 2.2 How I specified the agents

1. **Start from the codebook.** Each coder spec is the Project 2 codebook table for its dimension plus a role paragraph, so the single and multi-agent systems apply identical rules.
2. **One responsibility per agent**, stated in the first line of each spec ("You do not assign labels", "You did not make these labels; your job is to find mistakes").
3. **Contracts in code.** Output schemas live in `schema_for()` in `src/pipeline.py`. Behaviour switches that are not prompt text live in `agents/<v>/config.json` (`critic_sees_rationale`, `tone_by_counts`, `use_extractor`), so one folder is one complete version of the system.
4. **Fair baseline.** Every clarification given to a multi-agent coder was also given to `single_agent.md` in the same version, so a difference between the two comes from the architecture, not from better instructions.
5. **Smoke test before every corpus run** on 1 to 3 hand-picked documents (Cornell for the stance tie-break, ACC and Northeastern for tone).
6. **Two runs per configuration** (r1, r2) to measure run-to-run noise before believing any difference.

### 2.3 Evaluation measures

- **Grounding**: share of quotes found verbatim (`quote_ok`, unit tested).
- **Rule compliance**: share of labels whose own quote contains the language the rule needs (for example `ai_collaboration = yes` needs a partner word).
- **Agreement and Cohen's kappa vs the Project 2 reference.** The reference was made by one Claude coder in Project 2, so this is a consistency measure, not accuracy against human gold (see section 7).
- **Stability**: share of labels identical between r1 and r2.
- **Cost**: calls, tokens and agent-seconds per document. USD is logged but not compared, because prompt caching roughly halves the cost of any repeated run.

## 3. Test and evaluate: v1

v1 ran twice over all 26 policies. Results (r1): grounding 1.000, rule compliance 0.962, agreement 0.923, stability 0.981, 6.1 calls and 13,230 tokens per document (5.7x the single agent's 2,307).

Per-dimension agreement exposed where the system was strong and weak:

| | stance | tone | collab | disclosure |
|---|---|---|---|---|
| multi v1 r1 | 1.00 | 0.73 | 0.96 | 1.00 |
| single v1 r1 | 0.96 | 0.77 | 0.92 | 0.89 |

I read every disagreement (`results/disagreements_multi_v1.md`) and the agent traces behind them. Weaknesses found:

**W1. Tone collapses to "balanced".** 7 of the 8 multi-agent disagreements were tone, and in all 7 the coder said `balanced` where the reference said `positive` or `cautious`. The coder's rationale showed why: any document mentioning both a benefit and a risk was called balanced, although the rule says balanced needs "similar weight". Stony Brook, where most sentences restrict or warn ("if and only if the instructor permits it in writing", "may not be used as a wholesale substitute"), came out balanced.

**W2. The critic rubber-stamps.** It disagreed with only 3 of 104 labels (2.9%) in r1 and 2 of 104 in r2. Its spec said "disagree only when the rule clearly points elsewhere", and it saw the coder's rationale before forming a view: an anchoring setup. The one valuable catch was real: the stance coder labeled Cornell `instructor_decides`, missing the tie-break ("use ... is only allowed when expressly permitted" is a default), and the critic and adjudicator corrected it.

**W3. Weak disclosure evidence.** For UW, the disclosure coder returned `instructor_sets` backed by "Since there is no single university-wide UW AI policy", a sentence that never mentions disclosure. The label matched the reference, but the evidence did not support it.

**W4. Cost.** 5.7x the tokens of the single agent for +3 to +4 labels per run.

**A bug in my own measuring stick.** The rule checker first flagged BYUI's `disclosure = required` as non-compliant. Its quote, "A statement indicating that AI was used to aid in its production is required in all works", is clearly a disclosure rule; my regex lacked "statement indicating". I fixed the regex before scoring any later version and rescored v1, so all versions are measured by the same checker.

The single agent's errors were different in kind: it read Harvard's sample syllabus statement ("The default is that such use is disallowed unless otherwise stated") as the university's stance, and labeled disclosure `required` for Harvard, UIUC and UW from sample or tier text. The multi-agent system made none of these errors.

## 4. Refine: v2

Changes (diff `agents/v1` against `agents/v2`):

| Weakness | Change |
|---|---|
| W1 tone | `coder_tone.md`: an explicit procedure: sort sentences into BENEFIT, RISK, PROCEDURE; count; positive or cautious when one side leads by 2 or more; "balanced is not a safe default" |
| W2 critic | `critic.md`: decide your own four labels **before** reading the coders' labels; disagree whenever your reading differs and you can cite text; `config.json`: `critic_sees_rationale: false` |
| W2 adjudicator | `adjudicator.md`: ignore confidence and order, check each side's quote actually supports its claim, prefer the most literal reading of the rule |
| W3 evidence | `coder_disclosure.md`: the quote must itself mention disclosure; sample syllabus text means `instructor_sets` |
| fairness | `single_agent.md` received the same tone, disclosure and sample-text clarifications |

**Result: no improvement.** Multi-agent agreement went to 0.904 / 0.904 (from 0.923 / 0.904). Tone moved from 0.73 to 0.77 in r1 and stayed at 0.73 in r2.

Why, from the traces:

- **The tone procedure was advisory.** On ACC the tone coder wrote "Counts: benefit 4, risk 2 ... which would point to positive under a strict count", then chose balanced anyway as "a close call". The model followed the procedure and then overrode its result.
- **The critic became more active, not more right.** Disagreement rose to 6.7% and 4.8%. Its overturns were a mix: in r1 it flipped OSU tone to cautious (reference: balanced) and Princeton stance to prohibited_by_default. The Princeton case is genuinely arguable: "students cannot use outside tutors, whether that tutor is an AI bot or not" can be read as a default prohibition. This was the first sign that the reference itself is noisy.
- **Stance dropped from noise, not from a change.** ACC and Georgia Tech moved to `encouraged` although `coder_stance.md` was unchanged from v1. Both texts say students "must learn how to use AI effectively" for their careers, which sits on the line between `permitted_with_conditions` and `encouraged`.

## 5. Iterate: v3

The lesson from v2 was that a decision rule written in a prompt is a suggestion. v3 moves the tone rule into code:

- `coder_tone.md` (v3) asks only for measurements: `benefit_count`, `risk_count`, `procedure_count` and `main_message` (benefit / risk / neither), plus the coder's own label for logging.
- `tone_rule()` in `src/pipeline.py` computes the label: positive if benefit leads by 2 or more, cautious if risk leads by 2 or more, otherwise `main_message` decides. It is unit tested.
- `config.json`: `tone_by_counts: true`. The single agent got the same count fields and the same code rule.

**Result: the best version.** Multi-agent agreement 0.942 / 0.923; tone 0.81 / 0.77; stance 1.00 / 0.96; disclosure 1.00 / 1.00; rule compliance 1.000 in both runs. The code rule overrode the coder's own tone judgment in 1 of 26 documents (r1) and 4 of 26 (r2).

The same change did **not** help the single agent (0.885 / 0.904; tone 0.73 / 0.77), even though its rule overrode its own label in 6 of 26 documents in r1. The counts themselves were worse: a dedicated coder that only counts sentences counted more consistently than a generalist doing four jobs at once.

## 6. Iterate: v4, a cost ablation

The extractor is one of six calls. The policy texts are short (about 1 KB), so I tested whether the coders could do without it: v4 is v3 with `use_extractor: false`.

**Result: worse, so reverted.** Tokens fell 15% (14,694 to 12,421 per document) but agreement fell to 0.894 in both runs. Without the extractor's evidence lists, the critic disagreed far more (8.7% and 13.5%), and it reintroduced the Harvard sample-syllabus error that v1 to v3 never made. The extractor earns its cost by focusing every downstream agent on the right sentences. **v3 is the final system.**

## 7. Results across all runs

### 7.1 Key cases across all 14 runs

"ok" means the label matches the reference.

| case | multi v1 | multi v2 | multi v3 | multi v4 (no extractor) | single v1 | single v2 | single v3 |
|---|---|---|---|---|---|---|---|
| Harvard stance (sample syllabus trap) | ok ok | ok ok | ok ok | wrong wrong | wrong wrong | wrong wrong | wrong wrong |
| Georgia Tech ai_collaboration ("AI assistant") | ok ok | ok ok | ok ok | ok ok | wrong wrong | wrong wrong | wrong wrong |
| UW disclosure (sample text) | ok ok | ok ok | ok ok | ok ok | wrong wrong | ok ok | wrong wrong |
| Cornell stance (tie-break) | ok ok | ok ok | ok ok | ok ok | ok ok | ok ok | ok ok |
| Princeton stance (arguable) | ok ok | arguable ok | ok ok | arguable arguable | ok ok | ok ok | ok ok |

These systematic differences are more convincing than the 2 to 5 point gaps in overall agreement, because they repeat in every run.

### 7.2 What the critic and adjudicator are worth

Comparing each multi-agent run's coder labels (before critique) with its final labels:

| run | coder-only agreement | final agreement | labels changed by critic + adjudicator |
|---|---|---|---|
| v1 r1 | 0.904 | 0.923 | Cornell stance (fixed), UC tone (fixed) |
| v1 r2 | 0.894 | 0.904 | Cornell stance (fixed) |
| v2 r1 | 0.913 | 0.904 | Berkeley tone (fixed), OSU tone (broken), Princeton stance (arguable) |
| v2 r2 | 0.894 | 0.904 | Cornell stance (fixed), OSU tone (broken), Purdue tone (fixed) |
| v3 r1 | 0.933 | 0.942 | Cornell stance (fixed) |
| v3 r2 | 0.923 | 0.923 | ACC stance (broken), Berkeley tone (fixed) |

The review stage has a small positive effect (net +5 labels over 6 runs) and one dependable catch: the dedicated stance coder misses Cornell's tie-break in every run, and the critic fixed it in 4 of 6 runs. Most of the multi-agent advantage is already there before the critic speaks: coder-only agreement averages 0.910 over the six runs, against 0.894 for the single agent's six runs.

### 7.3 Stability and cost

Multi-agent stability is 0.981 (2 labels differ between runs) for v1 to v3; the single agent is 0.962 to 0.990. More agents did not make the system less repeatable. The final multi-agent system uses about 14,700 tokens, 6.2 calls and 27 agent-seconds per document (wall time is lower because the four coders run in parallel), against about 2,900 tokens and 3.6 agent-seconds for the single agent: **5.1x the tokens for about +4 labels per run** (mean agreement 0.933 vs 0.894). The whole project, 14 runs, cost about $8.50 of model usage at list prices.

### 7.4 Reproduce

```bash
python src/run.py --pipeline multi --version v3 --run r3
python src/evaluate.py
python -m unittest discover tests      # 14 tests, no model calls
```

## 8. Summative evaluation: where a reviewer would push back

**"Your reference labels are not ground truth. They were made by Claude, the same model family you are testing."**
Correct, and it is the biggest limitation. Agreement here means consistency with a careful single-agent pass from Project 2, not accuracy. Three things limit the damage. Grounding and rule compliance need no reference at all. The per-case table (7.1) shows errors I verified by reading the policy text: Harvard's "The default is that such use is disallowed unless otherwise stated" sits next to "Once you decide on a policy, make sure you articulate it clearly for your students", which marks it as a template for faculty. And `results/contested_review.csv` lists the 24 (policy, dimension) pairs where any run disagreed with the reference, with the policy text and the vote counts, so a human can adjudicate them in about 15 minutes. If someone fills in its `human_label` column, `src/evaluate.py` automatically scores every configuration against the human-adjudicated reference. Until that is done, the numbers should be read as "agrees with a careful single-agent pass", not as accuracy.

**"The gains are within noise. 26 documents, 2 runs."**
Partly fair. The overall gap between v3 and the single agent is 2 to 5 labels per run, which is small. That is why I lean on the per-case evidence: the Harvard and Georgia Tech differences repeated in 6 of 6 runs, which run-to-run noise does not produce (stability is above 0.96 for every configuration). I would not claim that v3 beats v1 by a meaningful margin; I do claim it fixed tone more than v2 did, and that the extractor matters (v4).

**"Every agent is the same model. A critic that shares the coder's blind spots is not an independent check."**
Agreed, and the data shows it: the critic rarely disagreed, and of the 12 labels its disputes changed (section 7.2), 8 moved toward the reference, 3 moved away and 1 is arguable. A stronger design would make the critic different in some real way: a different model (for example Opus as critic over Sonnet coders), a different input (the critic sees only the quotes, not the whole text), or a deterministic check. The most useful "critic" in this project was the deterministic one: the quote checker and the tone rule in code.

**"Is multi-agent worth 5x the tokens?"**
For this corpus, only barely, and only because of the dedicated coders and the extractor. The critic and adjudicator cost about 1.2 calls per document for about one label per run. If cost mattered I would ship extractor + four coders + code rules and drop the critic, keeping it only for the stance dimension, where it has a proven catch. On longer or messier documents (full web pages instead of curated excerpts) the extractor's value should grow, because v4 already shows the coders lose accuracy without focused evidence even on 1 KB texts.

**"The tone dimension is just ambiguous. Maybe no system can do better."**
Likely true in part. In Project 2 a blind second coder agreed with the reference on tone only 5 of 10 times. Several tone disagreements here (Pomona, Dartmouth, Northeastern) are documents that mix strong encouragement with strong restriction, where reasonable coders differ. Moving the rule into code at least makes the system's tone decisions consistent and explainable: every tone label now comes with sentence counts a human can check.

**"The policy texts were pre-selected excerpts, which makes the task easy."**
Yes. Project 2 stored the key sentences of each policy, not the full pages. Real deployment would need a retrieval step and the extractor would face far more noise. The 100% grounding rate in particular would be harder to keep on full pages.

**"Who did the work?"**
Claude Code (Opus 5.5) wrote the agent specs, the orchestrator, the evaluator and the tests, ran all versions, read the traces and drafted this report, working from the Project 2 data Abhishek collected earlier in the course. Abhishek chose option 3b and the reuse of the Project 2 corpus, and reviews the specs, results and this report before submission. The human adjudication of contested labels (section 8, first point) is the main remaining human task and would make the evaluation independent of Claude.

## 9. Files

| Path | Content |
|---|---|
| `agents/v1..v4/` | complete agent specs and config per version |
| `src/pipeline.py` | agent calls, schemas, quote checker, tone rule, both pipelines |
| `src/run.py` | runs a pipeline over the corpus, resumable |
| `src/evaluate.py` | all metrics, `results/RESULTS.md`, `results/metrics.json`, disagreement lists |
| `src/contested.py` | builds `results/contested_review.csv` for human adjudication |
| `runs/<pipeline>_<version>_<run>/<id>.json` | every final label, every agent's raw output, per-call tokens and time |
| `tests/test_core.py` | 14 unit tests (quote check, kappa, rule checks, tone rule, schemas, spec completeness) |
| `data/` | 26 policy texts, Project 2 codebook and reference labels |
