# MaintainFlow – AI Use Log

According to the instructor's current guidance, AI tools may be used as much as needed; their use must be documented
transparently and the outputs verified by the team. This log records every AI tool, model, date, purpose, prompt,
used output and verification method during the project.

Limitations and risk assessment: [AI_LIMITATIONS.md](AI_LIMITATIONS.md)
Screenshots: [prompt-screenshots/](prompt-screenshots/)

> **Important:** The real records of AI use before the submission preparation (project skeleton, business rules, UI,
> first tests, README, presentation text, etc.) and of how the simulated stakeholder scenarios were prepared have not
> yet been provided by the team. They have not been invented; the rows below are left to be filled in. Without knowing
> where AI was used, "no AI used" must not be written either.

## 1. Summary table

| No. | Date | Tool | Model / version | User | Purpose | Evidence |
|---|---|---|---|---|---|---|
| AI-01 | 14 Dec 2026 | Claude Code (claude.ai Projects, cloud environment) | Claude Opus 5.5 (`claude-opus-5-5`) | Team lead `haticetecirr` (started the session) | Project audit, code fixes, test extension, submission documents, commits on behalf of members | §2 of this log; conversation in claude.ai; screenshot [TO BE ADDED BY TEAM] |
| AI-02 | [ ] | [ ] | [ ] | [ ] | [e.g. simulated stakeholder interview scenarios] | [ ] |
| AI-03 | [ ] | [ ] | [ ] | [ ] | [e.g. data model design] | [ ] |
| AI-04 | [ ] | [ ] | [ ] | [ ] | [e.g. UI templates / CSS] | [ ] |
| AI-05 | [ ] | [ ] | [ ] | [ ] | [e.g. README and presentation text] | [ ] |

## 2. Entry AI-01 – Submission preparation (14 Dec 2026)

**Tool and model:** Claude Code in a cloud development environment inside claude.ai Projects; model Claude Opus 5.5 (`claude-opus-5-5`).

**Prompts (summary; full text in the claude.ai conversation):**
1. The team lead provided the source code and her plan `MaintainFlow_Tamamlanma_Plani_Claude.md` and asked: read and apply
   the plan; audit the project and compare it with the instructor's requirements; complete missing code, documents, UML
   and tests; apply the needed design pattern and SOLID changes; do not break working features or the UI design; add
   nothing unnecessary; test everything; do not invent stakeholder interviews, visits, team data, permissions or past AI
   screenshots and list them separately; inform before changing code and before committing.
2. Distribute the work among the five members (GitHub user names given).
3. Commit each group from the member's own GitHub account (connected one at a time), open a PR and merge it.
4. Integrate the team's simulated stakeholder interview scenarios into the requirements analysis, compare them with the
   code, and prepare the documents in English; then translate all documents into English.

**What the AI did and what the team used:**

| Output | File(s) | Status |
|---|---|---|
| Project audit | `docs/PROJECT_AUDIT.md` | Used |
| Security settings (secret key required in production, secure cookies, password validators) | `config/settings.py` | Approved by the team lead (decision card) |
| Photo type/content validation | `maintenance/forms.py` | Approved |
| Observer refactoring (notifications separated from services) | `maintenance/events.py`, `notifications.py`, `services.py`, `apps.py` | Approved |
| Tests split into unit/integration, 37 new tests | `maintenance/tests/` | Approved |
| Stakeholder analysis from the team's simulated scenarios, SRS, interview guide | `docs/01-requirements/` | Simulated; real interviews still needed |
| Design and architecture documents | `docs/02-design/` | Used |
| UML diagrams (Mermaid source + SVG/PNG) | `docs/03-uml/` | Used |
| Pattern and OOP/SOLID documents | `docs/04-quality/` | Used |
| Test plan, cases, report | `docs/05-testing/` | Used |
| This log and the limitations discussion | `docs/06-ai-usage/` | Past entries to be filled in by the team |
| Team contributions and commit plan | `docs/07-team/` | Names and student numbers to be filled in |
| README update, user guide | `README.md`, `docs/08-user-guide/` | Used |
| Visit summary template, presentation outline, demo script, possible questions | `docs/09-industry-visit/`, `docs/10-presentation/` | Team approval needed |
| **Commits and PRs** | GitHub `haticetecirr/maintainflow` | Created by the AI from each member's own connected GitHub account, after the team lead approved each push; every commit carries a `Co-Authored-By: Claude` line |

**Verification (done by the AI, with evidence):**
- Tests were run after every change; final result 64/64 (see [TEST_REPORT.md](../05-testing/TEST_REPORT.md)).
- The new tests were also run against the pre-change code; they failed only at the fixed points.
- Notifications produced by the demo data were compared before and after the Observer refactoring: identical.
- The application was run in a real browser (Chromium) and the end-to-end flow was tried.
- Diagrams were rendered and compared with the code (class names, relationships, function names).
- Every test name, file path and function name mentioned in the documents was checked automatically against the code.
- The commit plan order was simulated in a separate copy; tests passed after every step.

**Verification the team must do:**
- [ ] Every member read their own part, compared it with the code and understood it.
- [ ] `python manage.py test maintenance` was run on every member's computer.
- [ ] The application was opened locally and the demo flow tried.
- [ ] Every claim in the documents (e.g. which file a pattern is in) was checked by at least one member.

**Limitations:** The AI had no access to earlier conversations, team members, any organisation or the instructor's
original brief; the brief items were taken from the team lead's plan. Stakeholder, visit and team information was
therefore left blank. The stakeholder interviews are simulated scenarios supplied by the team, not real interviews.

## 3. Entry template (for earlier use)

Copy and fill in for every significant AI use.

```
### Entry AI-0X – <short title>
Date:
Tool and model/version:          (e.g. ChatGPT, GPT-x; Claude, Claude ...; GitHub Copilot)
Team member:
Purpose:
Prompt (full text or summary):
Part of the AI output used:      (with file/function names)
Changed / rejected parts and why:
How it was verified / tested:
Screenshot: prompt-screenshots/AI-0X_...
```
