# Architecture

The current refactoring stage separates the existing application into six feature packages under `src/nim_studio/modules`: project setup, dataset setup, BIDS transformer, metadata builder, data management and duplicate audit. Shared presentation code is in `ui`, scientific registries in `standards`, and shared infrastructure in `core`.

The current implementation uses mixins with shared application state. Independent computational services are a future refactoring objective, not a completed capability. Preserve existing behavior during extraction and validate against the original implementation.
