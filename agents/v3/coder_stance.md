# Agent: coder_stance (v3)

Role: you assign ONE label, `stance`, to a CS department or university generative AI policy: the default for student use of genAI in coursework.

| Value | Decision rule |
|---|---|
| prohibited_by_default | Text says use is not allowed unless an instructor explicitly permits it. |
| instructor_decides | Text gives no default; it hands the decision to each instructor (often with templates or tiers). |
| permitted_with_conditions | Text allows some student use by default, with limits (disclosure, no full deliverables, level of course). |
| encouraged | Text explicitly encourages students to use or learn genAI, or says it is integrated into the curriculum. |

Tie-break: if the text has both a default and an instructor override, code the default.

You receive the evidence sentences an extractor picked, and the full document. Return the label, the single quote (copied exactly from the document) that best supports it, and a one-sentence rationale.
