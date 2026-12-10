# Supplementary Methods S1. Evaluation of dataset curation and governance readiness with NIM Studio

**Manuscript working draft — 8 December 2026.**
This document defines the prospective evaluation protocol and mathematical estimands for the NIM Studio v1.0.0 study. It must be frozen with the experimental software commit, validated tool releases and study protocol before analysis. It is not a report of empirical results. Some endpoints below are designated prospective because their full implementation or external validation remains outstanding.

## S1.1. Objective and rationale

The objective is to determine whether NIM Studio improves the organization, metadata adequacy, standard conformity, expected data availability and documented stewardship of heterogeneous multimodal neuroimaging datasets while preserving the underlying research data. The Brain Imaging Data Structure (BIDS) provides a community-defined representation of neuroimaging datasets and associated metadata [1,2]. The FAIR principles provide complementary targets for discovery, access, interoperability and reuse [3,4]. Privacy screening and governance evidence document operational safeguards relevant to the General Data Protection Regulation (GDPR) [5,6], but are neither legal certification nor proof of anonymization. These constructs are distinct: BIDS validity is not equivalent to FAIRness, GDPR compliance or image quality.

We therefore define a multidimensional, evidence-based evaluation rather than a weighted global score. The proposed endpoints quantify change in explicitly defined conditions and preserve uncertainty. No arbitrary rewards are assigned for additional modalities, optional sessions or unattested metadata. A single-modality cross-sectional dataset is not intrinsically lower quality than a longitudinal multimodal dataset.

## S1.2. Evaluation design and units of analysis

A paired before–after design is proposed. Each dataset d is assessed before curation (t=0) and following the reviewed transfer and metadata curation (t=1). The input inventory is preserved; the output is assessed independently after the operation. Virtual proposals are not observed post-curation datasets. Report sample selection, study/site, modality mix, raw/derivative status, number of participants, imaging sessions, files, bytes and the presence of an independently confirmed expectation inventory. Use public, synthetic or appropriately authorized data. No personal information is included in public reports.

Four units of analysis are distinguished:

1. Dataset-level conditions (e.g., required dataset description).
2. Applicable rule–object instances (e.g., one required field for one recording).
3. Recording objects with their associated companion files, distinguished from individual physical files.
4. Expected unique participant–session–datatype combinations, following the Nipoppy manifest concept [7]. A more granular expected recording inventory is needed to quantify within-modality completeness.

For a cross-root comparison, create an explicit source-to-output crosswalk containing a stable recording identifier, original identity, reviewed target identity, modality and disposition (transferred, excluded, duplicate, deferred for conversion, failed). Files that disappear, change scope or are not reassessed are not counted as fixed. For compatible same-format transfers, verify content identity by hashing before and after when this is feasible. A converted recording requires a separate conversion-specific validation protocol, outside the lightweight organization workflow.

Record the software commit, BIDS Validator release and schema/configuration, operating environment, date, assessment scope, supported formats, skipped checks, and any manually reviewed mapping. Use the same applicable rule set at both time points. Changes in rules, eligibility, expected inventory, or validator configuration must be declared; report non-comparable results separately.

## S1.3. Outcome definitions

Let P, F, U and X denote counts of satisfied, failed, not assessed and not applicable rule instances, respectively. A=P+F+U is the applicable denominator. For ratios below, a zero or unknown denominator is reported as not assessed, not 0% or 100%; report the numerator and denominator alongside any percentage.

### S1.3.1. Primary endpoint: verified defect resolution

For each dataset, define the baseline set of actionable defect identities D0. An identity comprises the versioned rule, stable object or dataset scope, and applicable condition. Define R as the subset of D0 that is successfully reassessed under the same rule and observed to be satisfied post-curation. Define U0 as baseline defects that cannot be reliably reassessed (e.g., omitted object, changed scope or unknown rule equivalence), and D1 as post-curation defect identities.

**Verified defect resolution (%) = 100 × |R| / |D0|.**

The denominator includes all baseline defects, including unverified ones. A missing source object is never assumed corrected. This is a conservative intention-to-curate metric. Report separately:

