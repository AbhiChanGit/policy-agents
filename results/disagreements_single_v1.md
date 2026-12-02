# single_v1 r1: labels that differ from the Project 2 reference

Reference = Project 2 single-agent Claude labels (not human gold). Each row needs a judgment: system error, reference error, or genuinely ambiguous.

- **acc / tone**: system `balanced` vs reference `positive` (source: single)
  - quote: "AI is a tool to enhance learning, not a substitute for learning."
- **buffalo / tone**: system `balanced` vs reference `cautious` (source: single)
  - quote: "Generative AI tools can help students communicate in an unfamiliar language"
- **dartmouth / tone**: system `balanced` vs reference `positive` (source: single)
  - quote: "Dartmouth recognizes emergent Generative Artificial Intelligence technologies as powerful tools for learning."
- **gatech / ai_collaboration**: system `no` vs reference `yes` (source: single)
  - quote: ""
- **harvard / stance**: system `prohibited_by_default` vs reference `instructor_decides` (source: single)
  - quote: "The default is that such use is disallowed unless otherwise stated."
- **harvard / disclosure**: system `required` vs reference `instructor_sets` (source: single)
  - quote: "Any such use must be appropriately acknowledged and cited."
- **northeastern / tone**: system `balanced` vs reference `positive` (source: single)
  - quote: "grasp and master the fundamentals first, then leverage AI to accelerate tasks."
- **pomona / tone**: system `balanced` vs reference `positive` (source: single)
  - quote: "Courses in this tier do not allow the use of any AI."
- **stanford / ai_collaboration**: system `no` vs reference `yes` (source: single)
  - quote: ""
- **uiuc / tone**: system `balanced` vs reference `cautious` (source: single)
  - quote: "AI tools may be used to assist with engineering design as long as proper attribution is provided."
- **uiuc / disclosure**: system `required` vs reference `instructor_sets` (source: single)
  - quote: "document and attribute all AI contributions to your coursework."
- **uw / disclosure**: system `required` vs reference `instructor_sets` (source: single)
  - quote: "Failure to disclose AI use will be considered a violation of academic integrity standards."
