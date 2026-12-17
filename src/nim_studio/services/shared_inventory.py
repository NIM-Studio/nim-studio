"""Read-only proposals using the existing Transformer engine; never run transfers."""
from pathlib import Path
from collections import defaultdict
from nim_studio.services.assessment import DATATYPES, entities

RECORDS = ('.nii','.nii.gz','.edf','.bdf','.vhdr','.eeg','.set','.fif','.snirf','.nwb','.mgh','.mgz','.con','.sqd','.dcm','.ima','.tsv','.tsv.gz','.csv','.asc','.mat')
SUPPORT = {'derivatives','sourcedata','code','stimuli','phenotype','reference','backup'}


def proposals(root, walk, cancelled=lambda:False):
    from nim_studio.modules.bids_transformer.workspace import FrozenDetector
    from nim_studio.services.transformer_scan import scan_rows, ScanCancelled
    root = Path(root).resolve()
    def source_walk(folder, errors):
        for path, info in walk(folder, errors):
            if not any(part.casefold() in SUPPORT for part in path.relative_to(root).parts[:-1]):
                yield path, info
    try:
        rows, errors = scan_rows([root],root/'.nim-read-only-proposal',FrozenDetector(set(),[]),source_walk,
                                 cancelled=cancelled,evidence_by_path={})
    except ScanCancelled:
        raise
    output = {}
    for r in rows:
        try: relative = Path(r[4]).relative_to(root).as_posix()
        except ValueError: continue
        if any(part.casefold() in SUPPORT for part in relative.split('/')[:-1]) or r[0] != 'yes': continue
        if r[5] not in DATATYPES and r[5] not in {'micr','eyetrack'}: continue
        if not r[6] or str(r[6]).casefold() in {'unknown','n/a'}: continue
        output[relative] = dict(participant_id='sub-'+r[6],session_id='ses-'+r[7] if r[7] and str(r[7]).casefold() not in {'unknown','n/a'} else 'n/a',
            datatype=r[5],task=r[8] or 'n/a',run=r[9] or 'n/a',suffix=r[10] or 'n/a',
            extension=r[11],confidence=r[1],rule=r[15],status=r[2])
    return output,errors


def candidate_tuples(mapping):
    result=set()
    for rel,row in mapping.items():
        if row['extension'].lower() not in RECORDS: continue
        if row['extension'].lower() in ('.tsv','.tsv.gz','.csv') and row['suffix'] not in {'beh','physio','motion','eyetrack','eeg','events'}: continue
        if row['suffix'] in {'events','channels','electrodes','coordsystem'}: continue
        sub=row['participant_id'].removeprefix('sub-'); ses=row['session_id'].removeprefix('ses-') if row['session_id']!='n/a' else ''
        result.add((sub,ses,row['datatype']))
    return result


def draft_manifest(mapping, observed):
    """Unverified proposals are not treated as actual standardized data availability."""
    from nim_studio.services.manifest import COLUMNS
    keys={(r['participant_id'],r['session_id']) for r in observed}
    candidates=defaultdict(set)
    for sub,ses,dt in candidate_tuples(mapping): candidates[sub,ses].add(dt)
    result=list(observed)
    for (sub,ses),dts in sorted(candidates.items()):
        if (sub,ses) not in keys:
            # Keep expectations unknown and observed empty; inferred types are shown in the inventory, not asserted as BIDS availability.
            result.append(dict(zip(COLUMNS,(sub,ses or 'unspecified',ses,'','[]','no'))))
    return result
