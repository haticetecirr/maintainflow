# MaintainFlow – Test Plan

## 1. Purpose
Verify the functional requirements (FR), business rules (BR) and security/validation requirements (NFR) of the SRS with
automated tests, covering both normal use and error cases (invalid input, invalid status transition, unauthorised access).

## 2. Scope

| In scope | Out of scope |
|---|---|
| Service-layer business rules | Load / performance testing |
| Form validation | Visual testing in different browsers (checked manually) |
| Views, permissions, CSRF, HTTP methods | Automated testing of the admin site (manual check) |
| Management commands, demo data | Production server setup |
| Loading production settings | Concurrent request (race condition) testing – not realistic on SQLite |

## 3. Test levels

| Level | File | What is tested |
|---|---|---|
| Unit | `test_services.py` | Status transitions, roles, equipment status, preventive maintenance, dashboard queries, Observer |
| Unit | `test_forms.py` | Photo type/size/content, required fields, equipment and part forms |
| Integration | `test_views.py` | Screens, role matrix (403), 405, CSRF, error messages, end-to-end HTTP flow |
| Integration | `test_commands.py` | `generate_maintenance`, `seed_demo` |
| Integration | `test_settings.py` | Secret key required when `DEBUG=0` (separate Python process) |
| Manual | — | Browser flow, UI messages, admin, narrow screen (TEST_CASES §Manual checks) |

Shared fixtures in `BaseTestCase` (`tests/base.py`): a user for each role (two technicians), one category and one machine.

## 4. Scenario types and coverage criteria

- At least one test per FR (traceability: [SRS §12](../01-requirements/SRS.md#12-traceability-matrix)).
- At least one invalid-input or invalid-transition test for every state-changing action.
- At least one unauthorised-access test per role (service and view level).
- Photo upload: valid types, invalid types, extension/content mismatch, non-image content, size limit.
- Preventive maintenance: first generation, re-run, early run, cycle after completion, overlap with an open repair.
- Priority change: equipment status and due date together.

## 5. Environment

| Item | Value |
|---|---|
| Operating system | Linux (cloud development environment) |
| Python | 3.13.18 |
| Django / Pillow | 5.1.15 / 13.0.0 |
| Database | SQLite, in-memory temporary database during tests |

## 6. Running

```bash
python manage.py test maintenance                    # all tests
python manage.py test maintenance -v 2               # with test names
python manage.py test maintenance.tests.test_views   # one file
```

## 7. Entry / exit criteria
- **Entry:** `manage.py check` without errors, migrations up to date (`makemigrations --check`).
- **Exit:** all tests pass; any failure is recorded with its cause and fix in the test report.

## 8. Responsibilities
Test files and test documents: `Halilibrahimsml` (service tests) and `Azracakir` (integration tests, test plan and report) – see [COMMIT_PLAN.md](../07-team/COMMIT_PLAN.md).
