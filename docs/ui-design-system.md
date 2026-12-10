# NIM Studio v1 visual checkpoint

The shared theme lives in `src/nim_studio/ui/styles/theme.py`; the reusable
presentation-only widgets live in `src/nim_studio/ui/styles/components.py`.
The dark/light preference is stored locally using Qt settings, not in a dataset.
The header's original logo, application name, subtitle, version and copyright
are unchanged. Existing module availability and sidebar selection are unchanged.

Project Setup, Dataset Setup, Metadata Builder, Duplicate Audit and Start are
not refactored in this checkpoint; they inherit the shared visual theme only.
Existing per-widget styles in legacy modules remain intact.

Transformer and Data Management have presentation updates only, using the
existing scan, mapping, validation, transfer and assessment services. The
Transformer displays inventory and proposed mapping counts as files (not
recordings or scientific QC); this is not official BIDS validation. The latest
actual validator status for each currently selected root is shown separately
and dated; the output tree is a virtual plan. BIDScoin interoperability is
planned and no conversion is run. Official validation requires a locally
installed compatible validator. Data Management's PDF/HTML report remains a
paper-white document preview in both themes.

The BIDScoin and BIDS Validator reference thumbnail images are from the
user-provided assets in the approved Transformer HTML. They identify external
projects and do not imply affiliation or execution. Confirm applicable asset
redistribution/branding terms before a public release; no upstream logo
license is asserted here.
