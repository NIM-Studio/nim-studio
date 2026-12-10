# NIM Studio v1.0.0 — Metadata and Manifest Builder specification

**Development review document — expanded multimodal revision, 8 December 2026.** Proposed coverage and acceptance criteria for approval before integration. This is a functional specification, not a claim that every reader or rule is already implemented. It complements Supplementary Methods S1 and S2.

## 1. Objective and workflow

The Metadata Builder is a multimodal neuroscience and biomedical research metadata workbench, not an MRI-only tool. It transforms a selected research dataset into a reviewable metadata inventory, editable documentation and an expected-data manifest. It supports both standalone use and dataset paths inherited from NIM Studio. One dataset selection governs Metadata templates, NIM Manifest, and Export preview. The original module header, template functionality and global visual theme are retained.

The maximum extraction scope combines all applicable fields in a pinned official BIDS schema, existing documented fields within the selected dataset, and technically supported acquisition metadata that can be read without performing image or signal analysis. Technical availability does not imply correctness or permission to export. The scan does not infer participant clinical characteristics, study groups, consent or diagnoses.

The interface identifies raw BIDS, separate BIDS derivatives, recognized Nipoppy study layouts, and non-BIDS or uncertain structures. Dataset-level metadata and derivative pipelines retain distinct scopes. The user can correct detected scope; a directory name is not proof of BIDS validity.

| Stage | Automatic action | User control |
|---|---|---|
| Select | Offer current NIM dataset; discover raw/derivative and Nipoppy scopes | Browse another root; choose a detected scope; confirm paths |
| Scan | Enumerate files, parse entities, read existing metadata and supported headers | Select scan scope, exclude paths, refresh, cancel |
| Review | Group metadata by modality, acquisition and applicability; show sources and missing or conflicting fields | Edit values, choose correct source, select optional fields and cohort information |
| Manifest | Reconcile observed recordings with existing or imported expectations | Edit visits, sessions, modalities; resolve unknown expectations and approve |
| Export | Build file-specific paths and previews; identify existing files | Select individual outputs; choose standard or custom destination; confirm reviewed writes |

## 2. Maximum automatic scan inventory

The following lists candidate sources and data classes, not guaranteed fields. Existing metadata are imported without discarding unknown keys. Header extraction is allowlisted, format-dependent and read-only; malformed, inaccessible or unsupported inputs remain explicit findings. For every retained value, record the source and scope (existing file, inherited sidecar, header, filename, imported table or manual edit). A machine-readable schema determines the obligation and expected type, unit and enumeration [1–3]. No participant-identifying header field is automatically copied to an export. A generic scanner inventories every accessible file type, even if a specialized parser is not available; unsupported data remain visible and can receive manual or imported descriptions. The goal is comprehensive inventory coverage, not an unsupported claim of universal header extraction.

| Source | Information to scan | Restrictions and review |
|---|---|---|
| Dataset architecture | Root, relative paths, extensions, file counts and sizes; participant, session, datatype, acquisition, run, task, echo, direction, tracer, recording, split, sample, space, resolution, density and processing entities; recognized companions and derivative scopes | No raw/derivative mixing. Do not equate every file with an acquisition |
| Dataset metadata | dataset_description.json, README, CHANGES, LICENSE, CITATION.cff, dataset links and pipeline provenance; declared BIDS version and type | Preserve existing contents; do not infer license, consent, version or authorship |
| Tabular metadata | Participants, samples, sessions, scans, events, channels, electrodes, optodes, ASL context, descriptions and phenotype tables; column names, data dictionaries, types, units, levels, missing values and relationships | Read existing authorized data; do not add sensitive columns by inference |
| Acquisition sidecars | Every available JSON key, inherited association, consistent field values, conflicts, source and spatial references | Keep per-file values; do not collapse variable acquisition settings into a shared template |
| NIfTI / NIfTI-MRS | Array dimensions without loading image data, voxel spacings and units, affine/orientation, stored datatype, time spacing where meaningful, intent and approved extensions; MRS-specific header extensions | No analysis, segmentation, diagnosis, or assumed units |
| DICOM | Selected modality, hardware, acquisition, sequence, timing, geometric and tracer tags; series relationships and multiframe metadata when supported | Stop before pixel data; deny direct identifiers by default, review free text and sensitive dates; vendor-private metadata may be unavailable |
| Electrophysiology and sensor headers | Format-specific acquisition settings, channel names/types/units, sample rate, measurement duration, filter/reference information if explicitly stored, sensor locations and synchronization metadata when available | Metadata only, no signal processing; some readers require companion files; no guessed references |
| Existing study files | Existing native/Nipoppy manifest, approved external CSV/TSV/XLSX inventory and authorized participant/visit records | Import only selected files/columns with explicit mapping; no discovery of unrelated clinical files |

