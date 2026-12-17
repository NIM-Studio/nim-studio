# Automatic BIDS proposals

This increment makes the group-rule editor a correction mechanism rather than
the primary way to create a proposal. It retains the current Transformer
interface, observed/proposed trees, group review, BIDScoin/Validator controls,
and worker/progress infrastructure.

## Algorithm

1. Inventory, bounded format/header evidence, source folder family, and existing
   suffix registry. Interpret explicit legacy subject/session/task/run entities.
   Do not treat unlabelled numeric filename tokens as participant identities.
2. Identify recordings, behavioural tables, events, channel/electrode tables,
   eye-tracking physiological records and derived/auxiliary files. Preserve
   original hierarchy for files that cannot safely be treated as raw recordings.
3. Link within participant/session using unique acquisition stems or compatible
   task/run evidence. Where only the host modality can be proposed, do not claim
   synchronization. Use explicit tasks preferentially; whole known task tokens
   and distinct chronological acquisition timestamps provide reviewable
   candidates. Duplicate/ambiguous runs remain unresolved.
4. Compose candidate BIDS targets and show them in the virtual tree, including
   planned conversion extensions. Source extensions remain separately recorded.
   No transfer or content conversion occurs in the scan. Collision detection
   includes projected paths. The original source is never changed.
5. Existing filename preflight may check these virtual target names. This is
   not dataset validation. Actual conversion, required metadata, synchronization,
   companion grouping and ambiguous evidence still require resolution.

Examples: CSV behaviour -> beh TSV; timed behavioural log with a unique
matching neural acquisition -> neural datatype events TSV; eye-tracking
ASC -> recording-labelled physio TSV.GZ with appropriate host. A FIFF
container in an EEG source family is a potential conversion to EDF, not
evidence of a valid EDF recording. A real converter must determine whether
this is raw data and choose a suitable output format. Processed objects and
unverified FIFF candidates are preserved in sourcedata, not relabelled as
raw EEG. No generated JSON or signal conversion is included in this increment.
The current schema registry remains the naming baseline, not a complete
external BIDS conversion engine.

Design inspiration (independent implementation, no external code copied):
- https://github.com/ANCPLabOldenburg/BIDS-Manager — format- and
  recording-aware interpretation.
- https://github.com/Dynamap/BIDS_Manager — electrophysiology import workflows.
- https://bids-specification.readthedocs.io/en/stable/modality-specific-files/physiological-recordings.html
  — physiological/eye-tracking target and companion metadata requirements.

Tests cover header/path classification, mixed modalities, projected filenames
and transfer blocks, identity ambiguity, timestamp ordering and collisions,
existing physiological hosts, original-file preservation and 6,393 generated
paths. These are engineering fixtures, not a test of the user's real recordings.

## Related direct transformation workflow

See direct-transform-development.md for the same-filesystem move mode and
backup confirmation requirements.
