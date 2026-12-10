# NIM Studio templates

Canonical, editable form resources distributed with the application.
Add future reusable forms here; do not duplicate them in individual modules.
Templates must be institution-independent and contain no real participant data,
personal identifiers, credentials, or confidential study information.

- `data_management_plan.docx`: generic research data management plan.
  Project Setup creates an editable copy under `admin/dmp/data_management_plan_draft.docx`.
  Preserve the literal `__NIM_DMP_VERSION__` placeholder in the Word page header
  when editing the source form; the application replaces it with its installed
  version in each generated copy. Existing project documents are never overwritten.

Python modules can read resources through `nim_studio.templates.template_bytes`.
All files in this folder are included as package data and in frozen desktop builds.
