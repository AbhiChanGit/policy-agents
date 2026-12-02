# multi_v4 r1: labels that differ from the Project 2 reference

Reference = Project 2 single-agent Claude labels (not human gold). Each row needs a judgment: system error, reference error, or genuinely ambiguous.

- **berkeley / tone**: system `cautious` vs reference `balanced` (source: coder)
  - quote: "Use of GenAI on assignments short-circuits the learning process"
- **buffalo / tone**: system `balanced` vs reference `cautious` (source: coder_upheld)
  - quote: "CSE holds the author or authors of a scholarly work to be responsible for its content"
- **dartmouth / tone**: system `balanced` vs reference `positive` (source: coder)
  - quote: "Dartmouth assumes the general rule that GenAI tools are disallowed by default in courses"
- **gatech / stance**: system `encouraged` vs reference `permitted_with_conditions` (source: coder_upheld)
  - quote: "Students need to learn how to use AI effectively because they'll be expected to do so in the real world."
- **harvard / stance**: system `prohibited_by_default` vs reference `instructor_decides` (source: critic)
  - quote: "The default is that such use is disallowed unless otherwise stated."
- **northeastern / tone**: system `balanced` vs reference `positive` (source: coder)
  - quote: "Khoury College encourages less — and potentially zero — AI use in introductory courses"
- **oregonstate / tone**: system `positive` vs reference `balanced` (source: coder_upheld)
  - quote: "AI tools have become a part of how work is being done: in industry, in research, and increasingly in the classroom."
- **pomona / tone**: system `balanced` vs reference `positive` (source: coder)
  - quote: "Students can freely use generative AI tools and do not need to credit their use."
- **princeton / stance**: system `prohibited_by_default` vs reference `instructor_decides` (source: critic)
  - quote: "students cannot use outside tutors, whether that tutor is an AI bot or not."
- **stanford / tone**: system `positive` vs reference `balanced` (source: coder_upheld)
  - quote: "The purpose of this guidance is not to prohibit the use of Generative AI, but to provide a framework for its"
- **stanford / ai_collaboration**: system `no` vs reference `yes` (source: coder)
  - quote: "If the use of a human tutor is permitted for a given task, then it is likely that the use of generative AI"