## 3. Dataset-level template and provenance fields

Fields from the official dataset description are rendered according to the declared BIDS release and dataset type [1,4]. Existing values are prefilled. The form remains editable. Unknown values stay blank or unresolved rather than becoming fabricated required fields. All existing extra keys remain visible in an advanced view, with preservation rather than deletion as the default.

| Field / group | Entry options | Rule and output |
|---|---|---|
| Name, BIDSVersion, DatasetType, HEDVersion | Existing values; editable dataset name; version/scope dropdown; HED version(s) when relevant | Name and BIDSVersion required; preserve declared version; no silent upgrade |
| Authors, Keywords, License, DatasetDOI | List editor, controlled license selection or custom text, DOI/URI entry | Existing values prefilled; authorship/license not inferred from directory or institution |
| Acknowledgements, HowToAcknowledge, Funding, EthicsApprovals, ReferencesAndLinks | Free text, lists, grant/protocol identifiers and references | User supplies verified information |
| GeneratedBy | Repeatable pipeline/process name, version, description, code URL, container type/tag/URI, manual adjustment entry | Required for derivative datasets; preserve existing full chain, do not claim NIM generated data it only documented |
| SourceDatasets | Repeatable source URL/DOI/version | Existing provenance or user-confirmed source |
| DatasetLinks | Named alias-to-location mapping; select source dataset root or enter URI | Resolve external BIDS URI references; verify aliases and scope |
| README, CHANGES, LICENSE, CITATION.cff | Existing document preview; editable template when selected | README required by current BIDS; other documents vary by applicability; no invented license or citations |
| Derivative Description, Sources, SpatialReference, desc labels | Import existing sidecar, show source mapping candidates, select confirmed source/reference, edit processing descriptions | Do not infer direct source relationships or template space from image similarity; apply derivative rules [5] |

For selected derivatives, read space, desc, source associations and coordinate metadata separately from raw metadata. Show direct source BIDS URIs, DatasetLinks, confirmed reference spaces, pipeline names and versions, and missing provenance. RawSources is deprecated; preserve legacy values for review rather than silently rewriting them. Descriptions.tsv and its dictionary represent unique processing labels at the selected scope. Applicable source metadata must only be propagated when still valid after processing.

## 4. Cohort, participant and study-design information

### 4.1 Optional cohort inclusion

Add a collapsed “Cohort and participant information” section with one dropdown:

- Do not add cohort variables (default for new datasets).
- Use existing cohort variables.
- Define/import cohort variables.

No new clinical fields are collected automatically from imaging headers. Existing authorized variables can be reviewed and preserved even when new cohort entry is disabled; excluding a field from a proposed export is not authorization to delete source data. The user sees the effect on both the TSV and the corresponding data dictionary.

A second selector chooses which variable families to include. Each selected variable has a name, description, data type, units or category levels, optional limits and controlled-vocabulary URI, and a choice of manual entry or table import. Cohort membership is assigned only from an approved source or explicit researcher entry. Cohort labels and definitions are user-defined, not predefined diagnoses. A participant can belong to distinct classifications (study arm, baseline diagnostic group, recruitment site), represented by separate columns rather than one ambiguous group label.

| Variable family | Example entry options | Default placement and control |
|---|---|---|
| Cohort / study arm | group, cohort, study_arm, treatment allocation; coded levels and descriptions | Optional participant columns if stable; dropdown per participant; import or manual assignment |
| Demographics | Age at defined visit/timepoint, sex as recorded, handedness; species, strain, strain identifier when applicable | Existing BIDS-aligned or documented custom columns; no inference; designate reference time and units |
| Recruitment and site | Recruitment site, acquisition site, recruitment cohort, country or study center codes | Participant-level only if stable; visit-specific site in session or phenotype data; location precision minimized |
| Clinical characterization | Diagnosis, disease stage, subtype, symptom scale, disease duration, medication status, comorbidity | Explicit opt-in; controlled researcher-defined categories; visit-specific measures in phenotype tables; no diagnosis from imaging |
| Longitudinal study design | Visit names, explicit visit–session mapping, scheduled interval, imaging/non-imaging visits, missing planned modalities | Study inventory / native manifest; visit-specific details in appropriate table |
| Experimental design | Randomization group, intervention arm, condition, task, assessment schedule | Stable group in participants; repeated conditions in sessions, events or phenotype tables as applicable |
| Clinical and behavioral assessments | Instrument, version, test/score, unit, reference range, assessment date or relative timing | Separate phenotype TSV/dictionary for substantial or repeated assessments; avoid unnecessary precise dates |
| Research inclusion / QC | Eligibility, inclusion status, exclusion reason, independently documented acquisition QC or study disposition | Optional NIM or study-review table; no automatic exclusion based on missing metadata |
| Samples / specimens | Sample ID, source participant, sample type, species/tissue and approved specimen descriptors | samples.tsv and dictionary when sample entities are present; conditional schema rules |
| Custom research variables | Any additional authorized scalar/category/ordinal variable, with definition and source | User selects scope and exact output; distinguish NIM custom fields from standardized BIDS fields |