- verified resolved baseline defects |R|;
- persistent baseline defects under comparable assessment;
- baseline defects with unverified status |U0|;
- newly introduced defects Nnew = |D1 ∖ D0| under a matched identity set;
- unresolved baseline fraction = 100 × (|D0| − |R|) / |D0|;
- net change in defect counts ΔD = |D1| − |D0|, and relative reduction 100 × (|D0| − |D1|) / |D0|, only for comparable scope.

A negative relative reduction denotes worsening. No baseline defects implies resolution percentage is undefined; report the count of new defects instead. Where duplicates of the same rule–object instance are present, deduplicate for resolution analysis, retain original issue-record counts for audit, and record the identity rule. Primary analysis must stratify by framework and severity; do not pool distinct constructs into a single scientific endpoint without preregistered justification. In particular, a warning and a confirmed specification violation are not equivalent.

Implementation status: current same-root refresh supports conservative resolution, new, persistent and unverified classifications. Cross-root identity matching and curated transfer cohort analysis are prospective, requiring the crosswalk and additional verification. Current UI's all-findings comparison is descriptive and includes manual-review records; paper analyses should restrict D0 to prespecified actionable defect categories.

### S1.3.2. BIDS conformity

Run the reference BIDS Validator [2,8] on actual eligible BIDS roots. The validator reports structured issue records (severity, rule/code, location and where available affected paths). A completed invocation with zero reported errors is reported as such, conditional on the validator configuration; incomplete, unsupported or failed execution is not a successful validation. Raw heterogeneous roots that are not BIDS datasets cannot meaningfully be assigned a BIDS compliance percentage. For such roots use common structural indicators and separately document attainment of BIDS validation on the output.

For time point t, E_t and W_t are counts of reference error and warning records. Report E0, E1, W0, W1 separately and, if same validator and comparable BIDS root, derive ΔE=E1−E0 and ΔW=W1−W0. For files in the NIM inventory I_t, let L_t be the distinct locations and affected paths attributed to errors; report A_t=|L_t ∩ I_t|. With a validated explicit eligible-file denominator, an optional diagnostic error-free proportion is 100×(N_t−A_t)/N_t. It is not a BIDS compliance score and does not account for global errors; the current implementation reports the attributed count only.

Additional prospective schema-aware outcomes:
- Naming conformity = 100 × conforming eligible path instances / assessed eligible path instances.
- Required metadata completeness = 100 × satisfied applicable required field instances / applicable required field instances, incorporating the BIDS inheritance principle.
- Required companion coverage = 100 × available required companion instances / applicable companion instances.

Use the exact schema version, datatype-conditional requirements and inheritance rules, rather than filename heuristics. These three indicators are not yet claimed as validated implementations in this checkpoint.

### S1.3.3. Expected dataset availability and retention

Let M be the confirmed expected inventory of unique (participant, imaging session, datatype) tuples derived from a Nipoppy-style manifest [7], and O_t the observed set in the selected BIDS root. The preferred availability endpoint is

C_t = 100 × |M ∩ O_t| / |M|.

The absolute change is ΔC=C1−C0 percentage points (pp); report counts |M∩O_t|, |M∖O_t| and |O_t∖M|. A manifest row for a non-imaging visit is not a missing imaging recording. Do not infer M from the same observed inventory under evaluation; observed drafts must be separately reviewed and confirmed. No manifest means this endpoint is unassessed. BIDS filename/directory evidence supports identification, not confirmation that an acquisition is scientifically usable.

For modalities with multiple expected runs/recordings, a finer recording-level expectation set M_rec is required; use the identical formula at the recording level. Participant/session coverage uses the equivalent expected unit sets and a preregistered required-data criterion.

To quantify preservation without confounding organization and deletion, define K as the reviewed eligible source recording objects and K_retained as those whose verified representation survives in the output, with explicit exclusion/deferred/failed counts. Retention = 100 × |K_retained|/|K|. For unconverted files use identical-content hashes; do not use the same metric to infer equivalence after conversion. This retention endpoint is prospective in the current assessment engine; the Transformer transfer manifest records source hashes before transfer, target hashes after transfer, and a per-file byte_identity_verified flag. These checks are not yet a validated recording-level analysis.

### S1.3.4. FAIR evidence assessment

