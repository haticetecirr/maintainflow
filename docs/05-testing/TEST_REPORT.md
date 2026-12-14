# MaintainFlow – Test Report

Plan: [TEST_PLAN.md](TEST_PLAN.md) · Cases: [TEST_CASES.md](TEST_CASES.md) ·
Raw output: [test_output_2026-12-14.txt](test_output_2026-12-14.txt)

## 1. Summary

| Item | Value |
|---|---|
| Run date | 14 Dec 2026 |
| Command | `python manage.py test maintenance -v 2` |
| Environment | Linux, Python 3.13.18, Django 5.1.15, Pillow 13.0.0, SQLite (in-memory test database) |
| Total tests | **64** (unit 41, integration 23) |
| Passed | **64** |
| Failures / errors | **0 / 0** |
| Duration | about 12 seconds |
| Additional checks | `manage.py check`: no issues · `makemigrations --check`: no changes |

End of output:
```
Ran 64 tests in 12.178s

OK
```

> The tests were run in the environment above. Team members should run the same command on their own computers and add
> the result (with operating system and Python version) to the table below.

| Team member | OS / Python | Date | Result |
|---|---|---|---|
| [TO BE FILLED BY TEAM] | | | |

## 2. Results by file

| File | Tests | Passed |
|---|---|---|
| `test_services.py` (unit) | 30 | 30 |
| `test_forms.py` (unit) | 11 | 11 |
| `test_views.py` (integration) | 18 | 18 |
| `test_commands.py` (integration) | 3 | 3 |
| `test_settings.py` (integration) | 2 | 2 |
| **Total** | **64** | **64** |

## 3. Evolution of test coverage

| Stage | Tests | Result |
|---|---|---|
| Before submission preparation (`maintenance/tests.py`, audit day) | 27 | 27 passed |
| After splitting into the `maintenance/tests/` folder (code unchanged) | 27 | 27 passed |
| After adding error scenarios and Observer/photo/settings tests | 64 | 64 passed |

The 37 added tests focus on: the unauthorised-role matrix, 405/CSRF, messages for invalid input and transitions, an
end-to-end HTTP flow, photo type/size/content, equipment and part forms, the preventive maintenance cycle, Observer,
production settings and transaction integrity (a failed action leaves no history).

## 4. Defects found and fixes

| No. | Finding | How found | Fix | Verifying test |
|---|---|---|---|---|
| D-01 | The photo field accepted GIF, BMP and files whose extension did not match the content, although the help text says "JPG/PNG". | Temporary test during the audit | `FaultReportForm.clean_photo` checks the extension and the real format read by Pillow; `ALLOWED_PHOTO_FORMATS` setting. | `test_other_image_formats_are_rejected`, `test_extension_must_match_content` |
| D-02 | With `DEBUG=0` and no `DJANGO_SECRET_KEY`, the app ran with the publicly known development key. | Settings review, `check --deploy` | `settings.py` raises `ImproperlyConfigured` in that case. | `test_secret_key_required_when_debug_off` |

**Check that the new tests really detect defects:** the new test files were run against the code before the changes.
As expected they failed only at the fixed points (4 failures, 1 error: two photo tests, two settings tests, and the
Observer test that uses the `events` module, which did not exist in the old code); the other 59 tests also passed on the
old code. This shows the added tests measure the new rules without breaking existing behaviour.

No other test failed and had to be fixed during this work.

## 5. Manual checks

| ID | Check | Date | Result |
|---|---|---|---|
| MT-01 | End-to-end flow in a browser (Chromium, 1366×900): `operator1` reported a fault → `supervizor` assigned → technician saw the notification, started, completed → `supervizor` closed | 14 Dec 2026 | Passed; success message at every step |
| MT-02 | GIF photo on the report-fault form | 14 Dec 2026 | Passed; "Yalnızca JPG veya PNG fotoğraf yüklenebilir." shown, nothing saved |
| MT-03 | Technician opens `/ariza-bildir/` | 14 Dec 2026 | Passed; 403 |
| MT-04 | Admin site | — | **Not done** – team to check |
| MT-05 | Narrow screen (≤ 760 px) | — | **Not done** – team to check |
| — | Notification output after the Observer refactoring | 14 Dec 2026 | The 33 notifications created from the demo data were identical with old and new code |
| — | Demo-script priority change (KNV-01 → Urgent → High) | 14 Dec 2026 | Equipment Down, then Operational again, as described in DEMO_SCRIPT |

## 6. Known limitations

- Concurrent requests (two supervisors assigning the same job at once) were not tested automatically. The code uses
  `select_for_update` and `transaction.atomic`; SQLite serialises all writes instead of locking rows.
- Layout and CSS are not tested automatically.
- Tests were run on one operating system and Python version (see §1 table).
- Serving media files with `DEBUG=0` was not tested (Django does not serve them in production; a web server is needed).
