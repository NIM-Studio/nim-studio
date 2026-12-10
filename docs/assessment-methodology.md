# NIM Studio — Assessment methodology and integration register
**Version:** 0.1 design draft · 8 December 2026
**Target:** v1.0.0 · Data Management & Governance / BIDS Transformer
**Status:** proposed specification, not a claim of completed integrations or certified compliance.
**Suggested repository location:** `docs/assessment-methodology.md`. Maintainers should update this document and the metric registry in the same pull request as every assessment change.

## 1. Existing beta implementation (audit)
Source inspected: `src/nim_studio/modules/data_management/{assessment,scanner,reporting,view}.py`, local checkout 0951ecd. These legacy metrics are historical, **not externally validated scores**.

All beta component scores are in percentage points; averages are rounded to the nearest integer using Python round. Let B = round(100 × BIDS-like files / max(1, all scanned files)); S = round(100 × files with sibling JSON / files checked), or 100 when none qualify. BIDS-like means any path contains a regex match for sub-[A-Za-z0-9]+, or filename is dataset_description.json, participants.tsv or participants.json. S checks .nii, .nii.gz, .edf, .vhdr, .set, .bdf, .fif; does not resolve inheritance.

| Beta health dimension | Equal-weight mean of components (condition ? yes : no) |
|---|---|
| Structure | B; subjects detected ? 100 : 50; sessions detected ? 100 : 70; max(0,100−5×empty folders) |
| Metadata | dataset description ? 100 : 0; participants.tsv ? 100 : 30; S; no derivative descriptions or all have GeneratedBy ? 100 : 50 |
| Completeness | S; subjects detected ? 100 : 50; min(100,20×datatype count) |
| Governance | LICENSE or LICENSE.md ? 100 : 30; GeneratedBy or any derivative description ? 100 : 40; SourceDatasets ? 100 : 40; Authors ? 100 : 40 |
| BIDS | B |
| Overall | mean(Structure, Metadata, Completeness, Governance, BIDS) |

| Legacy FAIR dimension | Equal-weight components |
|---|---|
| F | description 100/0; participants 100/0; keywords 100/40; DOI 100/30; B; min(100,20×datatypes) |
| A | license 100/20; access conditions inferred from license 80/30; authors 100/40; recognized raw/derivative/study type 90/50; restricted notice inferred from license 70/40 |
| I | B; S; min(100,20×datatypes); description 100/40; B |
| R | GeneratedBy or derivative description 100/30; SourceDatasets 100/40; license 100/20; authors 100/40; S; 100×present optional fields/5 |

FAIR license includes description License or named license file. Optional fields: EthicsApprovals, Funding, ReferencesAndLinks, Acknowledgements, HowToAcknowledge. Heuristic findings use S≥90 and B≥80 thresholds. Beta PDF export prints selected report text; CSV is advertised but not implemented in this reporting module.

Retire arbitrary partial-credit rules and datatype bonuses; no retrospective equivalence between beta and v1 metrics.

## 2. Common assessment model (proposed)
One read-only scan context per selected root. Inventory canonical root-relative paths, grouped recordings, datatype, participant/session identifiers, metadata evidence and expected inventory if supplied. Do not equate files with recordings. Use per-root scope, excluding unsupported/ignored objects explicitly. Do not follow symlinks outside scope by default. No mandatory database or permanent archive.

Each finding: stable rule ID, framework and version, severity, status, scope, evidence reference, suggested action, affected object(s), source (official tool / NIM / human review), timestamp. Distinguish dataset-level and file-level issues. Each criterion: satisfied P, not satisfied F, not assessed U, not applicable X. N=P+F+U+X. Unknown includes errors in assessment execution; never count as satisfied. Exclude X from applicable denominator A=P+F+U.

| ID | Formula / definition | Interpretation |
|---|---|---|
| CORE-01 | 100×P/A | Satisfied applicable criteria; unknown included, not considered passed |
| CORE-02 | 100×(P+F)/A | Assessment coverage; separately disclose unknown and N/A counts |
| CORE-03 | 100×P/(P+F) | Optional pass rate among assessed criteria, always alongside CORE-02 |
| CORE-04 | 100×(baseline unresolved − latest unresolved)/baseline unresolved | Net reduction in comparable unresolved finding count; negative can indicate deterioration |
| CORE-05 | resolved = prior active IDs − current active IDs | Only if comparable rule/scope and successfully rechecked; otherwise not assessed, removed from scope or changed rule |
| CORE-06 | new = current active IDs − prior active IDs; persistent = intersection | Stable identity must account for rule, object, scope and mapping; explicitly report uncertainty |

