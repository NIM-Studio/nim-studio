# Multimodal Metadata Builder checkpoint

Development checkpoint, not a public release or empirical validation claim.

## Implemented

- Preserves Metadata templates, NIM Manifest and Export preview. Adds **Data types & cohort** inside Metadata Builder (not a new top-level module).
- One traversal of the selected root collects relative path, byte size, suggested research family, scope, role and evidence, including support/derivative/phenotype files in the new inventory without merging them into the legacy raw acquisition summary. Hidden paths and symlinks are excluded. The inventory is paginated, searchable and filterable. Unknown extensions remain visible.
- An extensible 42-family catalogue provides candidate metadata fields, including stimulation (tDCS/tACS/TMS), PET, EEG/MEG/iEEG/EMG, physiology, microscopy, clinical, genetics, biospecimens and other research types. Classification is a proposal, not scientific inference or validation. Users can change family, add custom fields, create manual records, link a participant/session/record, review source labels, and include individual records in an export.
- Lightweight EDF/BDF and BrainVision header readers extract technical sampling information. Existing MRI and PET header readers are retained; NIfTI, DICOM, TIFF and HDF5 container adapters can also be requested per file. TIFF and HDF5 need optional `tifffile` / `h5py` packages; no image arrays or full physiological signal arrays are loaded. Generic table reader reads column names; unsupported formats remain explicit. Source-specific extraction is not universal.
- Load an exported official BIDS schema JSON to look up all supplied metadata field definitions, and choose schema fields in the Add field dialog. This is a field catalogue, not a conditional-rule interpreter. The existing NIM registry remains a preliminary missing-field check; the official validator remains the authoritative separate validation step.
- Cohort mode: preserve existing / select existing variables / define or import. CSV/TSV/XLSX imports match explicit known participant IDs; duplicate or unmatched IDs are rejected; text IDs retain leading zeros. Manual variable definitions, numeric/string/category/ordinal type hints, units, category labels and descriptions, term URI, manual values and per-column selection feed the existing participants TSV/JSON preview. A category list gives per-participant dropdowns. Source values are not changed. The NIM value-type hint is a custom dictionary field, not a BIDS requirement.
- A NIM-native research export contains selected files and manual records, grouped into recording, intervention, assessment, specimen or assay tables with accompanying JSON dictionaries. Metadata and provenance are serialized per record; custom types remain in NIM review files. A separate complete accessible file inventory is selectable. The existing output preview can show the new outputs, and the save dialog supports individual file selection.
- Nipoppy manifest remains separate and keeps its existing narrower acquisition semantics. No stimulation, clinical, or omics family is inserted into the Nipoppy datatype list. The branded profile uses the original upstream square logo and includes a link to Nipoppy documentation. The default-layout study is detected from bids/ and global_config.json; selecting the study root resolves to its BIDS directory. Export suggests the study-root manifest.tsv when absent; if it exists an incrementally named review copy is suggested instead. All writes still use exclusive creation. Local checks do not execute Nipoppy.

## Limitations and safeguards

- No claim of complete conditional BIDS schema execution, arbitrary vendor header support, BIDScoin conversion, NWB/ISA exporter, automated visit linkage, clinical inference, or Nipoppy pipeline execution.
- Scanning is synchronous and in memory; pagination reduces widget size but not the inventory memory footprint. Header parsing work is bounded per supported adapter where possible. Very large datasets need further background-worker/scalability testing.
- Default review location is a sibling folder. On explicit confirmation, a new matched participants.tsv/participants.json pair can be routed to a recognized raw BIDS root if both files are absent. Existing source files are never overwritten. Other standard-location routing and per-record official schema validation are not yet implemented; no false BIDS claims. The BIDS Validator in Data Management is separate.
- File paths and authorized cohort data can still be sensitive; exported metadata requires explicit human disclosure review. There is no anonymization or GDPR certification.
- Test on a synthetic dataset before using live participant data. The module dependencies are unchanged; optional reader dependencies can be installed with `python -m pip install h5py tifffile` when needed.

## Verification

Run the standard-library tests:

    python -m unittest discover -s tests/unit -p "test_research_metadata.py" -v
    python -m unittest discover -s tests/unit -p "test_manifest_checkpoint.py" -v

Native GUI test: launch `python -m nim_studio.app`, select Metadata Builder, scan the demo folder, switch to Data types & cohort, choose a file, inspect sampling information, create a manual tDCS record, define a cohort variable and preview/export selected files. Qt-dependent tests require the local NIM Studio environment.
