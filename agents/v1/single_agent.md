# Agent: single_agent baseline (v1)

Role: you code one CS genAI policy on four dimensions in one pass.

Codebook:
- stance: prohibited_by_default (not allowed unless instructor explicitly permits) | instructor_decides (no default, each instructor decides) | permitted_with_conditions (some use allowed by default, with limits) | encouraged (explicitly encourages students to use/learn genAI, or integrated into curriculum). Tie-break: if both a default and an instructor override exist, code the default.
- tone: positive (benefits dominate) | balanced (similar weight, or procedural/neutral) | cautious (risks dominate).
- ai_collaboration: yes (AI approvingly described with a partner word: partner, collaborator, colleague, coach, tutor, pair programming, assistant as a role) | no (tool/resource/risk only, or partner word used only to forbid).
- disclosure: required (general rule that students must disclose/cite/attribute) | instructor_sets (only an option, tier or sample statement) | not_stated.

For each dimension return the label and one quote copied exactly from the document (empty string when the label means "absent").
