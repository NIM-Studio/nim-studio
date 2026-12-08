# Supplementary Methods S2. Metadata extraction, inventory reconciliation and manifest interoperability

**Manuscript working draft — 8 December 2026.** Companion to Supplementary Methods S1, *Evaluation of dataset curation and governance readiness with NIM Studio*. This document describes the December 2026 development checkpoint and defines prospective evaluation endpoints. It is not a report of empirical validation or a claim of full BIDS, Nipoppy, or FAIR compliance.

## S2.1. Objective and rationale

The objective is to transform heterogeneous existing dataset documentation into a reviewable, traceable and machine-readable metadata inventory while preserving the original research data. The Brain Imaging Data Structure (BIDS) standardizes the hierarchical organization and description of neuroimaging data [1,2]. Metadata completeness, correct association of metadata with recordings, and study-design coverage are complementary but distinct properties. A dataset can have valid names yet lack acquisition metadata; it can have complete metadata for every observed recording while still missing planned follow-up acquisitions.

NIM Studio therefore separates three operations: extraction and generation of metadata templates, reconciliation of the expected and observed study inventory, and preview of proposed exports. The native NIM manifest remains independent of downstream software. A second export profile targets the documented Nipoppy manifest structure [6]. Semantic harmonization through Neurobagel [8] and reference validation are separate stages; the current checkpoint does not invoke those frameworks during the metadata scan.

## S2.2. Input selection and architectural scope

The Metadata Builder accepts an explicitly selected existing dataset directory. When entering the module with no selected root, it may inherit an existing BIDS root from the preceding BIDS Transformer or Data Management workflow or the existing dataset setup. A virtual destination proposal is not an observed dataset. The user can override the inherited path and request a new scan. Changing paths invalidates the previously scanned metadata summary; switching manifest datasets requires review of draft replacement.

The scan is local and read-only. Files are enumerated recursively without following symbolic links and hidden paths are excluded. The main metadata scan excludes top-level sourcedata, derivatives, code, stimuli and phenotype directories to avoid mixing their contents with raw-data metadata. A derivative dataset can be selected as its own root. Unreadable paths produce a scan warning; an incomplete inventory does not satisfy the manifest export gate. The implementation uses a synchronous traversal and holds a summary in session memory; background indexing, bounded caching, cancellation and reproducible scan snapshots are prospective.

A file-level metadata master inventory includes observed paths and supporting files; it is not a count of statistically independent acquisitions. The manifest uses a narrower recording-path eligibility function. This separation prevents companion JSON or electrode/channel tables from automatically creating apparent imaging availability. For messy non-BIDS sources, header extraction can still yield candidates, but reliable participant and session mappings require curation through the BIDS Transformer or a reviewed study inventory.

### S2.2.1. Expanded multimodal inventory (development checkpoint)

The broad research inventory is constructed independently of the narrower BIDS recording inventory from the same directory traversal. Each accessible file is represented by its relative path, byte size, family proposal, scope, evidence and role. Folder and filename tokens and select file extensions provide classification candidates. Distinct scopes are retained for derivatives, source data, code, stimuli and phenotype. Unknown formats remain in the inventory. No family classification is evidence of disease or study-group membership.