Any ratio with zero or unavailable denominator = N/A/not assessed, not 0% or 100%. Show numerator, denominator and precision; round only for display. Versions, filters, scope and exclusions accompany every metric. Do not sum BIDS, GDPR, FAIR and inventory quality into a single score.

## 3. BIDS — reference validator [1–3]
**Integration state:** planned. Run pinned official BIDS Validator locally on actual BIDS roots; capture complete structured JSON, schema and engine versions, configuration, enabled checks, exclusions and execution outcome. Preserve original severity. Do not treat error-free partial/filename-only check or execution failure as reference validation. A proposed virtual tree is not a validated dataset. Assess raw mixed sources through inventory and mapping diagnostics instead.

| ID | Indicator | Definition |
|---|---|---|
| BIDS-01 | Reference status | Not run / incomplete or failed execution / errors detected / no errors reported by completed validator under recorded config; warn explicitly if customized or skipped |
| BIDS-02 | Severity counts | Count structured error/warning/ignored issue records; separate unique rules and distinct affected objects |
| BIDS-03 | Files with attributed errors | count distinct assessed files attributed to error issues (location and affects, intersect scope) |
| BIDS-04 | Files without attributed errors | 100×(assessed files − BIDS-03)/assessed files; diagnostic only; dataset-level failures remain separate |
| BIDS-05 | Naming conformity | 100×conforming assessed eligible paths/eligible paths assessed against applicable schema rules |
| BIDS-06 | Required field coverage | 100×satisfied required field instances/all applicable required field instances; resolve inheritance and conditional requirements; distinguish absence, invalid values and unable to assess |
| BIDS-07 | Required companion coverage | 100×observed required companion instances/all applicable required companion instances; group recordings and format-specific companion requirements |

BIDS-04–07 are NIM diagnostics, not official BIDS percentages. Report issues by datatype, participant/session where attributable and severity; preserve dataset-level exceptions; do not duplicate global errors across files without evidence.

## 4. FAIR — RDA maturity model [4–6]
**Integration state:** proposed; implement the RDA indicator IDs, exact meaning, priority (essential/important/useful) and local evidence mapping in a versioned registry. Do not claim complete RDA assessment until all applicable indicators are mapped and tested. Each principle uses CORE-01 and CORE-02 over applicable indicators, with tier-specific counts. Any partial fulfillment must be documented as such; report as unresolved unless an explicit, justified indicator-specific method defines another state. No default weights or arbitrary credit. Essential indicator failures shown individually.

Examples: persistent identifiers and searchable metadata (F), access protocol and documented authentication/access conditions (A), machine-readable standard metadata and qualified references (I), license, provenance and community standards (R). Controlled access can satisfy FAIR. A local folder cannot prove repository discoverability, PID resolvability or durable access; mark unverified indicators not assessed.

Optional F-UJI adapter for dataset DOI/landing-page assessment; keep its native output and version distinct, only run network assessments after informed user choice. No confidential folders or metadata sent automatically.

## 5. GDPR-aware governance [7–9]
**Integration state:** proposed. Legal applicability and lawful processing must be evaluated by the responsible controller/DPO; this module cannot certify GDPR compliance or anonymization. Article-based control registry (Art 5 data minimization/retention; 6/9 lawful basis and special-category conditions; 25 design/default; 30 processing records; 32 security; 35 DPIA where applicable; 89 research safeguards).

Automated local screening: configured identifier patterns in permitted filenames/text metadata, selected DICOM fields, dates and free text; distinguish candidate risk flags from confirmed identifiers. Header checks cannot rule out burned-in information, facial reconstruction or re-identification. Manual controls: documentation, pseudonymization procedures, access/retention policies, DPIA, approval and lawful basis. Never infer lawful use from presence of a license. Never silently anonymize or delete files.

| ID | Metric |
|---|---|
| GDPR-01 | Count privacy findings by severity, status and test category |
| GDPR-02 | 100×screened eligible objects/eligible objects in declared screening scope |
| GDPR-03 | 100×applicable controls with verified evidence/applicable controls; documentation coverage only, not compliance |
| GDPR-04 | Count unresolved manual reviews, unknown controls and high-risk flags |

