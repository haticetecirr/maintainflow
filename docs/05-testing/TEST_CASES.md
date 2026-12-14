# MaintainFlow – Test Cases

All automated tests. Test code: `maintenance/tests/`. Plan: [TEST_PLAN.md](TEST_PLAN.md) · Results: [TEST_REPORT.md](TEST_REPORT.md)

- **Unit:** a service function or form is called directly; the HTTP layer is not used. Django `TestCase` provides a temporary test database (models are not isolated from the ORM).
- **Integration:** the Django test client runs the URL → view → form → service → database → template chain; or a management command / the settings are loaded in a separate process.
- **Scenario:** Normal (expected use) or Error (invalid input, invalid transition, unauthorised access).

Total: **64 tests** · Unit 41 · Integration 23 · Normal 28 · Error 33 · Both 3

## `maintenance/tests/test_services.py`

| ID | Class / test | Level | Scenario | Verified behaviour | Requirement |
|---|---|---|---|---|---|
| TC-01 | `DashboardQueryTests.test_overdue_and_repeated_failures` | Unit | Normal | Overdue work and frequently failing machines queries | FR-21 |
| TC-02 | `EquipmentConsistencyTests.test_priority_change_updates_status_and_due_date` | Unit | Normal | Priority Urgent → machine Down and due date 1 day; Medium → Operational again | FR-09, FR-17 |
| TC-03 | `EquipmentConsistencyTests.test_production_stop_marks_equipment_down_until_completed` | Unit | Normal | A production-stopping fault makes the machine Down; Operational after completion | FR-17 |
| TC-04 | `EquipmentConsistencyTests.test_reopen_of_urgent_repair_marks_equipment_down_again` | Unit | Normal | A reopened urgent repair makes the machine Down again | FR-15, FR-17 |
| TC-05 | `EquipmentConsistencyTests.test_urgent_repair_wins_over_planned_maintenance` | Unit | Normal | An urgent fault during preventive maintenance makes the machine Down | FR-17 |
| TC-06 | `EquipmentConsistencyTests.test_work_in_progress_marks_under_maintenance` | Unit | Normal | In-progress work makes the machine Under maintenance | FR-17 |
| TC-07 | `NotificationObserverTests.test_additional_observer_receives_events_without_service_changes` | Unit | Normal | An extra observer receives events without changes to services.py (Observer) | FR-20 |
| TC-08 | `NotificationObserverTests.test_each_event_notifies_the_right_people` | Unit | Normal | Report, assign, priority, complete, reopen events send the right message to the right recipient | FR-20 |
| TC-09 | `NotificationObserverTests.test_system_event_has_no_actor` | Unit | Normal | Preventive maintenance event creates a reminder for supervisors | FR-18, FR-20 |
| TC-10 | `PlannedMaintenanceCycleTests.test_new_task_only_after_previous_one_is_finished` | Unit | Normal | After closing, a new preventive job appears only when the next service date approaches | FR-18, FR-19 |
| TC-11 | `PlannedMaintenanceCycleTests.test_open_repair_does_not_block_planned_maintenance` | Unit | Normal | An open repair does not block preventive work; machine stays Down | FR-17, FR-18 |
| TC-12 | `PlannedMaintenanceTests.test_completion_schedules_next_service` | Unit | Normal | Completing preventive work updates last/next service date | FR-19 |
| TC-13 | `PlannedMaintenanceTests.test_generates_task_and_reminder_once` | Unit | Normal | Preventive work order and reminder created once; re-running creates nothing | FR-18 |
| TC-14 | `PlannedMaintenanceTests.test_not_generated_too_early` | Unit | Normal | No work order 30 days before the service date | FR-18 |
| TC-15 | `ServiceErrorScenarioTests.test_failed_action_leaves_no_history` | Unit | Error | A failed action leaves no history entry | NFR-05 |
| TC-16 | `ServiceErrorScenarioTests.test_inactive_technician_cannot_be_assigned` | Unit | Error | Work cannot be assigned to an inactive technician | BR-04 |
| TC-17 | `ServiceErrorScenarioTests.test_part_quantity_must_be_positive` | Unit | Error | Part with quantity 0 rejected | FR-12 |
| TC-18 | `ServiceErrorScenarioTests.test_priority_of_finished_work_cannot_change` | Unit | Error | Priority of a closed job cannot change | FR-09 |
| TC-19 | `ServiceErrorScenarioTests.test_report_draft_only_while_in_progress` | Unit | Error | Report draft cannot be saved on work not started | FR-12 |
| TC-20 | `ServiceErrorScenarioTests.test_same_priority_is_a_no_op` | Unit | Normal | Choosing the same priority adds no history entry | FR-09 |
| TC-21 | `WorkflowTests.test_completion_requires_report_fields` | Unit | Error | Completion with an empty field is rejected; status unchanged | FR-13 |
| TC-22 | `WorkflowTests.test_full_lifecycle_records_history_with_author` | Unit | Normal | Open→Assigned→In progress→Completed→Closed; each step recorded with the right user, date fields set | FR-14, FR-16 |
| TC-23 | `WorkflowTests.test_history_is_immutable` | Unit | Error | History record cannot be updated or deleted | FR-16 |
| TC-24 | `WorkflowTests.test_invalid_transitions_are_rejected` | Unit | Error | Reopening an open job, completing before starting and closing an assigned job are rejected | BR-01 |
| TC-25 | `WorkflowTests.test_only_technicians_can_be_assigned` | Unit | Error | Work cannot be assigned to an operator | BR-04 |
| TC-26 | `WorkflowTests.test_open_report_can_be_rejected_only_with_reason` | Unit | Normal + error | Open report cannot be closed without a reason; closes with one | FR-10 |
| TC-27 | `WorkflowTests.test_parts_only_while_in_progress` | Unit | Normal + error | Parts can be added only to in-progress work | FR-12 |
| TC-28 | `WorkflowTests.test_reassign_in_progress_hands_over` | Unit | Normal | In-progress job handed over to another technician; previous technician notified | FR-08 |
| TC-29 | `WorkflowTests.test_reopen_requires_note_and_is_counted` | Unit | Normal + error | Reopen without reason rejected; with reason the counter increases and the due date counts from the reopening day | FR-15, BR-03 |
| TC-30 | `WorkflowTests.test_role_permissions` | Unit | Error | Operator cannot assign, technician cannot report a fault or start someone else's job (PermissionDenied) | FR-02, FR-11 |

