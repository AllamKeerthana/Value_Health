# AI Usage Report

## 1. AI Tools Used

The following AI tools were used during the development, testing, and review of the Expense Claim Checker project:

- **Claude Code:** Used extensively to assist with code development, test implementation, scripting, and technical documentation. Generated changes were reviewed and validated against the project requirements.
- **ChatGPT (OpenAI):** Used for reviewing the implementation against the assignment brief, analysing the repository structure, providing debugging recommendations, examining test cases, and improving technical documentation.
- **Optional AI-Based Bill Readers:** The project supports optional integration with `qwen2.5:3b` through Ollama and `openai/gpt-oss-20b` through Groq for extracting information from expense bills. These models are restricted to information extraction. Final claim decisions are determined by the application's rule-based validation logic and SQL operations.

AI-generated outputs were treated as recommendations and were not accepted without verification. Implementation decisions were based on the assignment requirements, code reviews, and evaluation results.

## 2. Cases Where AI-Generated Suggestions Were Incorrect

| AI Tool | Identified Issue | Verification Method | Corrective Action |
|---|---|---|---|
| Claude Code | The initial implementation incorrectly interpreted `Sub Total` as the final bill amount, included rejected meal claims in daily limit calculations, and classified resubmitted bills as duplicates. | Reviewed the implementation against the specified business requirements and executed targeted test cases. | Corrected the extraction and validation logic and introduced dedicated tests for the identified scenarios. |
| Claude Code | The initial bill reader achieved 100% accuracy on synthetically generated bills but only 45.5% accuracy on an independently prepared handwritten evaluation dataset. | Evaluated the extraction system using manually prepared challenge inputs containing varied bill formats. | Improved the extraction logic based on the identified limitations and subsequently evaluated it on a separate challenge batch, achieving 83.3%. The evaluation documentation also acknowledges the limitations of relying exclusively on generated data. |
| Claude Code | The optional LLM-based reader generated a bill time that was not explicitly present in the source document, potentially resulting in an incorrect approval decision for a late-night cab claim. | Identified through a comparative evaluation of the extraction approaches. | Strengthened the extraction validation approach to ensure that extracted values are supported by information available in the original bill. |
| Claude Code | Certain date formats and introductory text in bill layouts were incorrectly interpreted or silently overlooked. | Identified through layout stress testing with different bill formats. | Improved handling of ambiguous and incomplete information so that uncertain fields can be flagged for clarification rather than assumed. |
| ChatGPT | Initially interpreted the requirement for additional policy rules as referring to rules explicitly defined by the organisers. | Cross-checked the interpretation against the assignment brief. | Clarified that the additional policy rules are decisions to be defined by the project team. |
| ChatGPT | Initially interpreted the `Ride ID: BR-1501` field in a challenge bill as a possible bill identifier. | Inspected the repository's bill-number extraction patterns. | Identified the limitation in the existing extraction logic and documented it without modifying the sealed challenge dataset. |
| ChatGPT | An earlier assessment provided an overly positive impression of the overall test execution status. | Attempted to execute the complete test suite in the available development environment. Test collection was interrupted because the `psycopg` dependency was unavailable and the environment could not access the package repository. | Updated the assessment to accurately report that complete test execution could not be verified in that environment. |

## 3. Responsible Use of AI

The following practices were followed to ensure the appropriate use of AI tools throughout the project:

- AI-generated code and recommendations were reviewed before being incorporated into the implementation.
- Project requirements and policy decisions were cross-checked against the assignment brief.
- Extraction behaviour was verified by inspecting the implementation and evaluating different bill formats.
- Evaluation results were examined to identify limitations and avoid relying solely on synthetic test data.
- The sealed test dataset was preserved and was not modified to improve reported evaluation results.
- AI-based components were restricted to optional information extraction. Final expense claim decisions remained under deterministic rule-based and database-driven control.
- Test execution limitations and identified implementation weaknesses were documented rather than presenting unverified results as successful.

## 4. Conclusion

AI tools contributed to the development, debugging, testing, and documentation of the Expense Claim Checker. Their use also highlighted the importance of independently validating generated outputs, identifying incorrect assumptions, and evaluating the system against varied input conditions. All final implementation decisions, verification activities, and project outcomes remained subject to review by the project team.