Example of manually configured cohort definitions: group = HC (healthy control) or FTD (frontotemporal dementia), and site = SiteA or SiteB. The user chooses labels, descriptions and permitted levels. These are illustrative values only; no disease or group assignments are inferred. Longitudinal diagnoses or assessments are not flattened into a participant-level field without an explicit defined baseline rule.

### 4.2 Participant editor and data dictionary

The participant editor retains identifier strings verbatim, including leading zeros. Participant_id is the row key of participants.tsv and uses BIDS sub- labels. Stable observations are stored once per participant; repeated observations use explicit visit/session keys in suitable tables. The importer provides a column-mapping preview and duplicate/missing-key check, supports only explicit joins, and reports unmatched rows without silently dropping or merging them.

The editor shows inclusion selectors for existing columns, plus Add variable. The user can define numeric, integer, categorical, ordinal or string values; set/dropdown levels; Description, LongName, Format, Units, Levels, TermURL, and optional Minimum/Maximum as applicable. A measurement instrument can be documented in the relevant phenotype sidecar. Missing values use the appropriate BIDS representation (e.g. n/a); unknown is not a categorical member unless the study defines it. The data dictionary stays synchronized with the selected columns [2,3,6].

### 4.3 Sensitive information and export restrictions

No automatically selected DICOM patient names, birth dates, raw patient identifiers, contact details or institutional free-text metadata should be included merely because a header contains them. Cohort labels, rare diagnosis, age, genetics and combined covariates may be sensitive even after pseudonymization. The user controls optional collection and export separately; preview shows selected sensitive columns and requires explicit confirmation. NIM uses only local processing for this workflow and does not claim anonymization, disclosure clearance or regulatory compliance. Access policy and consent/legal basis are documented only from supplied authorized information, not inferred.

## 5. Modality-specific metadata engine

The schema engine is the authoritative source of applicable fields, types, units, enum values, required/recommended/optional/conditional/deprecated status and valid filename/table relationships [1,7]. It evaluates the selected BIDS release, dataset type, datatype, suffix, entities and relevant metadata context; schema rules that cannot be evaluated are explicitly not assessed. A separate extractor registry maps supported source formats to candidate values. The former determines what is needed; the latter determines what is technically available.

The table describes the maximum target acquisition families. It is not a fixed exhaustive replacement for the BIDS schema or a promise that every field is recoverable from every header. Every detected modality gets a metadata panel; unsupported formats or fields remain visible with a precise missing or manual-review status.

