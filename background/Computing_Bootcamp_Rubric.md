### Final assessment of computing bootcamp coursework (4-week intensive)

* **Note**: This rubric synthesises the MulQuaBio assessment guidelines for practicals and final coursework ([mulquabio.github.io](https://mulquabio.github.io/MQB/notebooks/Appendix-Assessment.html))
* **Bootcamp Context**: This assessment recognizes the intensive 4-week format where students rapidly acquire foundational computing skills. Expectations are calibrated for novice programmers making their first steps in scientific computing.*

*Summative marking rubric (total = 100 marks)*

| #     | Criterion                                                      | Weight       | What earns **full marks**                                                                                                                                                                   | Typical reasons for lost marks                                       |
| ----- | -------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **1** | **Repository organisation & workflow discipline**              | **15 marks** | - Correct top-level layout (`code/`, `data/`, **empty** `results/`, optional `sandbox/`) and consistent naming throughout  <br>- No oversized or stray files; sensible use of `.gitignore`. | • Mixed or missing directories (e.g. results committed) • Large binary files left in repo • `.gitignore` absent or incomplete .                       |
| **2** | **Code completeness & functional correctness**                 | **25 marks** | - Every script runs error-free on a clean Linux install and reproduces expected outputs.                                                                                                    | • Runtime errors, missing inputs, hard-wired paths  • Scripts that only work on assessor's machine after fixes. |
| **3** | **Code quality & style** (readability, basic structure, commenting) | **10 marks** | - Basic functions, meaningful variable names, helpful comments explaining *what* and *why*.  <br>- Clear code structure with minimal repetition.                           | • Meaningless variable names (x, data1, temp) • No comments or excessive copy-paste • Monolithic scripts without structure.                                         |
| **4** | **Documentation** (README + basic usage)                        | **15 marks** | - Clear weekly READMEs that state script purpose, basic usage, and example commands. Root README summarizing bootcamp work.                                           | • README missing, empty, or lacking usage examples • No explanation of what each script does.                                               |
| **5** | **Version-control practice (Git fundamentals)**                             | **15 marks** | - Regular commits with descriptive messages; clean repository without unnecessary files; demonstrates understanding of basic Git workflow.                                                                          | • Generic "update" commits, committing generated files, no evidence of version control understanding.                                                  |
| **6** | **Basic error-handling & input validation**                | **8 marks** | - Scripts handle missing files gracefully; basic input checks (file existence, argument count); informative error messages for common issues.                                    | • Scripts crash on missing files • No checks for argument count • Silent failures without explanation.                              |
| **7** | **Problem-solving approach & method implementation**     | **7 marks** | - Demonstrates understanding of the computational problem; implements appropriate basic algorithms; shows logical thinking process.                                                   | • Copy-paste without understanding • Incorrect implementation of basic algorithms • No evidence of problem comprehension.                                                                           |
| **8** | **Reporting & communication of results**                       | **8 marks** | - Clear basic reports with well-labelled figures; concise interpretation that links back to the original question.                                                                       | • Missing or unlabelled figures • No interpretation of results • Report unclear or bundled inside code file.                                               |
| **9** | **Learning progression demonstration**     | **5 marks**  | - Clear evidence of skill development across the 4 weeks; building complexity appropriately from basic to integrated workflows.                                                                        | • No progression visible • Week 4 work identical to week 1 complexity • No evidence of learning development.                                             |

---

#### Marking scale (bootcamp-adjusted)

| Band        | Score    | Overall descriptor                                                           |
| ----------- | -------- | ---------------------------------------------------------------------------- |
| Distinction | 80 -- 100 | Outstanding progress; exemplary foundational computing practice for a 4-week intensive. |
| Merit       | 70 -- 79  | Strong foundational skills; clear evidence of learning with minor areas for improvement.                        |
| Good Pass   | 60 -- 69  | Competent basic skills with some clear areas for development.                        |
| Pass        | 45 -- 59  | Meets minimum bootcamp standards; shows basic understanding with several areas needing work.                   |
| Fail        | < 45     | Does not demonstrate sufficient foundational computing skills for bootcamp completion.                  |

---

#### Bootcamp-Specific Assessment Guidelines

**Week-by-week progression expectations:**
- **Week 1**: Basic file organization, simple scripts that run successfully
- **Week 2**: Functions, basic error handling, meaningful commit messages  
- **Week 3**: Data processing workflows, documentation habits, input validation
- **Week 4**: Integrated analysis workflows, reproducible outputs, clear reporting

**Bootcamp-appropriate standards:**
- **Acceptable shortcuts**: Template usage and guided examples are acceptable for complex tasks
- **Focus priorities**: Working code over perfect code; functionality over advanced elegance
- **Git expectations**: Basic workflow competency; advanced features (branching, PRs) not required
- **Documentation level**: Clear usage examples and basic explanations, not comprehensive troubleshooting guides

**Common beginner considerations:**
- Be lenient on advanced programming concepts not explicitly taught
- Prioritize evidence of learning progression over absolute technical perfection
- Recognize that 4-week intensive learning involves rapid skill acquisition
- Value problem-solving approach even when implementation has minor technical issues
