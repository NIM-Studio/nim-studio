# Direct transformation (development)

The BIDS Transformer now defaults to **Transform in place (move and rename)**
in normal mode. Source and destination are the same, single, selected
directory. Existing separate-destination move/copy modes remain available,
and Tutorial Mode specifically selects its existing separate-output copy
workflow. The detailed file table is collapsed initially; branch/pattern
review automatically expands it. No external tool or mapping feature is removed.

## Safety and execution

- The backup checkbox is required for operations modifying source files.
  Assessment, proposal editing and dry-run remain read-only without this
  confirmation. Confirmation is cleared when paths/mode change or after
  execution. A checkbox is a user attestation, not automatic backup verification.
- Direct mode requires a fresh complete inventory, no unresolved included
  mappings or conversion-deferred files, review, and a passing direct dry-run.
  Excluded files are retained unchanged and listed in the recovery plan.
- Direct dry-run validates absolute containment, existing files, existing
  targets, duplicate targets, filesystem identity, permissions as far as
  inspectable, and known companion consistency. Occupied targets, case-only
  renames, cycles, directory/file conflicts, junctions/symlinks, and
  cross-filesystem moves block execution. Linked BrainVision/EEGLAB files
  needing a companion-aware adapter remain at their original path.
- Direct execution is performed in the existing responsive worker/progress
  infrastructure. Windows uses same-volume no-replace rename. POSIX uses
  no-replace hard-link/unlink for regular files (no payload copy). Unsupported
  filesystems fail safely rather than falling back to copying.
- A complete plan is written and flushed to disk before moving files. The
  journal lives under code/nim_transformer_manifests/direct_transform_*.jsonl.
  Subsequent direct scans do not remap these generated journals; existing
  sourcedata/derivatives paths are retained unchanged. Direct execution checks
  file identity/size/mtime and optionally SHA-256 before/after each move.
- Normal cancellation/failure attempts rollback in reverse order. Rollback
  never overwrites an occupied path, and does not undo changes made by outside
  processes. If rollback cannot finish, the journal contains original/target
  locations and file identities for manual recovery. A process/power failure
  is not automatically resumable; inspect the journal and backup first.
- Original directories are retained; only empty directories created by the
  failed transaction are eligible for removal during rollback. The move worker
  creates required parent folders, not placeholder metadata files. Existing
  source data are not altered to fabricate format compatibility or metadata.
- No actual signal/image format conversion occurs in this increment. Full BIDS
  validation remains a separate post-transformation step. Run with exclusive
  access to the dataset; the backup is essential.

## Verification

A local Linux test with 6,393 synthetic small files completed the preflight
in about 0.9 seconds and the execute/recheck/journal stage in about 1.5 seconds.
These are not Windows or external-disk throughput measurements; storage and
antivirus overhead may be substantial. Default moves have no full-payload
copy or hash loop. Tests cover no-op names, collisions, source changes,
symlinks, mixed components, optional hashing, cancellation/rollback and
preserving existing originals. Qt/Windows UI tests must be run separately.
