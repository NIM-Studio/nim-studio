# Development

Use a project-specific Python environment and select it in VS Code. The historical runtime is Python 3.14; exact dependencies still require verification. Run the application from the repository root with the selected interpreter and `PYTHONPATH` pointing to `src`, or install the package in editable mode after reviewing package metadata.

Run `python -m compileall -q src/nim_studio` and `python -m pytest -q tests`. These initial checks do not establish GUI equivalence or validate all feature workflows.

Use feature branches, review changes and record release versions with Git tags. Never force-push shared history or overwrite published release tags.
