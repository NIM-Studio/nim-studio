# Architecture

The current refactoring stage separates the existing application into six feature packages under `src/nim_studio/modules`: project setup, dataset setup, BIDS transformer, metadata builder, data management and duplicate audit. Shared presentation code is in `ui`, scientific registries in `standards`, and shared infrastructure in `core`.

The current implementation uses mixins with shared application state. Independent computational services are a future refactoring objective, not a completed capability. Preserve existing behavior during extraction and validate against the original implementation.

## v1.0.0 development checkpoint

The existing six module packages remain. The window retains its QTabWidget page API and
Start-page module selection, with a synchronized left-hand module list as navigation.

`services/assessment.py` is a Qt-independent, read-only shared assessment service.
It builds a local inventory, evaluates bounded metadata screening, confirmed expected
datatype availability, and limited FAIR evidence, and optionally invokes a locally
installed reference BIDS Validator. `services/assessment_report.py` renders and exports
dated assessment snapshots. Data Management runs these services in a background worker
and retains a same-scope baseline during the session. The Transformer exposes observed
and proposed architecture separately, preserves prior mappings and transfer modes, and
links actual source/output roots into the Data Management assessment.

See [Assessment methodology](assessment-methodology.md) for the internal registry and
[Supplementary Methods S1](supplementary-assessment-methods.md) for the prospective
scientific evaluation design. External BIDS Manager/BIDScoin backend integrations,
complete schema-aware metrics, full RDA assessment and cross-root matched evaluation
are not yet implemented in this checkpoint.
