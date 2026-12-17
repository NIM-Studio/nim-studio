# Dataset intelligence — initial development patch

This patch is incremental to the responsive Transformer/tutorial update.
It restores the original two branded BIDScoin and Validator quality panels
below each architecture tree. The existing external tools area, detailed
mapping table, filters, architecture trees, transfer workflow, tutorial mode,
sidebar, and other module layouts remain in place.

## Intended review flow

1. Assess a source dataset. The existing cancellable worker inventories all
   paths, recognizes contextual modality aliases and inspects a bounded file
   prefix (up to 16 KiB decompressed). File families are observations rather
   than assurances of valid raw BIDS content. Delimited tables are grouped
   by a hash of the header, not by subject values. A maximum of 24 representative
   DICOM/FIFF groups receive optional deeper metadata-only reader inspection
   when pydicom or MNE is available; these findings are sample-only.
2. Select a recurring pattern in the new Dataset intelligence table. A group
   consists of a source root, normalized directory/filename pattern, family,
   extension, format/header signature and raw/derived candidate. Each
   inventoried row belongs to one group. Real heterogeneous datasets may have
   many more groups than the deliberately regular test fixture.
3. Edit the pattern rule: keep existing per-file identities, supply a shared
   task, optionally extract named subject/session/task/run labels from a
   full-match filename expression, or select a reviewed route. The optional
   capture must match every filename. Preview the changes and remaining
   format/entity/collision issues; no source data are changed.
4. Eye-tracking is recognized separately. Physiological routing requires
   explicit host modality, task and recording label; unsupported formats
   (e.g. original ASC) are deferred rather than renamed as TSV.GZ. Validating
   metadata, synchronization and RecordedEye is still the user's responsibility.
   Standalone behaviour and EEG-/fMRI-linked events are separate rule choices.
   Source preservation retains the full original hierarchy below
   sourcedata/source-N/.
5. Confirm the group only after reviewing the representative and intended
   rule. Unknowns, collisions, unsupported formats and linked-file rename
   hazards remain blocking. The individual mapping table remains available
   via View individual mappings, as do the existing transfer review steps.
6. Optional local CLI tools: Check BIDScoin installation checks PATH and
   version only; it does not run bidsmapper or bidscoiner. Validate proposed
   filenames invokes the local official validator's filename mode on virtual
   raw paths, not file contents. Unsupported output/absent tools are explicitly
   reported as not assessed/incomplete. Actual source/output assessment is
   retained for full validation.

## Boundaries

This is the first development increment, not a fully general neuroimaging
classifier or conversion engine. No BIDScoin source code was copied; the
grouping design is inspired by the documented bidsmap concepts. MNE-based
conversion, BIDScoin mapper/coiner integration, direct packaged schema access,
rule-profile import/export, format-specific companion rewriting and deeper
metadata validation are follow-up work. Filename mode does not imply BIDS
dataset compliance. The existing full Validator integration still requires
a configured installed official executable. All processing is local.

The current native Qt group editing/confirmation and transfer checks are
not fully asynchronous. The source scan and optional external checks use
background threads; unusually diverse or very large inventories need additional
performance profiling. Review-group rules only apply to the currently
inventoried group and are captured in the existing detailed mapping records;
there is no automatic broad application to future datasets.

## Tests

```powershell
python -m unittest discover -s tests -p "test_dataset_intelligence.py" -v
python -m unittest discover -s tests -p "test_transformer*.py" -v
python -m unittest discover -s tests -p "test_tutorial_data.py" -v
python -X faulthandler -m nim_studio.app
```

The generated 6,393-path test matches the observed counts (218 beh, 4,651 EEG,
1,524 eye), but uses synthetic placeholder headers and uniform patterns.
It is not a scientific data fixture or a copy of the user's EEG study.
No native Windows Qt runtime or real external Validator/BIDScoin executable
is available in the patch authoring environment.