| Modality / datatype | Metadata and companion information to scan or generate | Header / documentation source and unavailable information |
|---|---|---|
| Anatomical MRI (anat) | Sequence and contrast, TE/TR/TI, flip angle, scanner/model, field strength, acquisition type, voxel geometry; qMRI entities and acquisition-specific values | DICOM, NIfTI and JSON; usually no full sequence protocol in NIfTI; vendor tags vary |
| Functional MRI (func) | TaskName, timing representation, TR or VolumeTiming, slice timing, echo, phase encoding/readout, acquisition parameters, events and physiological companions | DICOM, NIfTI, JSON, events; task meaning, instructions and complete slice timing often require documentation |
| Diffusion MRI (dwi) | Gradient directions, b-values, bvec/bval companions, direction and readout, echo timing, acquisition/gradient information | DICOM gradients where recoverable; actual bval/bvec and JSON; cannot reconstruct missing gradients from ordinary NIfTI |
| Field maps (fmap) | Type, echo time(s), units, phase encoding, field identifiers, intended acquisitions and mappings | DICOM, JSON and reviewed relationships; never guess IntendedFor from proximity alone |
| Perfusion / ASL (perf) | Labeling scheme, post-labeling delay, M0 type, timing, suppression and ASL context/volume types | DICOM, JSON, acquisition logs and aslcontext.tsv; manual protocol when unavailable |
| PET (pet) | Tracer name/radionuclide, injected activity and units, time zero, injection/scan start, frame timing, decay/reconstruction/corrections, blood sampling data when supplied | PET DICOM, JSON, injection logs, blood TSV; frame arrays and time reference require explicit verification; no invented tracer dose |
| MR spectroscopy (mrs) | Resonant nucleus, spectrometer frequency, spectral width, echo time, sequence, dwell/encoding dimensions, transients, voxel placement and spectroscopy references | NIfTI-MRS JSON extension, DICOM and supported vendor metadata; verify spectral units and multi-nucleus arrays [8] |
| EEG (eeg) | Sampling rate, reference, power line frequency, filters, channel count/types/units, duration, events, optional electrodes and coordinates | EDF/BDF/BrainVision/EEGLAB and JSON; reference, task, filters may not be stored; do not guess mains or reference |
| MEG (meg) | Sampling, sensor/channel information, filters, head position/digitization, recording and coordinate-system metadata, events | FIF and supported vendor headers/companions; headshape and device-specific values need documented source |
| Intracranial EEG (ieeg) | Sampling, reference, channels, electrodes, coordinate system, placement, filters and events | Supported electrophysiology files, electrodes/coordsystem tables, JSON; surgical placement/clinical context needs supplied annotation |
| EMG (emg) | Sampling, signal channels/types, sensor configuration, filters, placement, synchronized recording references | Supported electrophysiology/device exports, JSON, protocol; explicit clock alignment, no signal analysis |
| NIRS (nirs) | Wavelengths, source/detector optodes, measurement links, channel information, sampling, coordinates, acquisition type | SNIRF/HDF5 metadata, optodes/channels/coordsystem tables, JSON; device and geometric definitions require review |
| Microscopy (micr) | Sample link, modality/contrast, physical pixel size, axes, channel information, optical settings, objective/magnification and staining where documented | Supported TIFF/OME and metadata sidecars; sample preparation, staining and optical context often require manual input |
| Motion (motion) | Recording/tracking system, sampling, tracked objects, channel labels, coordinate system, units, timing and synchronization | Supported motion file metadata, TSV/JSON and device descriptions; track/coordinate interpretation requires protocol |
| Physiological data | SamplingFrequency, StartTime, Columns, signal units, sensor and recording relationships; ECG, respiration, pulse/PPG, EDA/GSR, blood pressure, temperature and capnography when available | Compressed TSV plus JSON, device headers and clock metadata; no assumption of synchronization or timing |
| Eye tracking / pupillometry | Recorded eye, gaze/pupil channels, measurement units, sampling frequency, start time, device, calibration, screen geometry and viewing distance where applicable | BIDS physio eye-tracking representation [12]; device logs, exports and manual calibration/protocol documentation |
| Stimulus recordings and event logs | Event onset/duration, stimulus identity, trial parameters, trigger codes, timebase and continuous stimulus channels where applicable | BIDS events or supported stimulus recordings when applicable; protocol and synchronized log files; timing source must be explicit |
| Behavioral / phenotypic | Events onset/duration, trial type, task variables, responses, instruments, scores, units, levels, assessment provenance | Existing events, beh and phenotype TSV/JSON; manual study definitions and authorized imports |
| Genetic descriptors | Study/project descriptors and permitted references to associated genetic data when supplied | Existing BIDS genetic descriptor metadata; no automatic genetic variant interpretation or genotype extraction |

### 5.1 Format support and extraction depth

Use NiBabel for NIfTI geometry and approved header extensions, pydicom for DICOM before pixel data, PyBIDS or an equivalent verified resolver for BIDS inheritance, and optional format-specific readers for electrophysiology, SNIRF/HDF5 and microscopy [1,7–10]. Reader availability is shown explicitly per format; missing libraries or unsupported vendor files do not become false passes. Metadata scans never run preprocessing, signal analysis, DICOM conversion or segmentation. Optional library support is verified with representative fixtures before the interface claims a format is supported.

### 5.2 All neuroscience and biomedical data: additional acquisition and intervention families

NIM must support broad research data inventory, editable templates and manual/imported metadata even when BIDS does not define a standalone datatype. The following is an explicit minimum target catalogue of families, expandable by user-defined types. Each family has a coverage status: official BIDS rule where applicable, extension proposal (version/commit noted), external standard referenced, or NIM-defined documentation. The availability of a standard is independent of whether a reader or exporter has passed implementation tests. BIDS 1.11.2 includes eye tracking as physiological data [12]; NIBS BEP037 is still an extension proposal [13]. Do not create a fictitious official BIDS tDCS or TMS folder. Use documented BIDS events and recording metadata when applicable, plus separate NIM documentation for protocol-specific fields not covered by the released schema. External standards such as NWB for neurophysiology and ISA for assay metadata inform compatible field definitions [14–15]; no certified NWB/ISA exporter is implied.

