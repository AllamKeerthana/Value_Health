# AI Usage Report

## 1. AI Tools Used

The team used the following AI tools during the development and review of the Expense Claim Checker project:

- **Claude Code:** Assisted with most of the code, tests, scripts, and documentation. Its suggestions and generated changes were reviewed against the project requirements.
- **ChatGPT (OpenAI):** Used for reviewing the project against the assignment brief, understanding the repository, debugging suggestions, documentation improvements, and test-case analysis.
- **Inside the Product (Optional):** `qwen2.5:3b` through Ollama and `openai/gpt-oss-20b` through Groq were considered as optional bill-reading models. They are used only for extracting bill fields. The actual claim decisions are made by deterministic rules and SQL, not by the AI models.

AI-generated suggestions were treated as assistance rather than final decisions. The team reviewed the requirements, code, test results, and outputs before accepting changes.

## 2. Cases Where the AI Agent Was Wrong

| Tool | Mistake | How We Caught It | Correction |
|---|---|---|---|
| Claude Code | The initial version read `Sub Total` as the final bill total, counted rejected meals towards the daily meal limit, and rejected a resubmitted bill as a duplicate. | Reviewed the implementation against the assignment requirements and tested the affected cases. | Corrected the logic and added individual tests for these cases. |
| Claude Code | The bill reader was initially tuned using only our generated bills, achieving 100% accuracy on them but only 45.5% on bills handwritten by a teammate. | Tested it using the teammate's Batch A bills. | Improved the reader using the observed issues, then evaluated it on Batch B once, achieving 83.3%. The evaluation documentation also explains why the original 100% result was not strong evidence of generalisation. |
| Claude Code | The LLM reader allowed a local model to invent a bill time, which could potentially lead to an incorrect approval of a late-night cab claim. | Identified the issue during a live comparison run. | Updated the approach so that a model-extracted value must be supported by information present in the bill. |
| Claude Code | Month-first dates and greeting lines in some bill layouts were interpreted incorrectly or silently. | Identified the issues through layout stress testing. | Improved the handling of unclear information so that missing or uncertain details can be requested instead of silently assumed. |
| ChatGPT | Initially treated additional policy rules as though they had been explicitly supplied by the organisers. | Checked the assignment brief and confirmed that teams were expected to introduce their own 2–3 additional rules. | Clarified that these additional rules are team-defined policy decisions. |
| ChatGPT | Initially interpreted `Ride ID: BR-1501` in Batch B as a possible bill number. | Checked the actual bill-number extraction patterns in the repository. | Recorded it as an extraction limitation and kept the sealed Batch B data unchanged. |
| ChatGPT | An earlier review gave an overly positive impression of the test execution status. | Attempted to run the complete test suite independently. Test collection failed because the `psycopg` dependency was unavailable, and the environment could not download it. | Recorded that the complete test suite could not be verified in that environment instead of claiming that all tests passed. |

## 3. Responsible Use of AI

- AI suggestions were checked against the assignment brief and the actual repository implementation.
- Generated code and policy suggestions were not accepted without review.
- Extraction behaviour was checked by inspecting the relevant functions and testing challenge inputs.
- We distinguished between organiser requirements, team-defined policy decisions, and possible improvements.
- The sealed test set was committed before tuning and was not modified to make the implementation pass.
- AI models are not responsible for making final expense claim decisions. The application uses deterministic validation rules and SQL for decision-making.

## 4. Conclusion

AI tools were used as development, debugging, and review assistants throughout the project. They helped speed up implementation and identify potential issues, but their suggestions were not always correct. The team verified the outputs, corrected mistakes, made the final implementation decisions, and remained responsible for the submitted project.
