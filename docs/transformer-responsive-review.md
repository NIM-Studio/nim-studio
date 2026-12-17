# Responsive BIDS Transformer — development change

Scope: BIDS Transformer screens, one compact sidebar processing indicator,
and the tutorial card delivered by the earlier tutorial-card patch. No change
to the other module layouts, theme palettes, branding, or application version.

## Workflow

1. Select the source and separate destination as before.
2. **Assess dataset and propose:** inventory, detection, companion grouping,
   and destination existence checks run in a background worker; processing
   status reports actual counts (indeterminate until the total is known).
   Cancel from the bottom-left card.
3. The mapping model is constructed in GUI batches while detached from the
   table, then installed without suppressing structural notifications.
4. Expand observed and proposed tree paths. Double-click or select a branch
   and choose Review selected branch to filter the Mapping table. Each
   proposed leaf preserves every source row, including exact path collisions.
5. Filter unknown identity/type, review, collisions or deferred conversion.
   Select visible rows as appropriate and Edit selected mappings to change
   one or more entities or datatype in bulk. Blank values are unchanged.
   Changes still require explicit review; no file is modified by editing.
6. Validate destination explicitly after review. Dry-run and actual
   transfer remain separate existing steps.

The previous duplicated BIDScoin and BIDS Validator quality panels are replaced
by actual mapping indicators and a compact external-tools area. The reference
validator is run only through the actual-dataset assessment with its validator
option configured; BIDScoin conversion remains unimplemented. A proposed path
is not evidence of valid recording content, companion metadata or BIDS compliance.

Legacy sub_01/ses_1 patterns are candidates requiring review, not automatically
confirmed identities. Conflicting candidates are not resolved by the legacy
helper. EEG FIFF files are not treated as valid raw BIDS-EEG; retain the
original file in sourcedata or convert using an independently reviewed tool.
A CSV is not renamed as TSV without conversion. Unknown types and collisions
are not silently approved or overwritten.

## Verification

Run in the existing NIM Studio virtual environment:

```powershell
python -m unittest discover -s tests -p "test_transformer*.py" -v
python -m unittest discover -s tests -p "test_tutorial_data.py" -v
python -X faulthandler -m nim_studio.app
```

The backend tests include 6,393 generated mapping rows with collisions and
cancellation. Qt tests check tree links and the real detection mixin.
The native GUI and actual EEG dataset need local testing. This patch makes
source assessment responsive; existing separate destination validation, dry-run,
and transfer operations have not all been moved to background workers.