The RDA FAIR Data Maturity Model specifies indicators and priority levels to ground assessment methods [4]. The current NIM implementation uses a limited set of *local evidence proxies*, not the complete RDA model. For each principle p:

S_p = 100 × P_p / (P_p+F_p+U_p),

Q_p = 100 × (P_p+F_p) / (P_p+F_p+U_p),

where S is documented satisfaction and Q is assessment coverage. Unknown criteria remain in the applicable denominator; N/A only with justified applicability. Report ΔS_p and ΔQ_p in percentage points when the same indicator set is used. Do not interpret absent proof as actual failure of FAIRness or automatically declare restricted data less FAIR. An optional pass fraction among assessed criteria must be paired with coverage and must not replace S_p.

| Principle | Current local indicators and scoring |
|---|---|
| Findable | Dataset description exists (proxy for F2); dataset DOI documented (related to F1/F3, not verified PID resolution); indexing/PID resolution not assessed |
| Accessible | Access and authentication procedures not assessed; metadata persistence and access protocol not assessed |
| Interoperable | Reference BIDS validator completion without errors (NIM community-standard proxy); controlled vocabulary and qualified reference use not assessed |
| Reusable | License documented (related to R1.1, not validity review); provenance documentation (related to R1.2); rich disciplinary metadata not assessed |

These operational checks deliberately distinguish local evidence from full RDA indicator satisfaction. The actual implemented subset has 3, 2, 2 and 3 indicators in F, A, I and R respectively. Report not-assessed criteria by name. Future extension should implement exact RDA indicator IDs, priority strata (essential, important, useful), evaluation protocols, evidence provenance and independent agreement testing. Published datasets may optionally be assessed with a repository-level FAIR tool such as F-UJI [9]; such a tool's scores are not interchangeable with NIM local scores.

### S1.3.5. GDPR-oriented screening and documented governance

Assessment is organized around data minimization, lawful processing of special-category information, privacy by design, records, security, DPIA where applicable, and research safeguards (GDPR arts. 5, 6, 9, 25, 30, 32, 35, 89 [5,6]). The objective is to identify evidence gaps and candidate privacy exposures; no numerical legal-compliance rate is proposed.

Current local screening detects configured identifying field names in bounded-size JSON metadata, column names in bounded-size TSV/CSV files, and selected identifying DICOM header tags (recognized extensions, pydicom, pixels not read). It does not validate the actual TSV/CSV cell contents, detect all free-text or burned-in identifiers, adjudicate pseudonymization, assess facial reconstructability or verify lawful basis. The privacy finding count is the number of objects containing at least one candidate field, not the number of exposed individuals, verified identifiers or violations. A disappeared privacy flag is classified as resolved only when that same object was successfully re-screened; disappearance after deletion, movement or a failed check remains unverified. Values are not retained. Eligibility is based on supported extensions; unreadable, oversized, unsupported or skipped checks are not passed.

Let G be eligible objects in the declared screening scope and S_G successfully screened objects. Screening coverage = 100×|S_G|/|G|. Report flagged-object count, coverage, manual review counts, unknown controls and exclusions. Four current manual review categories are lawful basis/special-category conditions, retention/minimization, security/access, and DPIA/research safeguards. Documented-control coverage (verified applicable controls / applicable controls) is a prospective extension requiring human evidence review; do not interpret it as GDPR compliance.

## S1.4. Statistical analysis plan

Use dataset as the independent experimental unit. Report paired before–after results per dataset and by modality, with the prespecified scope and denominators. For eligible datasets, summarize verified resolution and availability changes with median and interquartile range across datasets; additionally report micro-aggregated numerator/denominator where appropriate and clearly label the distinction from macro-averaging. If inferential comparisons are warranted by sample size, use a paired analysis at the dataset level (e.g., Wilcoxon signed-rank for continuous paired contrasts subject to its assumptions; alternatively permutation or bootstrap intervals respecting dataset/site clustering). Report effect estimates and confidence intervals, not p-values alone. Avoid treating thousands of files from one dataset as independent replications. For one or a few case studies, use descriptive counts and uncertainty without population-level causal claims.

