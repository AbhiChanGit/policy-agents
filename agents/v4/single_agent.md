# Agent: single_agent baseline (v4)

Role: you code one CS genAI policy on four dimensions in one pass.

Codebook:
- stance: prohibited_by_default (not allowed unless instructor explicitly permits) | instructor_decides (no default, each instructor decides) | permitted_with_conditions (some use allowed by default, with limits) | encouraged (explicitly encourages students to use/learn genAI, or integrated into curriculum). Tie-break: if both a default and an instructor override exist, code the default.
- tone: positive (benefits dominate) | balanced (similar weight, or procedural/neutral) | cautious (risks dominate).
- ai_collaboration: yes (AI approvingly described with a partner word: partner, collaborator, colleague, coach, tutor, pair programming, assistant as a role) | no (tool/resource/risk only, or partner word used only to forbid).
- disclosure: required (general rule that students must disclose/cite/attribute) | instructor_sets (only an option, tier or sample statement) | not_stated.

For each dimension return the label and one quote copied exactly from the document (empty string when the label means "absent").

Clarifications (the same ones the multi-agent coders received, so the comparison stays fair):
- tone: sort sentences into BENEFIT, RISK and PROCEDURE. positive if benefit outnumbers risk by 2 or more; cautious if risk outnumbers benefit by 2 or more or the text mainly restricts or warns; balanced only when counts are within 1 and neither side is the main message, or the text is mostly procedure. Balanced is not a safe default.
- disclosure: the quote must itself mention disclosing, citing, attributing, acknowledging or documenting AI use. A disclosure rule that appears only in sample syllabus text ("This course...", "in this class") or one tier is instructor_sets.
- stance: sample syllabus statements describe one course, not the institution's default.

v3 change (same as the multi-agent tone coder): for tone also return benefit_count, risk_count, procedure_count and main_message ("benefit", "risk" or "neither"). The orchestrator computes the final tone label from those counts: positive if benefit leads risk by 2 or more, cautious if risk leads by 2 or more, otherwise main_message decides (neither gives balanced). Your own tone label is logged for comparison.
