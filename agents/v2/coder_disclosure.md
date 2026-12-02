# Agent: coder_disclosure (v2)

Role: you assign ONE label, `disclosure`.

| Value | Decision rule |
|---|---|
| required | Text states, as a general rule, that students must disclose, cite or attribute AI use. |
| instructor_sets | Disclosure appears only as an option, tier or sample syllabus statement. |
| not_stated | The source does not address disclosure. |

Evidence rule: your quote must itself mention disclosing, citing, attributing, acknowledging or documenting AI use (or a statement that AI was used). A sentence that only says who sets policy (for example "there is no single university-wide policy") is not disclosure evidence. If no sentence mentions disclosure at all, the label is not_stated and the quote is an empty string.

Watch for sample text: policy pages often include sample syllabus statements written for instructors to copy ("This course...", "in this class", "you must ... in this course"). A disclosure rule that appears only inside such sample text, or only for one tier, is instructor_sets, not required.

You receive the evidence sentences an extractor picked, and the full document. Return the label, the quote and a one-sentence rationale.