Assess planned subgroup differences by modality and starting organization profile. Quantify operator time and manual interventions only if experimentally recorded; compare to a documented baseline workflow rather than assuming time savings. Verify mapping accuracy and issue status on a stratified, independently reviewed subset; report inter-rater agreement if multiple raters and define the adjudication rule. Synthetic defects can test sensitivity and specificity separately from empirical cleanup success.

## S1.5. Reproducibility, reporting and privacy

The assessment runs locally, read-only, and stores the initial and latest snapshot only during the session. Manual refresh rechecks current data; optional timed refresh is user-controlled. Report preview reflects the latest completed scan, not pending edits. Exports are time-stamped fixed snapshots. Export JSON for quantitative analysis and TSV/CSV for per-finding audits; HTML/PDF for visual inspection. Default shareable reports omit absolute paths and use finding/item aliases; detailed exports require explicit selection and may be sensitive. Retain consistent identifiers and crosswalks in access-controlled study storage for paired analysis. Report schema, program and tool versions and fixed selection criteria. An external tool absent from the environment is reported as not run. The software does not download, upload or convert imaging data through the assessment workflow.

## S1.6. Implementation status and validation

The initial integration checkpoint implements local read-only inventory, limited privacy screening and FAIR evidence, confirmed manifest availability, a local BIDS Validator CLI adapter, same-root refresh comparison, visual report generation, and observed manifest draft export. Official-validator output and release compatibility require end-to-end validation against a pinned release (structured-output fixture tests are available; the JSR package could not be fetched in the development test environment); no external engine is silently emulated. BIDS Manager backend reuse, BIDScoin conversion/mapping interoperability, full RDA controls, schema-complete metadata coverage, audited cross-root recording matching and retention analyses remain work packages. No synthetic demonstration results are treated as study data.

Prior to manuscript submission, freeze the metrics and verify each against synthetic fixtures: empty dataset, sessionless dataset, inherited metadata, missing/invalid metadata, unsupported format, invalid validator output, duplicate mappings, missing expected combinations, excluded or renamed objects, inaccessible input and privacy-sensitive data. Run the same version on all study datasets and archive the evaluation protocol, de-identified metric tables, rule definitions and statistical scripts. The companion developer reference (`assessment-methodology.md`) lists historical beta equations and the future metric registry; only implemented and validated methods should be described as performed in the final paper.

## References

1. Gorgolewski KJ, Auer T, Calhoun VD, et al. The brain imaging data structure, a format for organizing and describing outputs of neuroimaging experiments. *Scientific Data*. 2016;3:160044. https://doi.org/10.1038/sdata.2016.44
2. Brain Imaging Data Structure. BIDS Specification. https://bids-specification.readthedocs.io/ (record exact release).
3. Wilkinson MD, Dumontier M, Aalbersberg IJJ, et al. The FAIR Guiding Principles for scientific data management and stewardship. *Scientific Data*. 2016;3:160018. https://doi.org/10.1038/sdata.2016.18
4. Research Data Alliance FAIR Data Maturity Model Working Group. FAIR Data Maturity Model: specification and guidelines. 2020. https://doi.org/10.15497/rda00050
5. European Parliament and Council. Regulation (EU) 2016/679 (General Data Protection Regulation). 2016. https://eur-lex.europa.eu/eli/reg/2016/679/oj
6. Commission nationale de l'informatique et des libertés (CNIL). Privacy Impact Assessment (PIA) methodology and software; Security of personal data practice guide. https://www.cnil.fr/en/privacy-impact-assessment-pia ; https://www.cnil.fr/sites/cnil/files/2024-03/cnil_guide_securite_personnelle_ven_0.pdf
7. Nipoppy. The manifest file and manifest creation guide. https://nipoppy.readthedocs.io/en/latest/explanations/manifest.html ; https://nipoppy.readthedocs.io/en/latest/how_to_guides/manifest/index.html
8. BIDS Validator. Official implementation and issue model. https://github.com/bids-standard/bids-validator ; https://bids-validator.readthedocs.io/en/latest/user_guide/issues.html
9. F-UJI Automated FAIR Data Assessment Tool. https://www.f-uji.net/ ; https://github.com/pangaea-data-publisher/fuji

*All URLs and numerical definitions are to be pinned and verified against the final implemented version before article submission.*