| Data family / examples | Metadata to scan where available and provide as editable fields | Primary sources / manual information |
|---|---|---|
| Transcranial direct current stimulation (tDCS, HD-tDCS) | Stimulation method and condition (active/sham); device/model, current and units, polarity, electrode labels/material/dimensions, montage, target/reference location and coordinate reference, duration, ramp, sessions and relation to recordings | Device exports, protocol, montage files, session/event logs; planned versus delivered parameters explicitly separate; manual protocol entry; BEP037 reference |
| Alternating/random-noise electrical stimulation (tACS, tRNS, other tES) | Waveform, amplitude and definition (peak/peak-to-peak/RMS), frequency or frequency band, phase, montage, timing and condition | Device logs, protocol; explicit waveform conventions and target; BEP037 reference |
| Transcranial magnetic stimulation (TMS, rTMS, TBS, paired pulse) | Coil/device, stimulation target, orientation/coordinate system, pulse pattern, frequency, intensity and reference, motor threshold definition if relevant, train/intertrain and session timing, condition | Stimulator and neuronavigation exports, pulse triggers, protocol; BEP037 reference; EEG/EMG companions use applicable BIDS rules |
| Other stimulation / neuromodulation | DBS, intracranial electrical stimulation, vagus nerve stimulation, peripheral nerve stimulation, functional electrical stimulation, focused ultrasound, photobiomodulation; device, target, contact or transducer, waveform, documented exposure parameters, timing, condition and associated recording | Device logs, clinical/research protocol and approved implant documentation; iEEG events when applicable; otherwise NIM-specific |
| Pharmacological and other interventions | Drug or intervention name, coded arm, dose/unit/route, administration timing, washout, treatment schedule, adherence, pre/post assessment links | Study protocol, dispensation or administration records, event logs and authorized clinical table; no inferred assignment or dosing |
| Neurofeedback, rehabilitation and cognitive training | Protocol, feedback modality, target, task/session schedule, device, intervention arm, planned and observed completion | Study logs, platform exports, manual protocol; link to EEG/fMRI/behavioral recordings |
| CT, SPECT, ultrasound and other non-MR imaging | Acquisition geometry, device/model, reconstruction, contrast/radiotracer and timing if applicable, spatial units, protocol and series identifiers | DICOM or supported format headers, JSON, acquisition logs; generic NIM inventory unless the selected BIDS schema defines exact representation |
| Retinal, ophthalmic and other clinical imaging | OCT/fundus, visual field measurements, laterality, device, protocol, sampling and calibration parameters, image geometry | DICOM, TIFF, OCT/vendor exports and examination reports; microscopy rules only where applicable |
| Cellular neurophysiology | Extracellular/intracellular recordings, patch clamp, multi-electrode arrays, depth/local field potentials, unit identifiers, probe geometry, sampling, acquisition and stimulus timing | NWB/HDF5 metadata, vendor headers, experimental notes; no spike sorting or waveform analysis |
| Optical neurophysiology | Calcium imaging, fiber photometry, voltage imaging, optogenetics; indicator/opsin, excitation/emission settings, optical path, frame rate, synchronization and stimulus timing | NWB, OME/TIFF, HDF5 or device metadata; assay and preparation details documented manually |
| Wearables and ambulatory monitoring | Actigraphy, sleep monitoring, gait, accelerometer, gyroscope, ambulatory ECG, device placement, sampling, axes/units, recording intervals, timezone and clock | Device exports, EDF, CSV/JSON; BIDS physiology/motion where applicable, otherwise generic inventory |
| Sleep and polysomnography | EEG/EOG/EMG/ECG/respiration channels, sensor positions, recording intervals, scoring system/version and supplied sleep annotations | EDF and tabular annotations; BIDS recording rules where applicable; no automated sleep staging |
| Biomechanics and movement | Force plates, joint kinematics, inertial sensors, motion capture; coordinate frames, tracked objects, calibration, sampling, units and synchrony | Motion data and device/force exports, protocol; BIDS motion/physio where applicable |
| Audio, video and naturalistic recordings | Media format, codec, frame/sample rate, duration, stimulus versus acquired recording, timebase, annotations and consent restrictions | File container metadata, timing logs and approved annotations; no automatic transcription or facial recognition |
| Digital phenotyping and remote assessments | EMA, ePRO, smartphone tasks, remote cognitive tests, app version, collection schedule, timezone, variable units, missingness and device type | Authorized platform exports / CSV/JSON and questionnaire definition; no extraction of private messages or location history by default |
| Clinical and neuropsychological assessment | Structured diagnosis or history, cognitive tests, self-report, clinician ratings, scale version, scoring range, visit, language, instrument provenance and missingness | Authorized CRF/REDCap/clinical extracts or manual data dictionary; BIDS phenotype/participants/session tables where applicable |
| Biospecimens and biobanking | Blood, CSF, tissue, saliva, cell cultures, organoids; coded source/aliquot IDs, sample type, collection relative time, preparation, preservation/storage, batch and assay links | Authorized sample inventory, lab sheets, instrument manifests; apply BIDS sample rules where relevant; otherwise NIM sample inventory |
| Genetics and genomics | Gene panels, genotyping, WGS/WES, sequencing platform, assay/library, reference assembly, read layout, coverage metadata where documented, sample links | Authorized VCF/BAM/CRAM/FASTQ metadata, sample sheets and manifests; no individual variant interpretation or raw genotype export by default |
| Transcriptomics and epigenomics | Bulk/single-cell/spatial RNA-seq, methylation, ATAC-seq, cell/tissue source, library preparation, platform, batch, reference and sample links | Sample sheets, study/assay manifests, HDF5 or matrix attributes; no recomputation of gene expression or sensitive label inference |
| Proteomics, metabolomics and other biomarkers | Assay type, analyte panel, specimen, instrument, units, detection limits, calibration, extraction protocol, batch and QC references | Instrument manifests, lab tables, assay dictionaries and protocol; ISA-style study/assay mapping |
| Histology, pathology and spatial biology | Stains, section/slide/sample IDs, anatomical region, preparation, section thickness, magnification, image axes and spatial reference | Microscopy/OME attributes, slide and laboratory records, manual annotations; no automated diagnosis or histological segmentation |
| Animal and preclinical studies | Species/strain, coded animal ID, sex/age, experimental group, model, intervention, anesthesia, housing or preparation metadata where documented | Existing participant/sample records, protocol and acquisition logs; species and strain not inferred |
| Environmental and exposure data | Study-defined environment, exposure category, instrument, units, observation intervals, experimental context | Approved environmental sensor tables and protocol; no precise personal geolocation export by default |
| Other / custom research data | Arbitrary family name, data dictionary, source format, parent object, measurement context, units, allowed values and resource references | Generic file inventory, structured import, user-defined reusable template; requires explicit user classification |

