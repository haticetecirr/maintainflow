# MaintainFlow – Benefits and Limitations of AI Use

This assessment is based on concrete situations in this project. General points are illustrated with examples from the
project. The team should add its own experiences (from earlier AI use) to §7.

## 1. Benefits

| Benefit | Example in this project |
|---|---|
| Fast audit | Code, README and instructor requirements were compared quickly; gaps were listed (`docs/PROJECT_AUDIT.md`). |
| Finding overlooked error cases | The photo field accepting GIF/BMP and the weak production secret key were found during the audit. |
| Test extension | 27 tests grew to 64; unauthorised access, CSRF, 405 and invalid-input scenarios were added. |
| Document skeletons | SRS, design, UML and test documents were derived from the code and kept consistent. |
| Diagram generation | Mermaid sources were written with the real class and function names and rendered as images. |
| Requirements analysis | The simulated stakeholder scenarios were mapped to the code; two gaps (SR-19 partial, SR-21) were found. |

## 2. Hallucination / false information

**Risk:** AI can describe a function, pattern, test result or interview that does not exist as if it did.

**Measures taken:**
- The pattern document describes only patterns found in the code; Strategy and Factory are listed as "considered, not used".
- The test report uses only the output of commands that were actually run; the raw output file is included.
- Real stakeholder interviews, an industry visit, team contributions and past AI records were not invented; they are marked `[TO BE FILLED BY TEAM]`.
- The simulated interviews are labelled as simulated in every document that uses them.
- Test names, file paths and function names in the documents were checked automatically against the code.

**Remaining risk:** The explanations in the documents were written by AI, so a sentence may differ slightly from the
code. The team should compare each section with the code.

## 3. Incorrect or insecure code

**Risk:** AI can produce code that runs but behaves wrongly, or that contains a security hole. For example, a photo check
that looks only at the file extension would be easy to bypass.

**Measures taken:**
- The photo check looks at both the extension and the real content read by Pillow; a script file named `.png` is rejected by a test.
- After the Observer refactoring, unchanged behaviour was verified by comparing the 33 notifications produced by the demo data.
- The new tests were run against the old code to show that they actually measure something.
- Permission checks were verified by tests at both the view and the service layer.

## 4. Security and privacy risk

- Code and documents given to AI are processed on the provider's systems. Real passwords, API keys, internal company
  documents or personal data must not be given to AI. This project contains only demo accounts (`demo1234`) and fictional demo data.
- Personal information from real stakeholder interviews (names, phone numbers, internal details) must be anonymised before it is pasted into an AI tool.
- Hide e-mails and personal details in screenshots before sharing. Commits made on behalf of members use GitHub's
  `noreply` e-mail addresses so that private e-mail addresses are not published in the public repository.

## 5. Bias

- AI tends towards the most common solutions in its training data. Asked about a "maintenance management system", it
  tends to suggest features of large enterprise systems (stock, cost, SLA calendars). These were left out of scope
  because the project targets a single small facility.
- AI's choice of terms may differ from how people on the shop floor actually talk (e.g. "work order" vs. "fault slip").
  Real stakeholder interviews should reveal such differences.
- **Simulated interviews carry the strongest bias risk in this project:** the answers reflect the team's (or the AI's)
  assumptions and were written after the system existed, so they tend to confirm the current design. This is why the SRS
  marks their requirements as SIM and real interviews are still recommended.

## 6. Over-reliance

- Submitting AI-produced code without understanding it leads to unanswered questions in the preview and the final
  presentation. The instructor expects every member to be able to explain the system.
- Commits were made from members' accounts by the AI. This makes it especially important that each member reads and
  understands the files in their own commit, because the instructor may ask about them.
- Measure: each member should read their section, compare it with the code and answer the questions in
  [POSSIBLE_QUESTIONS.md](../10-presentation/POSSIBLE_QUESTIONS.md) without asking an AI.
- Passing tests are not the only proof of correct code; if AI also wrote the tests, the same wrong assumption can enter
  both. The application should therefore also be tried by hand in a browser.

## 7. Human oversight and verification

| Step | Who | Status |
|---|---|---|
| Approving code changes in advance | Team lead | Done (decision card, 14 Dec 2026) |
| Approving every push before it is sent | Team lead | Done for each commit |
| Running all tests after every change | AI + team | AI ran them; the team will run them on their own computers |
| Comparing documents with the code | Team | [TO BE DONE BY TEAM] |
| Each member reviewing the files committed under their account | Team | [TO BE DONE BY TEAM] |
| Checking for invented information (interviews, visit, contributions, test results) | Team | [TO BE DONE BY TEAM] |

**Team's own experiences (from earlier AI use):** [TO BE FILLED BY TEAM – e.g. a piece of code the AI got wrong and
that was fixed, a suggestion that did not work, a problem solved without AI.]