## `maintenance/tests/test_forms.py`

| ID | Class / test | Level | Scenario | Verified behaviour | Requirement |
|---|---|---|---|---|---|
| TC-31 | `EquipmentFormTests.test_duplicate_code_is_rejected` | Unit | Error | Duplicate machine code rejected | FR-05 |
| TC-32 | `EquipmentFormTests.test_interval_must_be_at_least_one_day` | Unit | Error | Service interval 0 rejected | FR-05 |
| TC-33 | `EquipmentFormTests.test_next_service_date_is_calculated` | Unit | Normal | Next service date calculated as last service + interval | FR-05 |
| TC-34 | `FaultReportPhotoTests.test_extension_must_match_content` | Unit | Error | PNG content with .gif extension and vice versa rejected | NFR-04 |
| TC-35 | `FaultReportPhotoTests.test_jpeg_and_png_are_accepted` | Unit | Normal | JPG, JPEG (upper-case extension) and PNG accepted | NFR-04 |
| TC-36 | `FaultReportPhotoTests.test_non_image_content_is_rejected` | Unit | Error | Non-image content (script with .png extension) rejected | NFR-04 |
| TC-37 | `FaultReportPhotoTests.test_other_image_formats_are_rejected` | Unit | Error | GIF and BMP rejected | NFR-04 |
| TC-38 | `FaultReportPhotoTests.test_photo_is_optional` | Unit | Normal | A report without a photo is valid | FR-06 |
| TC-39 | `FaultReportPhotoTests.test_required_fields` | Unit | Error | Equipment, title and description are required | FR-06 |
| TC-40 | `FaultReportPhotoTests.test_too_large_photo_is_rejected` | Unit | Error | Photo over the size limit rejected | NFR-04 |
| TC-41 | `PartFormTests.test_quantity_must_be_positive` | Unit | Error | Part form requires quantity ≥ 1 | FR-12 |

## `maintenance/tests/test_views.py`