The stimulation templates describe records of research procedures, not recommendations for administering stimulation or medication. Values are transcribed from supplied protocols and device logs, with separate planned and observed measurements. No safety-limit validation or clinical recommendation is provided.

### 5.3 Unified metadata model and user entry controls

All families share the same dataset scan and metadata editor. Automatically detected families appear as suggested sections; a searchable multi-select allows users to add a family that has no detectable files yet or select Other / custom. Optional categories appear only when selected. The editor supports manual dropdowns, numeric/unit fields, dates or relative times, controlled-vocabulary labels, bulk edits, table import with preview and column matching, and reusable templates.

| Metadata scope | Link and examples |
|---|---|
| Study and cohort | Study ID; group definitions, arms, protocol, governance |
| Participant or animal | Coded participant ID, stable characteristics |
| Visit and session | Explicit visit ID / session ID mapping, longitudinal assessments, treatment and timepoint |
| Acquisition and recording | Recording ID, modality/data family, run, file references, device, timebase, header-derived attributes |
| Intervention and event | Intervention ID, planned/observed parameters, condition, relative onset/duration, linked visit and recordings |
| Biospecimen and assay | Sample/aliquot ID, participant link, assay ID, batch, instrument, technical replicate and file references |
| Derivative | Processing pipeline, software/version, inputs and outputs, provenance |

Recordings, interventions, assessments and assays can have multiple rows per participant or visit. Do not treat an intervention as a recording modality or insert it into Nipoppy's datatype array. TMS-EEG and tDCS-fMRI can therefore have separate stimulation metadata linked to their recordings without duplicating subjects or falsely representing an intervention as an imaging acquisition. For non-BIDS families, NIM-native outputs include recordings.tsv, interventions.tsv, assessments.tsv, specimens.tsv and assays.tsv with matching JSON data dictionaries, and explicit IDs linking them. These are proposed NIM-managed review files, outside the BIDS root by default; only selected, relevant files are written. Raw files are never converted or moved by the metadata editor.

Metadata extraction is extensible through format adapters with declared versions, fields, test fixtures and limitations. The baseline includes directory and file properties, existing JSON/TSV/CSV/XLSX and supported structured/header readers. Generic inventory remains available for arbitrary file extensions and unsupported proprietary formats. A manual template or imported manifest is always available as a fallback. Every field carries provenance, units where appropriate, review status and standard designation. A field without an available reader or source is not auto-filled or quietly omitted from a required schema check.