The research catalogue separates BIDS datatype candidates from NIM-native families and draft extension references. Non-invasive brain stimulation metadata are documented with reference to BEP037 (https://github.com/bids-standard/bids-specification/issues/1110); intervention records remain separate from acquired EEG/MRI data and from the Nipoppy imaging datatype list. The local schema JSON viewer exposes official metadata definitions when supplied, but does not execute all schema selectors. Official validation and metadata availability remain different concepts.

## S2.3. Metadata source hierarchy and extraction

Metadata are drawn from the existing BIDS dataset description, existing participant tables and dictionaries, directory entities, filename entities, associated JSON, and available NIfTI or DICOM headers. NIM Studio does not infer participant age, sex, diagnosis or cohort membership from images or study labels. Missing custom participant values remain unavailable.

| Source | Extracted or preserved information | Interpretation |
|---|---|---|
| dataset_description.json | Dataset identity, declared BIDS version/type, authors, license, DOI, provenance and source datasets | Existing documentation; editable form fields and retained additional keys |
| participants.tsv / participants.json | Existing participant values, variable columns, dictionary definitions | Existing values take precedence over generated summary values; missing values use n/a |
| Directory & filename entities | Participant/session, datatype, task, acquisition, run, suffix, space and description | Structural observations or inference; not clinical ground truth |
| Associated JSON sidecars | Acquisition metadata and inherited fields matched to recording paths | Existing documentation, not proof of correctness |
| NIfTI headers | Image shape, voxel spacing, stored datatype and eligible BOLD temporal spacing | Header-derived candidates; temporal units must be known to infer repetition time |
| DICOM headers | Scanner/protocol, selected sequence, timing, geometric and PET fields | Header-derived candidates; modality, units and privacy require review |
| Imported study-design TSV/CSV | Expected participant, visit, session and datatype availability | Study expectation only after researcher review |
| User edits | Corrections to form values, manifest rows and individual export-only review files | Explicit manual intervention; not a change to the original dataset |

### S2.3.1. Entity and sidecar resolution

For a path r contained within the dataset root, directory and filename segments are parsed for candidate BIDS entities. The resolver uses the filename suffix and a set of entity tokens. For a recording r and candidate JSON j, let s(r) denote its suffix, T(r) its entity-token set, and d(j) the depth of the candidate directory relative to the selected root. A candidate is eligible when its directory is an ancestor of r, s(j) = s(r), and T(j) is a subset of T(r).

Eligible sidecars are visited from the root to the recording's directory, with increasing token-set cardinality within a directory. At equal depth and specificity, different non-identical values for the same key are treated as ambiguous and that key is omitted from the resolved sidecar dictionary at that level. More specific data may subsequently establish a value. This is a conservative local approximation of the BIDS Inheritance Principle [2], not an implementation of every schema-level inheritance restriction. It does not expose a complete per-file conflict ledger, and omitted sidecar keys can subsequently receive a lower-priority header or filename candidate. A future validation step should compare resolved values with PyBIDS BIDSLayout.get_metadata [3] and explicitly report ambiguous associations.

### S2.3.2. Source precedence and units

For a field f of a recording r, define the available candidate values x(r,f,q), where q identifies a source. The extraction merge processes sources in the order filename, NIfTI, DICOM and existing associated JSON; the last non-missing value wins. Missing values include null, empty string, n/a and empty collections in the local implementation. A source label accompanies each retained field. This precedence preserves documented acquisition information where possible, but source rank is not a measure of truth; an existing sidecar may itself be incorrect.

NIfTI extraction uses NiBabel to read header shape, zooms and stored data type [4], without intentionally analyzing image arrays. For BOLD NIfTI with a positive fourth-axis zoom and recognized time unit u, define TR_s = z4 × k(u), where k(sec) = 1, k(msec) = 10^-3 and k(usec) = 10^-6. Other time units and non-BOLD files do not produce a header-derived TR candidate. Spatial zooms are retained without asserting that all headers are expressed in millimetres. Header-derived temporal spacing still requires acquisition-protocol verification.

DICOM candidates include .dcm, .ima, and extensionless files, read with pydicom using stop_before_pixels=True and permissive parsing [5]. Where available, RepetitionTime, EchoTime and InversionTime are converted from milliseconds to seconds by x_s = x_ms / 1000. Other selected fields include manufacturer, scanner model, field strength, acquisition type and selected geometry. PET information can be obtained from the first radiopharmaceutical sequence item, but radioactivity units, injection timing and acquisition-specific definitions require explicit review; a DICOM tag name alone does not establish a valid BIDS field. No DICOM-to-NIfTI conversion, defacing or pixel-level quality assessment is performed.

### S2.3.2a. Lightweight additional readers and explicit cohort entry

The EDF/BDF reader obtains channel count (n), record duration (d) (seconds), number of records (R), and per-channel samples per data record (m_i). For valid positive d and m_i, the sampling frequency is f_i = m_i/d Hz; a single shared sampling-frequency candidate is reported only if all f_i are equal. Recording duration is R × d seconds if R is nonnegative. The patient and recording identifiers in the fixed header are not returned. For BrainVision, an available positive sampling interval Δt in microseconds gives f = 10^6/Δt Hz. Other adapters expose selected image geometry or container structure without deriving clinical attributes or loading full signal arrays. Optional reader availability and source labels are reported.

The cohort editor imports explicitly authorized text or spreadsheet tables, matches by participant identifier, rejects duplicate or unmatched keys, and retains missing values without inference. Per-variable selection determines the participant columns and definitions exported. Optional terms, units and categorical levels are researcher-supplied. Per-record candidate metadata and manual corrections retain source labels. The proposed validation experiments for these components should measure header extraction agreement against known synthetic headers, exact identifier preservation, import matching error detection and export round-trip consistency. No measured performance estimates are claimed here.

### S2.3.3. Metadata templates and conflict handling

Existing dataset description fields are imported into the editable form; additional original keys and provenance entries are retained where supported. Existing participant columns and rows are merged by participant_id; observed participants not already documented can receive new rows with unavailable values. Duplicate or missing identifier entries in the imported table prevent automatic merging. The original source tables remain untouched.

For datatype/suffix template group g, let V(g,f) be the set of distinct non-missing candidate values for field f across the contributing scan rows. When |V(g,f)| = 1, the common available candidate may be suggested as a template value. When |V(g,f)| > 1, the field is omitted and marked as conflicting in the generated template. Empty sets provide no direct field value. Agreement among available candidates does not prove that the value applies to every recording; missing or conflicting observations can remain. Templates retain a manual-review marker. The general templates and the metadata master inventory should not be mistaken for acquisition-specific, validated sidecars.

The existing modality registry provides a limited rule set of required and recommended fields for selected MRI, PET, EEG, MEG, iEEG, physiological and spectroscopy suffixes. It is not automatically synchronized with all conditional BIDS requirements; some PET requirements, for example, are currently represented only as recommendations. Therefore, local presence findings are preliminary review indicators, not formal schema conformity. A schema-version-aware registry and external validator remain necessary for manuscript-grade compliance assessment.

## S2.4. Native manifest and observed–expected reconciliation

The unit of the native inventory is participant-by-visit, with a separate imaging-session identifier and lists of expected and observed BIDS datatypes. For eligible recording path r, the structural parser returns participant p(r), session s(r) (empty for sessionless BIDS) and datatype m(r). It requires a supported datatype directory, a supported recording extension, and filename prefixes consistent with the parsed participant/session. Supported tabular recordings are restricted to recognized suffix patterns. The parser does not verify that the recording is readable or scientifically usable, nor does it fully group multi-file recordings.

Define the observed set O = {(p,s,m): at least one eligible recording path is observed}. Repeated recordings and companion files do not multiply a participant–session–datatype combination. For a row i, O_i = {m: (p_i,s_i,m) belongs to O}. The initial visit identifier is suggested from the session when available, expected datatypes are blank and review status is no. For sessionless BIDS, visit/session labels are not invented. Explicit mapping must be resolved before exporting the Nipoppy profile; Nipoppy documents an optional dummy representation for sessionless data [7], which NIM does not automatically assign.

| Native field | Definition and treatment |
|---|---|
| participant_id | String identifier without sub- prefix, retaining leading zeros; editable |
| visit_id | Clinical or study visit identifier; editable, not automatically equated with imaging session except as a suggestion |
| session_id | Imaging session without ses- prefix; empty for non-imaging or unresolved sessionless input |
| expected_datatypes | Researcher-entered/imported list; blank = unknown; [] = explicitly none |
| observed_datatypes | Read-only sorted set of supported detected datatypes for the matching participant/session |
| reviewed | Explicit yes/no confirmation; observation changes reset review |

Study inventory files can be imported in TSV or CSV format. The importer supports the native expected_datatypes field or the Nipoppy datatype field. Prefixes are removed from imported participant/session labels; imported observations and review flags are not accepted as authoritative. Reconciliation matches by participant/session, not by visit label. Observed combinations absent from the draft are appended with unknown expectations. A refresh preserves reviewed expectations where the root and matching identity are retained, and resets review when observed datatypes change. There is an explicit "use observed as expected" action for cases where the protocol justifies it; it cannot detect missing planned data and must not be used to establish independent completeness in evaluation.

For each confirmed row with known expected list E_i, the missing set is M_i = E_i ∖ O_i and the unexpected set is U_i = O_i ∖ E_i. Non-imaging visits with an explicitly empty expected list remain distinct from unknown expectations. Missing expected datatypes produce coverage warnings; unexpected observed datatypes block Nipoppy export until reconciled. The current native TSV can be saved as a draft even when preflight fails.

## S2.5. Nipoppy profile and export safeguards

Nipoppy documentation defines a four-column manifest TSV, comprising participant_id, visit_id, session_id and datatype [6]. NIM exports expected rather than observed datatypes, serialized as a list, with blank imaging fields for explicit non-imaging visits. The native review columns are deliberately excluded from the profile. Local checks require a scanned root with no reported traversal errors, valid supported datatype lists, alphanumeric participant/visit/session labels under NIM's conservative policy, unique participant–visit pairs and nonempty participant–session pairs, reviewed expectations and representation of all observed sessions. Imaging expectations require an explicit session identifier; non-imaging rows use blank session identifiers. Missing expected acquisitions can remain as warnings after user acknowledgement.

These checks are a NIM-defined preflight derived from documented Nipoppy conventions, not official Nipoppy validation. Some local restrictions may be stricter than the external specification. A successful export is not proof of pipeline readiness, successful configuration, container installation or processing compatibility. Before future pipeline integration, freeze a Nipoppy version, validate with its actual API/CLI, and test the generated study structure and pipeline configuration.

The review workspace previews dataset description, participant tables and dictionaries, consolidated session and scan tables, individual modality JSON templates, the metadata master CSV and underlying XLSX table values, native manifest and Nipoppy profile. The consolidated sessions.tsv and scans.tsv are review inventories: actual BIDS session files are subject-specific and scan files are subject/session-specific [2]. The original names are retained for template continuity but export is directed to a separate review folder. Manual edits to individual JSON/TSV files undergo basic syntax or tabular shape checks and become export-only overrides; they do not imply schema validation. Existing target files are protected and source dataset files are not changed. Drafts and manual edits can contain sensitive metadata, including original participant variables and identifying scanner/institution fields; export and sharing require independent disclosure review. No automatic de-identification is claimed.

## S2.6. Prospective quantitative evaluation

The following measures complement S1. They are prespecified candidates for evaluation and are not represented as fully implemented metrics in this checkpoint. Each should be evaluated on fixed dataset scope, stable identities, versioned applicable rules, and independently confirmed expectations. Report numerator, denominator and availability status. Do not equate complete documentation with image quality, FAIR maturity or privacy compliance.

### S2.6.1. Metadata availability, correctness and conflict resolution

For an eligible recording r let F_r be the set of applicable required metadata fields under a pinned BIDS schema; define A = Σ_r |F_r|. Let P be verified-present fields, F known failed/missing or invalid fields, and U not-assessed fields. Then A = P + F + U. Define verified required-field adequacy (%) = 100 × P/A; assessed fraction (%) = 100 × (P + F)/A. If A = 0 or the applicable denominator is unknown, the ratio is not assessed. Report recommended-field indicators separately. The current local registry supplies presence candidates, not a fully validated applicable F_r.

For a fixed manually adjudicated reference set G of recording–field pairs, define candidate extraction coverage (%) = 100 × |pairs with extracted candidates| / |G|. Define candidate agreement (%) = 100 × |extracted candidates matching adjudicated values| / |pairs with candidates and reference values|. Numeric fields require prespecified units, tolerances and normalization; categorical fields use prespecified equivalence rules. Reference values must be independent of NIM's extraction. Report counts for missing, ambiguous and incorrectly inferred values separately. These measures are distinct from BIDS Validator issue counts.

Let C0 be the set of verified ambiguous baseline group–field conflicts. Let R_C be baseline conflicts whose applicable recording-specific values are subsequently independently verified and correctly represented. Conflict resolution (%) = 100 × |R_C| / |C0|. Discarding a field or excluding a recording is not resolution. A machine-readable per-field conflict and provenance ledger is a prerequisite for implementing this endpoint.

### S2.6.2. Expected-data coverage and missingness

Let E be the set of unique expected participant–session–datatype combinations derived from an independently confirmed study inventory, and O the eligible observed combinations under the same scope. The expected-data coverage (%) = 100 × |E ∩ O| / |E|. Expected-data missingness (%) = 100 × |E ∖ O| / |E|. With a fixed nonempty E, coverage plus missingness equals 100%. Unexpected combination count = |O ∖ E| only within an explicitly confirmed inventory scope; observations from visits with unknown expectations remain unclassified. Duplicates are deduplicated before counting. Non-imaging visits with E_i empty are excluded from the imaging denominator but separately counted.

For missingness stratified by datatype m, use E_m = {(p,s,m) belonging to E}, O_m analogously, and coverage_m = 100 × |E_m ∩ O_m| / |E_m|. For a known nonzero expected number of visits, visit review coverage (%) = 100 × number of confirmed reviewed unique visit rows / number of eligible planned visits. For an inventory that contains unknown expectations, report how many eligible visit rows have known expected lists rather than assigning unknowns zero. An observed-derived expectation set is circular and is not acceptable for evaluating missingness unless independently validated against the study protocol.

### S2.6.3. Worked example (synthetic, not study results)

| Participant | Visit / session | Expected | Observed |
|---|---|---|---|
| 001 | BL / BL | anat, dwi | anat, dwi |
| 001 | M12 / M12 | anat, dwi | anat |
| 002 | BL / BL | anat, func | anat, func |
| 002 | M06 / none | [] | [] |
| 003 | BL / BL | anat, pet | anat, pet |

Here |E| = 8, |E ∩ O| = 7 and |E ∖ O| = 1. Expected-data coverage is 87.5%, missingness is 12.5%, and unexpected combinations are zero. Diffusion coverage is 1/2 = 50%. The non-imaging visit is not a failed acquisition. If the M12 expectation had not been confirmed, it would not contribute to an independent expected-denominator analysis; the unknown scope would be reported separately. These values demonstrate the method only.

## S2.7. Reproducibility, verification and future components

The checkpoint includes five standard-library service tests covering exclusion of support paths, preservation of leading zeros and unknown expected lists, study inventory import and reconciliation, non-imaging serialization, sessionless behavior, scan read-only behavior, and sidecar inheritance. These passed during preparation. The native GUI and full regression suite require local Qt dependencies and have not yet been verified for this checkpoint. The HTML preview uses synthetic data and does not access or validate medical files.

Before scientific use, add fixtures for missing or duplicate participant identifiers, malformed/oversized sidecars, overlapping inheritance, schema versions, unsupported formats, inaccessible paths, mixed raw/derivative scopes, conflicting acquisition fields, sessionless layouts, unexpected datatypes, multiple recordings and privacy-sensitive text fields. Verify export round trips and compare a representative set of BIDS metadata associations with PyBIDS and actual output with the official BIDS Validator [3,9]. Record operating environment, NIM commit, BIDS schema release, library/validator versions, scanner scope, file counts and all manual overrides. Ensure the source files remain unchanged using prespecified hashes when appropriate.

Future development should prioritize (i) versioned schema requirements, (ii) exact per-record provenance/conflict evidence, (iii) correctly placed subject/session-level BIDS exports with dry-run and official post-export validation, (iv) durable scan snapshots and background indexing, (v) a study-design column mapping wizard, and (vi) a Nipoppy compatibility test suite. Neurobagel could extend the participant table/data dictionary with controlled vocabulary and value annotations [8]; this is an interoperability opportunity, not implemented semantic harmonization. Pipeline execution remains a separate future module. The scientific evaluation should freeze these methods and report only those actually implemented and independently validated.

## References

1. Gorgolewski KJ, Auer T, Calhoun VD, et al. The brain imaging data structure, a format for organizing and describing outputs of neuroimaging experiments. Scientific Data. 2016;3:160044. https://doi.org/10.1038/sdata.2016.44
2. Brain Imaging Data Structure. BIDS Specification. Common principles (inheritance); data summary files; dataset description. https://bids-specification.readthedocs.io/en/stable/common-principles.html ; https://bids-specification.readthedocs.io/en/stable/modality-agnostic-files/data-summary-files.html ; https://bids-specification.readthedocs.io/en/stable/modality-agnostic-files/dataset-description.html
3. Yarkoni T, Markiewicz CJ, de la Vega A, et al. PyBIDS: Python tools for BIDS datasets. J Open Source Softw. 2019;4(40):1294. https://doi.org/10.21105/joss.01294 ; API: https://bids-standard.github.io/pybids/generated/bids.layout.BIDSLayout.html
4. NiBabel developers. NiBabel NIfTI images and NIfTI-1 header documentation. https://nipy.org/nibabel/nifti_images.html ; https://nipy.org/nibabel/reference/nibabel.nifti1.html
5. pydicom developers. pydicom.filereader.dcmread API documentation. https://pydicom.github.io/pydicom/stable/reference/generated/pydicom.filereader.dcmread.html
6. Nipoppy developers. Creating the manifest file; the manifest file. https://nipoppy.readthedocs.io/en/latest/how_to_guides/manifest/index.html ; https://nipoppy.readthedocs.io/en/latest/explanations/manifest.html
7. Nipoppy developers. Initializing a new study starting with BIDS data. https://nipoppy.readthedocs.io/en/latest/how_to_guides/init/bids.html
8. Neurobagel developers. The Neurobagel Annotation Tool. https://neurobagel.org/user_guide/annotation_tool/
9. BIDS Validator developers. Reference implementation. https://github.com/bids-standard/bids-validator

All software versions and documentation releases should be pinned to the final experimental configuration; citations to prospective integrations do not imply those tools have already been executed.