Pseudonymized personal data can still be subject to GDPR. Do not include raw sensitive values in default reports. Redact paths/labels and do not send data to external tools without direct authorization.

## 6. NIM dataset quality [1, 10–11]
All below are NIM-defined operational metrics, not externally certified measures.

| ID | Metric | Numerator / denominator (×100 unless count) |
|---|---|---|
| NIM-01 | Expected datatype availability | observed expected unique participant/session/datatype tuples / expected tuples from a confirmed manifest |
| NIM-02 | Recording coverage | observed expected recording keys / expected recording keys from an explicitly more granular inventory |
| NIM-03 | Participant coverage | expected imaging participants with required observed data / expected imaging participants; define required-data criterion |
| NIM-04 | Session coverage | expected imaging participant/session pairs with required observed data / expected imaging pairs |
| NIM-05 | Provenance coverage | derivatives with verified required provenance / assessed applicable derivatives |
| NIM-06 | Duplicate prevalence | sum(max(0, group_size−1)) across verified byte-identical groups / included files actually examined for duplicate identity |
| NIM-07 | Identifier consistency | assessed recordings with verified consistent mapping / assessed recordings requiring mapping |
| NIM-08 | Integrity verification coverage | files verified against trusted reference checksum / files expected to have verified checksums; mismatch and unreadable counts separate |
| NIM-09 | Inventory count | distinct files, grouped recordings, participants, sessions, datatypes, bytes; label counting rules |

Nipoppy manifest describes expected availability (participant_id, visit_id, session_id, datatype list); expand imaging datatype lists into distinct expected keys. Non-imaging visits not missing recordings. Never substitute observed data for expectations. Report unexpected observed keys separately. Confirm inferred manifests before using as expected baseline. If only modality-level expectation exists, NIM-02 is unknown. Hash equality indicates byte identity, not redundant scientific information; no automatic deletion.

## 7. Refresh, comparison, preview and export
- Start explicit Scan/Refresh. Assess in worker(s) with bounded memory, cancel support, progress and clear per-engine state. Quick metadata refresh may reuse unchanged inventory entries; full reference validation after edits (global checks require full scope). On-demand hash checks may be expensive.
- A filesystem watcher may mark results stale or optionally trigger debounced refresh. Watcher failures or missed events cannot be treated as a guarantee of freshness. Show last completed scan, pending changes, running state and incomplete checks. Manual refresh always available; no automatic write.
- Shared in-memory snapshot service across modules; discard on close by default. Keep one baseline and latest summary while session active. Optional import/export of JSON snapshot, no persistent database required. For giant datasets, bounded streaming/batching or user-approved temporary spill with secure cleanup.
- Compare matched stable identities only. Resolved, new, persistent, unverified/removed-scope separate. A renamed file may need explicit mapping, not falsely appear resolved. Change in rule/schema/config/scope invalidates direct comparison unless documented.
- Report preview tab renders current successful snapshot; filters are view-only. Fix links open relevant module/location; actual actions require explicit review. Export either visible filtered findings or complete report explicitly.
- PDF/print: attractive human-readable summary, severity plots, findings, remediation and methodology. HTML: self-contained offline report. TSV/CSV: per-rule/issue detail; prevent spreadsheet formula injection. JSON: versioned raw findings + normalized results, metric numerators/denominators and provenance. Include dataset alias, timestamp, source type, scan scope, tool versions, configuration, skipped checks, limitations, citations and redaction policy.
- Default exported report uses non-identifying aliases and redacted metadata; detailed path reports optional and explicitly marked sensitive. No output inside assessed root by default (avoid polluting scan).
- Exported snapshots are not dynamically updated. Preview is regenerated after completed refresh; exports retain timestamp/scope. Include synthetic/demo labels in prototypes.

## 8. Integration / attribution register
| Component | Intended use | State |
|---|---|---|
| NIM beta inventory and scoring | Historical legacy implementation | Present; replace scores |
| Official BIDS Validator / BIDS schema | Reference validation and schema-based diagnostics | Planned; pin tested versions [1–3] |
| RDA FAIR maturity model | Indicator references and priority mapping | Planned [4–5] |
| F-UJI | Optional external published-dataset assessment | Planned, not required [6] |
| GDPR / CNIL | Governance control and privacy assessment methodology | Planned; not legal certification [7–9] |
| Nipoppy | Manifest compatibility and expected availability | Planned [10–11] |
| BIDS Manager | Selective backend reuse for Transformer | Planned; verify MIT and third-party notices per reused file [12] |
| BIDScoin | Optional mapping/conversion adapter | Deferred; GPL-3.0-or-later, review licenses before packaging [13–14] |

