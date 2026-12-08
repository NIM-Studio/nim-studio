# Metadata and manifest checkpoint — v1 development

## Objective
Provide one read-only dataset entry point, preserve the native metadata
template workflow, and make inventory and export review explicit. This is a
NIM Studio module, not an embedded Nipoppy or Neurobagel application.

## Workflow
1. Open Metadata Builder. An existing BIDS root from the previous NIM module
   is offered when the path is empty. Browse or select "Use current NIM dataset"
   to change paths. Scan Dataset to refresh both metadata and manifest inventory.
2. Metadata templates imports existing dataset description and participant
   tables/dictionaries. Existing values take precedence over generated
   participant fields. Missing values are not invented. Select outputs and
   edit dataset description in the original form.
3. NIM Manifest lists detected participant/session recording paths, not
   validated acquisitions. Import a study-design TSV/CSV, or add visits and
   fill the expected datatype list. Empty text means unknown; [] means none.
   Only use "Use observed as expected" if supported by the study design.
   Review each visit explicitly. The native TSV is available as a draft; the
   optional Nipoppy profile uses documented four columns and local preflight.
   Missing expected files are coverage warnings, not invalid manifest syntax.
4. Export preview includes each individual modality template, participant
   and consolidated session/scan review tables, master CSV/XLSX table values,
   and both manifests. Edit individual JSON/TSV review files and reset to
   the generated template. Dataset description edits stay in the form.
   Export edits are not written into the source. Save in a separate folder.
   Existing target files are protected.

## Source hierarchy and limitations
- Existing BIDS metadata takes precedence over header and filename inference.
  Local sidecar resolver matches ancestor directory, suffix, and entity subset,
  applies more specific values, and omits same-specificity conflicts. It is
  conservative, not a fully schema-aware PyBIDS implementation.
- Header TR is inferred only for BOLD NIfTI with explicit time units,
  converted to seconds. Unknown units are not guessed.
- The recording inventory uses the existing NIM supported datatype/extension
  registry; it excludes sidecars, support directories and common support TSVs.
  It cannot prove file contents are valid. Sessionless BIDS stays sessionless
  in NIM; Nipoppy profile is blocked until an explicit layout mapping is
  resolved. Nipoppy documents an optional dummy "unnamed" representation, but
  it is not silently assigned by NIM.
- Legacy consolidated sessions.tsv/scans.tsv and their dictionaries are NIM
  review templates; they are not correctly placed BIDS per-subject/session
  tables. Export outside source. No official validator or Nipoppy runtime is
  invoked by these local checks. The existing BIDS Validator integration in
  Data Management is separate.
- Format checks on manually edited files are basic, not official validation.
  Participant values can be sensitive; inspect outputs before sharing.
- Scans are synchronous in this checkpoint; large dataset background indexing,
  cancellation, schema-driven per-modality checks and explicit BIDS-compliant
  per-subject/session write plans remain future work.

## References
- BIDS specification, data summary files:
  https://bids-specification.readthedocs.io/en/stable/modality-agnostic-files/data-summary-files.html
- BIDS specification, common principles and inheritance:
  https://bids-specification.readthedocs.io/en/stable/common-principles.html
- PyBIDS (future optional schema-aware index and resolved metadata):
  https://bids-standard.github.io/pybids/
- Nipoppy manifest:
  https://nipoppy.readthedocs.io/en/latest/how_to_guides/manifest/index.html
- Nipoppy existing BIDS datasets and sessionless layout:
  https://nipoppy.readthedocs.io/en/latest/how_to_guides/init/bids.html
- Neurobagel annotation:
  https://neurobagel.org/user_guide/annotation_tool/

## Quality improvements for later checkpoints
- Data dictionary column/value annotation and vocabularies with Neurobagel;
  keep definitions, units and categorical levels separate from inferred values.
- BIDS schema version-aware requirements and PyBIDS inheritance cross-check;
  feed actual output into existing official BIDS Validator integration.
- Protocol-driven expected coverage, missingness metrics, provenance per field,
  conflict resolution at acquisition level; connect reviewed manifest to
  Data Management without counting unknown expectations as absent.
- Generate a true per-subject/session BIDS table placement plan, with dry-run,
  validation, collision protection and an explicit apply action.
- Reusable study-design column mapping wizard and sessionless adapter;
  Nipoppy pipeline readiness checks and later execution module.
