# Changelog

## 0.2.2-beta

- Introduced an interactive six-module research workspace with light and dark themes.
- Added background metadata extraction, live scan metrics, elapsed time and cancellation.
- Improved metadata sidecar reuse and handling of non-object JSON files.
- Added delimiter detection for participant CSV/TSV imports.
- Preserved existing BIDS mapping, metadata exports, governance and Duplicate Audit workflows.

## 0.1.1-beta

- Reorganised the original beta into six feature packages and shared UI/infrastructure.
- Prepared GPL-3.0-only licensing and updated application notices; removed mandatory proprietary licence acceptance.
- Added initial repository infrastructure and baseline tests.
- No changes to feature behaviour intended. Full regression and packaging validation pending.

### Fixed

- Corrected BIDS entity extraction for Windows path separators.
- Extended BIDS suffix detection to support additional
  electrophysiological recording formats.

### Development infrastructure

- Added functional regression tests across all six application modules.
- Added GUI initialization and navigation integration tests.
- Integrated automated cross-platform testing and coverage reporting.
- Introduced synthetic datasets for metadata and filesystem testing.

## 0.1.0-beta — legacy

Original controlled beta. See the historical documentation repository and Zenodo record (10.5281/zenodo.21296291).