Before any integration is marked implemented, record upstream version/commit, license and notices, citation, exact used function, expected inputs/outputs, test evidence, known limitations, and owner. Keep a machine-readable metric registry with metric ID, formula, reference, status, scope, denominator, exclusions, test fixtures and implementation version. Add applicable upstream citations to CITATION.cff/README and About → Methodology.

## 9. References
1. Gorgolewski KJ et al. The brain imaging data structure, a format for organizing and describing outputs of neuroimaging experiments. Scientific Data. 2016;3:160044. https://doi.org/10.1038/sdata.2016.44
2. BIDS Specification. https://bids-specification.readthedocs.io/ — pin schema version used.
3. BIDS Validator. https://github.com/bids-standard/bids-validator ; CLI and issue documentation: https://bids-validator.readthedocs.io/en/latest/user_guide/command-line.html ; https://bids-validator.readthedocs.io/en/latest/user_guide/issues.html
4. Wilkinson MD et al. The FAIR Guiding Principles for scientific data management and stewardship. Scientific Data. 2016;3:160018. https://doi.org/10.1038/sdata.2016.18
5. RDA FAIR Data Maturity Model Working Group. FAIR Data Maturity Model: specification and guidelines. 2020. https://doi.org/10.15497/rda00050 (CC BY 4.0).
6. F-UJI Automated FAIR Data Assessment Tool. https://www.f-uji.net/ ; https://github.com/pangaea-data-publisher/fuji
7. European Parliament and Council. Regulation (EU) 2016/679. https://eur-lex.europa.eu/eli/reg/2016/679/oj
8. CNIL. Privacy Impact Assessment (PIA): methodology and software. https://www.cnil.fr/en/privacy-impact-assessment-pia
9. CNIL. Security of personal data: practice guide, 2024. https://www.cnil.fr/sites/cnil/files/2024-03/cnil_guide_securite_personnelle_ven_0.pdf
10. Nipoppy documentation. The manifest file. https://nipoppy.readthedocs.io/en/latest/explanations/manifest.html
11. Nipoppy documentation. Creating the manifest file. https://nipoppy.readthedocs.io/en/latest/how_to_guides/manifest/index.html
12. ANCPLabOldenburg. BIDS Manager. https://github.com/ANCPLabOldenburg/BIDS-Manager
13. Donders Institute. BIDScoin. https://github.com/Donders-Institute/bidscoin
14. BIDScoin publication. https://doi.org/10.3389/fninf.2021.770608

## 10. Acceptance tests
- Empty root / zero denominator returns N/A, not perfect quality.
- Single modality without sessions is not penalized where optional.
- Valid inherited metadata recognized; missing required companion flagged.
- Validator failure or skipped checks cannot be presented as valid.
- Official warnings and errors retained; global findings independent of file-level percentages.
- No manifest returns unknown expectation; confirmed manifest yields exact denominators.
- Fix + refresh resolves only comparable rechecked findings; changed scope not counted as fixed.
- Restricted-access dataset not automatically penalized for not being public.
- GDPR screening cannot assert anonymization; sensitive values removed from default exports.
- Export metrics match current snapshot; JSON round-trip preserves counts and scope. Reports generated without writing to assessed dataset.

## 11. Initial implementation checkpoint
See [Supplementary Methods S1](supplementary-assessment-methods.md) for the manuscript-facing scientific rationale and proposed cleanup-success evaluation. This developer register includes both historical and prospective metrics; only a subset is implemented in the current checkpoint. Implemented: CORE-01/02 (limited FAIR indicators), conservative same-root CORE-05/06, BIDS-01/02 and distinct inventory error locations, GDPR-01/02/04 (limited screening and manual review), NIM-01/09 (BIDS-like observed tuple inventory), and visual reports. Full schema-aware BIDS-05–07, GDPR control evidence verification, derivative provenance completeness, recording-level preservation, duplicate integration and cross-root verified matching are prospective. The reference CLI adapter is configured to use an already-installed executable; an end-to-end pinned-version validation remains necessary. The current process uses O(number of paths) inventory memory; no persistent index.