| ID | Class / test | Level | Scenario | Verified behaviour | Requirement |
|---|---|---|---|---|---|
| TC-42 | `AuthorizationViewTests.test_actions_require_post` | Integration | Error | GET on a POST action returns 405 | NFR-02 |
| TC-43 | `AuthorizationViewTests.test_anonymous_post_redirects_to_login` | Integration | Error | POST without login redirects to login | FR-01 |
| TC-44 | `AuthorizationViewTests.test_csrf_token_is_required` | Integration | Error | POST without CSRF token returns 403; data unchanged | NFR-02 |
| TC-45 | `AuthorizationViewTests.test_role_matrix_for_actions` | Integration | Error | 8 unauthorised role/action combinations get 403; data unchanged | NFR-01 |
| TC-46 | `AuthorizationViewTests.test_technician_cannot_report_fault_or_edit_equipment` | Integration | Error | Technician gets 403 on report-fault and edit-equipment pages | NFR-01 |
| TC-47 | `AuthorizationViewTests.test_technician_cannot_work_on_someone_elses_order` | Integration | Error | Starting someone else's job → 403; status unchanged | FR-11 |
| TC-48 | `EndToEndWorkflowTests.test_fault_to_closure_over_http` | Integration | Normal | Report→assign→see notification→start→part→complete→close over HTTP only; equipment status and history correct | UC-01…UC-07 |
| TC-49 | `InvalidInputViewTests.test_assign_form_errors_are_shown` | Integration | Error | Assign form without technician shows an error | FR-07 |
| TC-50 | `InvalidInputViewTests.test_completion_without_report_fields_is_rejected` | Integration | Error | Completion request with empty fields does not change status | FR-13 |
| TC-51 | `InvalidInputViewTests.test_invalid_photo_is_rejected_by_view` | Integration | Error | Invalid photo redisplays the form; nothing saved | NFR-04 |
| TC-52 | `InvalidInputViewTests.test_invalid_transition_shows_error_and_keeps_status` | Integration | Error | Invalid transition shows a (Turkish) error message; status kept | BR-01, NFR-10 |
| TC-53 | `InvalidInputViewTests.test_unknown_work_order_returns_404` | Integration | Error | Unknown work order returns 404 | NFR-10 |
| TC-54 | `ViewTests.test_fault_report_with_photo` | Integration | Normal | Report with photo is saved and shown on the detail page | FR-06 |
| TC-55 | `ViewTests.test_login_required` | Integration | Error | Dashboard without login redirects to login | FR-01 |
| TC-56 | `ViewTests.test_operator_cannot_assign_or_manage_equipment` | Integration | Error | Operator gets 403 for assigning and adding equipment | NFR-01 |
| TC-57 | `ViewTests.test_operator_reports_fault_via_form` | Integration | Normal | Operator reports a fault through the form; machine becomes Down | FR-06, FR-17 |
| TC-58 | `ViewTests.test_pages_render_for_each_role` | Integration | Normal | 6 main pages return 200 for all three roles | FR-03, FR-04, FR-21, FR-22 |
| TC-59 | `ViewTests.test_supervisor_assigns_via_form` | Integration | Normal | Supervisor assigns through the form | FR-07 |

## `maintenance/tests/test_commands.py`

| ID | Class / test | Level | Scenario | Verified behaviour | Requirement |
|---|---|---|---|---|---|
| TC-60 | `GenerateMaintenanceCommandTests.test_management_command` | Integration | Normal | generate_maintenance command creates preventive work | FR-24 |
| TC-61 | `SeedDemoTests.test_seed_demo_builds_consistent_data` | Integration | Normal | Demo data consistent: each machine's status equals the recalculated one | Acceptance criterion 4 |
| TC-62 | `SeedDemoTests.test_seed_demo_refuses_non_empty_database` | Integration | Error | Demo data refused on a non-empty database | — |

## `maintenance/tests/test_settings.py`

| ID | Class / test | Level | Scenario | Verified behaviour | Requirement |
|---|---|---|---|---|---|
| TC-63 | `ProductionSettingsTests.test_production_settings_load_with_secret_key` | Integration | Normal | With a key, production settings load and secure cookies are on | NFR-03 |
| TC-64 | `ProductionSettingsTests.test_secret_key_required_when_debug_off` | Integration | Error | With DEBUG=0 and no key the app does not start | NFR-03 |



## Manual checks

Behaviour not covered by automated tests or that should also be seen in the UI. Results are in [TEST_REPORT.md](TEST_REPORT.md) §5.

| ID | Check | Steps | Expected |
|---|---|---|---|
| MT-01 | End-to-end flow in a browser | `seed_demo` → operator reports a fault → supervisor assigns → technician sees the notification, starts, completes → supervisor closes | Success message at every step, work order "Closed" |
| MT-02 | Invalid photo in the UI | Choose a GIF on the report-fault form and submit | Message "Yalnızca JPG veya PNG fotoğraf yüklenebilir." (only JPG or PNG allowed), nothing saved |
| MT-03 | Unauthorised page | Open `/ariza-bildir/` as a technician | 403 page |
| MT-04 | Admin site | `/admin/` as `supervizor` | Users/equipment editable, work orders read-only |
| MT-05 | Narrow screen | Resize the browser below 760 px | Menu and tables remain readable |
