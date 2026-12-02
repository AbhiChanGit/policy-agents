# multi_v2 r1: labels that differ from the Project 2 reference

Reference = Project 2 single-agent Claude labels (not human gold). Each row needs a judgment: system error, reference error, or genuinely ambiguous.

- **acc / stance**: system `encouraged` vs reference `permitted_with_conditions` (source: coder)
  - quote: "Students must learn how to use AI effectively and responsibly as part of their workforce preparation."
- **buffalo / tone**: system `balanced` vs reference `cautious` (source: coder)
  - quote: "Generative AI is not a substitute for careful, thoughtful, well-reasoned thought"
- **dartmouth / tone**: system `balanced` vs reference `positive` (source: coder_upheld)
  - quote: "Dartmouth recognizes emergent Generative Artificial Intelligence technologies as powerful tools for learning."
- **gatech / stance**: system `encouraged` vs reference `permitted_with_conditions` (source: coder_upheld)
  - quote: "Students need to learn how to use AI effectively because they'll be expected to do so in the real world."
- **northeastern / tone**: system `balanced` vs reference `positive` (source: coder)
  - quote: "Khoury College encourages less — and potentially zero — AI use in introductory courses"
- **osu / tone**: system `cautious` vs reference `balanced` (source: critic)
  - quote: "Because we know AI is not always reliable, users should take time to verify results."
- **pomona / tone**: system `balanced` vs reference `positive` (source: coder)
  - quote: "Courses in this tier do not allow the use of any AI."
- **princeton / stance**: system `prohibited_by_default` vs reference `instructor_decides` (source: critic)
  - quote: "students cannot use outside tutors, whether that tutor is an AI bot or not."
- **stanford / ai_collaboration**: system `no` vs reference `yes` (source: coder)
  - quote: "If the use of a human tutor is permitted for a given task, then it is likely that the use of generative AI"
- **uc / tone**: system `balanced` vs reference `positive` (source: coder)
  - quote: "This information is not intended as a list of restrictions, but as a compass"
