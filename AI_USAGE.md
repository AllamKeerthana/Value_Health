# AI Usage Report

## 1. AI Tools Used

The team used **ChatGPT (OpenAI)** as an AI assistance tool during the development and review of the Expense Claim Checker project.

It was used for:
- Reviewing the project structure and checking implementation against the assignment requirements.
- Assisting with Python code understanding, debugging suggestions, and test-case analysis.
- Reviewing documentation, database design, API structure, and evaluation results.
- Identifying potential edge cases in bill extraction and expense validation.

AI-generated suggestions were treated as recommendations, not as final decisions. The team reviewed the relevant code, requirements, and outputs before accepting changes.

## 2. Cases Where the AI Agent Was Wrong

### Case 1: Incorrect assumption about additional kickoff rules

**AI suggestion:** The AI initially treated additional policy rules as if they had been explicitly provided by the organisers and suggested implementing them directly.

**How we caught it:** We checked the assignment PDF and confirmed that no separate kickoff-rule document had been provided. The PDF only asked teams to add 2–3 additional rules and gave an example.

**Correction:** We treated the additional rules as team-defined policy decisions rather than organiser-provided requirements.

### Case 2: Incorrect interpretation of a bill identifier

**AI suggestion:** During challenge-batch review, the AI initially considered the `Ride ID: BR-1501` field in Batch B as a possible bill number that could satisfy the bill-number requirement.

**How we caught it:** We checked the actual extraction logic in the repository. The current bill-number patterns do not recognise the `Ride ID` label.

**Correction:** We identified this as an extraction limitation and did not change the sealed Batch B data simply to make the existing implementation pass.

### Case 3: Incorrect conclusion about test execution

**AI suggestion:** An earlier review gave an overly positive impression of the test status.

**How we caught it:** We independently attempted to run the test suite in the available environment. Test collection failed because the `psycopg` dependency was not installed, and the environment could not download the missing package.

**Correction:** We recorded the test status as not fully verified in that environment instead of claiming that the complete test suite had passed.

## 3. How We Used AI Responsibly

- AI suggestions were checked against the assignment PDF and the actual repository implementation.
- We did not blindly accept generated code or policy decisions.
- We verified extraction behaviour by inspecting the relevant functions and challenge inputs.
- We distinguished between confirmed requirements, team-defined decisions, and possible improvements.
- Final implementation decisions and repository changes were reviewed and controlled by the team.

**Conclusion:** AI was used as a development and review assistant. The team remained responsible for validating requirements, checking outputs, making implementation decisions, and maintaining the final submission.