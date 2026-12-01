# NIM Studio — stage 1 modular extraction

This is a private development overlay, not a release or a complete standalone distribution. Apply only to a separate copy of the original project. The existing assets, legal documents, documentation, build specification and dependency configuration remain in that copy. No legal or version changes are included.

## Design

The six feature packages own their respective views and operation groups. Shared branding, stylesheet, navigation, dialogs and radar rendering are in `ui/`. Standards and registries are extracted into `standards/`; resource and legal state handling are in `core/`. The old hidden preview/report widgets and the original builder utility are retained. The main window still owns shared Qt state, signals and initialization order. Mixins deliberately preserve the original `self`-based call graph; they are an intermediate extraction, not independently decoupled services.

The stylesheet is kept verbatim in a Python module to avoid introducing a new runtime resource dependency. Four original `Path(__file__).resolve().parent` expressions now resolve through `PACKAGE_ROOT`, preserving the original package-directory fallback. The original `main` and entry-point path are retained. The package also supports `python -m nim_studio` after installation or with `src` on the Python path.

## Validation

`validation.json` records static validation, and `method-map.json` maps every method to its original line range and destination. The source hash identifies the uploaded candidate, not independently verified historical executable provenance. All extracted Python files compile and their global references resolve statically. Qt runtime behavior, UI appearance, filesystem output, PyInstaller builds and cross-platform behavior have not been tested. The original legal resources and images were not supplied. Do not publish this overlay as a release.

## Windows integration

1. Ensure `E:\NIM Studio\nim-studio` is a separate working copy of the original folder. Do not use the historical folder as the destination.
2. Before overlaying, record a Git baseline after reviewing the files for confidential data, credentials and build artifacts, or make another local backup. Do not push it publicly.
3. Extract the ZIP into a temporary directory. Copy only its `src\nim_studio` contents into the working copy's `src\nim_studio`, leaving `assets` and `legal` intact.
4. Open the working copy in VS Code. Use the same Python environment as the original beta if available. From the project root, run `python -m compileall -q src\nim_studio`, then `python src\nim_studio\app.py`.
5. Compare the original and refactored application on the same platform and environment, using synthetic data only. Check startup and legal dialog, module selection, six tabs, previews, file outputs, errors, and quarantine operations in a disposable sandbox. Do not test with real participant data.
6. If any behavior differs, stop and record the discrepancy before further refactoring. Do not assign a public release tag yet.

## Outstanding work

A second stage should extract Qt-independent services and establish regression tests before changing method signatures or state ownership. Dependency and version inconsistencies, licensing, package data, build portability, and publication rights remain separate tasks.