## 6. Review, validation and source hierarchy

The modality metadata table shows recording/scope, field, requirement level, value, units, source and review state. Existing associated documentation has precedence over header and filename candidates, but contradictory values are explicitly displayed rather than silently overwritten. A more-specific sidecar can override a general sidecar according to BIDS inheritance rules [3]. When values differ across recordings, retain the per-record values; shared templates are only appropriate when values apply to the entire target scope.

| Review state | Meaning and control |
|---|---|
| Existing / inherited | Display exact source file and scope; user can retain or correct |
| Header extracted | Show reader, original value and unit; normalize only using documented conversion; user confirms candidates where needed |
| Filename inferred | Show entity evidence; do not invent experimental meaning or participant characteristics |
| Imported / manual | Show authorized input or manual source; explicit edit and confirmation |
| Missing / invalid | Applicable field unavailable or fails type/unit/conditional check; show correction or alternatives |
| Conflict | Multiple inconsistent candidates; choose verified value or retain unresolved status |
| Not assessed / not applicable | Unsupported/incomplete scan or rule not applicable; do not count as zero or failure by default |

Reference BIDS validation and applicability checks are separate from mere field presence. The existing official BIDS Validator integration in NIM Data Management should be applied to the actual dataset after changes, not simulated from the virtual proposal. Record schema version, reader versions, scope, scan timestamp and unresolved items. No composite score is claimed; S1 and S2 define separate scientific estimands.

## 7. Manifest and study interoperability

The NIM manifest contains participant_id, visit_id, session_id, expected_datatypes, observed_datatypes and reviewed status. Auto-discover an existing Nipoppy study when the selected root or parent contains the initialized study structure and its bids directory matches the curated root. Import the existing manifest as a candidate expectation inventory; do not trust previously exported observations without refreshing the actual scan. For a non-Nipoppy dataset, import a study inventory or manually enter expected visits and modalities. Blank means unknown; [] means explicitly no expected imaging.

Show live counts of participants, visits, reviewed expectations, expected and observed participant–session–datatype combinations, missing and unexpected combinations, and coverage with denominators. Count only raw eligible recordings for acquisition availability, not derivative files or supporting metadata. If expected data are copied from observations, label the source and do not treat them as independent missingness evidence. Non-imaging visits remain valid study visits. Sessionless BIDS stays sessionless until an explicit reviewed mapping is available.

Nipoppy consumes a four-column manifest.tsv at the initialized study root, with participant_id, visit_id, session_id and datatype. Export confirmed expected datatypes, preserve identifiers and distinguish non-imaging visits. Validate the selected study scope and manifest using local rules and the installed Nipoppy API when supported and available, reporting which check actually ran [11]. No pipeline execution controls are included in Metadata Builder. Cohort membership and optional clinical variables do not enter the four-column Nipoppy manifest; they remain in their corresponding data tables.

## 8. Selectable exports and default routing

All available files can be previewed; each output has a checkbox independent of its preview. Group selectors are conveniences, not compulsory exports. Default destinations follow the confirmed dataset architecture. Optional outputs, sensitive fields and unresolved generated templates are not selected automatically. A custom export directory preserves relative paths and includes a destination plan. Existing files are compared before replacement; preview explicitly indicates the proposed differences, and the user confirms an update. No silent overwrite, bulk deletion, or modification of source recordings.

| Export material | Standard location | Choice / safeguards |
|---|---|---|
| dataset_description.json, README and selected documentation | Selected actual raw or derivative dataset root | Individual output selection; preserve existing metadata and type/version |
| participants.tsv / participants.json | BIDS root | Include selected authorized columns; dictionary matches contents |
| samples.tsv / samples.json | BIDS root, if applicable | Required when sample entities are used; otherwise optional |
| sub-ID_sessions.tsv and dictionary | Participant directory; dictionary location resolved by applicable rules | Only actual documented sessions; custom columns selected |
| sub-ID[_ses-ID]_scans.tsv / .json | Participant or participant/session directory | Relative recording filenames; optional acquisition time only if authorized |
| Modality sidecars, events/channels/electrodes/optodes/coordsystem/ASL context files | Corresponding recording scope according to BIDS and inheritance rules | Exact path and contents reviewed; no generated recording-specific facts without evidence |
| Phenotype TSV / JSON | phenotype/ at dataset root when applicable | User-selected assessments and variables, explicit cohort/visit scope |
| descriptions.tsv / .json | Derivative root, participant or session scope | Unique desc labels and user-confirmed processing definitions |
| Nipoppy manifest.tsv | Initialized Nipoppy study root next to bids/ | Select separately; local preflight and matched study; confirm replacing existing manifest |
| Selected NIM-native recordings, interventions, assessments, specimens and assays TSV/JSON tables | NIM review folder outside BIDS root | Explicit object IDs, metadata dictionaries and individually selected outputs; not official BIDS files |
| NIM native manifest, metadata master CSV/XLSX, consolidated review tables, reports and generic templates | NIM review folder outside BIDS root by default | NIM-specific location, not a BIDS requirement; editable custom folder |
| Custom export package | User-selected folder | Preserve relative hierarchy, show original intended target and file status |

