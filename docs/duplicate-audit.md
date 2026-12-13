# Duplicate Audit: evidence and safe review

Select a targeted project, dataset, archive or backup directory. Filename and
version detection are inexpensive metadata heuristics; they do not establish
redundancy. Enable BLAKE3 or SHA256 to verify byte-identical content. Keep
cloud placeholders and symbolic links excluded. Repeated BIDS metadata and
intentional copies can be necessary for dataset integrity.

## Interpreting results

- **Eligible files:** files retained after discovery filters.
- **Exact groups:** independent groups of equal size and complete content hash.
- **Files in exact groups:** all members, including one retained reference.
- **Redundant copies:** exact group members minus one reference per group.
- **Potential candidates:** distinct candidate paths in unverified name/version
  matches; they may overlap exact groups. Do not add these counts together.
- **Potential savings:** logical bytes of exact redundant copies with no known
  hard links. Actual storage savings depend on the filesystem, snapshots and
  whether quarantine is on the same volume. Moving to quarantine is not deletion.
- Exact hashing excludes empty files, aliases, files over the size limit and
  inaccessible files. Unique-size files need not be hashed. Scan diagnostics
  expose hashing errors and exclusions; no overall data-quality score is implied.

Evidence is merged only for the same pair of paths. Different references
remain separate evidence rows. Scientific equivalence (e.g. compressed versus
uncompressed NIfTI) is not inferred from byte hashes.

## Review and selection

Scan runs in a background worker; Cancel discards partial results. The expanded
preview contains a group tree and the same results model as the embedded
table. Search, filter and sort without losing selected copies. To choose another
authoritative reference, expand the exact group, select a child file and click
**Retain selected file**. This clears selections in that group. The newest
modification date is only an initial reference heuristic.

No files are selected by default. Filename-only matches and retained references
are not selectable for quarantine. Exports of selected items include hidden
selections. Review the manifest before moving files. Quarantine rechecks the
source and reference content, audit root and file availability after confirmation.
The scan is local-only; platform-specific cloud-placeholder detection is not a
guarantee against hydration. Use locally available directories.