When a selected raw dataset is not a confirmed BIDS root, a derivative scope cannot be resolved, or a proposed sidecar is ambiguous, export to a separate review folder rather than placing an unverified output into the data tree. All planned destinations are calculated from the actual selected root, not guessed from a file label alone.

## 9. Acceptance criteria before integration

| Test | Acceptance criterion |
|---|---|
| Dataset detection and handoff | Raw, derivative and initialized Nipoppy scopes distinguish correctly; manual Browse and current-NIM path work |
| Metadata coverage | Applicable schema rules generated for all standard modality families; unavailable adapters explicitly reported; conditional rule fixtures pass |
| Broader multimodal catalogue | All additional acquisition, assay and intervention families can be selected and manually documented; generic inventory retains unknown formats; tDCS/TMS records link to EEG/MRI without fake BIDS datatype; extension and NIM-native statuses visible |
| Extraction fidelity | Sidecar inheritance, header units, conflicts, duplicate IDs and unsupported files tested; no invented fields or image processing |
| Cohort control | Default new cohort fields disabled; existing values preserved; define/import modes and per-column selection work; custom dictionaries round-trip |
| Manifest | Import existing Nipoppy/study inventory; preserve leading zeros, non-imaging visits and unknown/expected vs observed status; derivative files excluded |
| Export | Exact standard paths or custom mirror; each output selectable; existing-file differences reviewed; no unconfirmed overwrite or source data modification |
| GUI and documentation | Native light/dark theme intact; only relevant modality and cohort sections shown; dynamic previews and metrics; S2 updated to reflect tested actual implementation |

The approved development patch should include the schema and source adapters, the UI changes, focused tests and updated supplementary methodology. The hard-coded current field registry and limited header support must not be presented as complete BIDS coverage.

## References

1. Brain Imaging Data Structure. BIDS Specification v1.11.2. https://bids-specification.readthedocs.io/en/v1.11.2/
2. BIDS data summary files. https://bids-specification.readthedocs.io/en/v1.11.2/modality-agnostic-files/data-summary-files.html
3. BIDS common principles, tabular dictionaries and inheritance. https://bids-specification.readthedocs.io/en/v1.11.2/common-principles.html
4. BIDS dataset description. https://bids-specification.readthedocs.io/en/v1.11.2/modality-agnostic-files/dataset-description.html
5. BIDS Derivatives, common data types and metadata. https://bids-specification.readthedocs.io/en/v1.11.2/derivatives/common-data-types.html
6. BIDS phenotypic and assessment data. https://bids-specification.readthedocs.io/en/v1.11.2/modality-agnostic-files/phenotypic-and-assessment-data.html
7. BIDS Schema Tools, schema description and rules. https://bidsschematools.readthedocs.io/en/latest/description.html
8. NIfTI-MRS header extension specification. https://wtclarke.github.io/mrs_nifti_standard/metadata.html
9. NiBabel, working with NIfTI images. https://nipy.org/nibabel/nifti_images.html
10. pydicom, dcmread API. https://pydicom.github.io/pydicom/stable/reference/generated/pydicom.filereader.dcmread.html ; Yarkoni T, et al. PyBIDS: Python tools for BIDS datasets. J Open Source Softw. 2019;4(40):1294. https://doi.org/10.21105/joss.01294
11. Nipoppy study specification and manifest creation guide. https://nipoppy.readthedocs.io/en/latest/explanations/study_spec.html ; https://nipoppy.readthedocs.io/en/latest/how_to_guides/manifest/index.html

12. BIDS physiological recordings, including eye tracking. https://bids-specification.readthedocs.io/en/stable/modality-specific-files/physiological-recordings.html
13. BIDS Extension Proposal 037: non-invasive brain stimulation (NIBS), draft development and status. https://github.com/bids-standard/bids-specification/issues/1110 ; https://github.com/nigelrogasch/nibs-bids/tree/master/specification
14. Neurodata Without Borders, neurophysiology data standard. https://nwb.org/
15. ISA Model and Serialization Specifications, Investigation–Study–Assay model. https://isa-specs.readthedocs.io/en/stable/isamodel.html
