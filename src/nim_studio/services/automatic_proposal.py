"""Automatic candidate naming, recording relationships and projected conversions.

The inputs are a read-only inventory. A proposed name is not a conversion,
synchronization assertion or certification of BIDS compliance.
"""
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import re

from nim_studio.services.dataset_intelligence import EEG_EXT, TABLE_EXT

HOSTS = {"eeg", "meg", "ieeg", "func"}
RAW_EXT = EEG_EXT | {".fif", ".gdf", ".cnt", ".trc", ".mff", ".nii", ".nii.gz"}
TASK_ALIASES = {
    "rest": "rest", "resting": "rest", "restingstate": "rest", "rsfmri": "rest", "rfmri": "rest",
    "stroop": "stroop", "nback": "nback", "oddball": "oddball",
    "motor": "motor", "motorimagery": "motorimagery", "probe": "probe",
    "finger": "finger", "flanker": "flanker", "gonogo": "gonogo",
    "stop": "stop", "stopsignal": "stopsignal", "memory": "memory",
}
NON_RECORDING_ENDS = re.compile(r"(?:^|[_-])(?:epo|epochs?|ave|evoked|ica|psd|icaweights|tfr|cov|fwd|inv|bem|trans|filtered|preproc|cleaned|processed|report|log)(?:[_-]|$)", re.I)
UNKNOWN = {"", "unknown"}


def explicit_entity(relative, prefixes):
    text = str(relative).replace("\\", "/")
    # Explicit entity labels only. Conflicting folder and filename labels
    # are not resolved by choosing whichever happened to appear last.
    if len(prefixes) == 1 and prefixes[0] in {"sub", "ses", "task", "run", "recording"}:
        attached = r"|([0-9]+)" if prefixes[0] in {"sub", "ses", "run"} else ""
        pattern = rf"(?:^|[/_]){prefixes[0]}(?:[-_]([A-Za-z0-9]+){attached})(?=[_/.-]|$)"
    else:
        pattern = rf"(?:^|[/_])(?:{'|'.join(prefixes)})(?:[-_ ]([A-Za-z0-9]+)|([0-9][A-Za-z0-9]*))(?=[_/.-]|$)"
    matches = [next(v for v in m.groups() if v is not None) for m in re.finditer(pattern,text,re.I)]
    values = {v.casefold():v for v in matches}
    if len(values) > 1:
        return "", True
    return next(iter(values.values()), ""), False


def explicit_subject(relative):
    result, conflict = explicit_entity(relative, ("sub",))
    other, other_conflict = explicit_entity(relative, ("patient", "participant", "subject"))
    # Short legacy IDs are candidates, not an instruction to merge identifiers.
    short = re.findall(r"(?:^|/)(?:p|s)([0-9]+)(?=[_/.-]|$)", str(relative), re.I)
    short_values = set(short)
    if len(short_values) > 1 or (short and (result or other) and (result or other).casefold() != short[0].casefold()):
        return "", True
    if conflict or other_conflict or (result and other and result.casefold() != other.casefold()):
        return "", True
    return result or other or (short[0] if short else ""), False


def task_candidate(relative):
    task, conflict = explicit_entity(relative, ("task",))
    if conflict or task:
        return task, bool(task), conflict
    name = str(relative).lower()
    # Whole lexical tokens only: 'interest' is not 'rest'.
    tokens = re.findall(r"[a-z0-9]+", name)
    candidates = {TASK_ALIASES[t] for t in tokens if t in TASK_ALIASES}
    return (next(iter(candidates)), False, False) if len(candidates) == 1 else ("", False, len(candidates)>1)


def stem_key(path, extension):
    path = Path(path)
    name = path.name
    return (str(path.parent), name[:-len(extension)] if extension else name)


def acquisition_key(relative, extension):
    """Match the same acquisition name across modality folders; keep condition and indices."""
    name = Path(relative).name
    if extension and name.lower().endswith(extension.lower()):
        name = name[:-len(extension)]
    name = re.sub(r"(?:^|[_-])(?:eeg|beh|bhv|eye|eyetrack|eyetracking|gaze|events|physio|raw)(?=[_-]|$)", "", name, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", name.lower())


def add_reason(row, message, marker="automatic pattern"):
    row["warning"] = (row.get("warning", "") + " " + message).strip()
    if marker not in row.get("detection_rule",""):
        row["detection_rule"] = (row.get("detection_rule","") + "; " + marker).strip("; ")
    row["status"] = "review"


def plan_extension(source_extension, modality, suffix):
    """Only supported named conversion targets; no bytes are ever converted here."""
    ext = source_extension.lower()
    if suffix in {"beh","events","channels","electrodes"} and ext in {".csv",".txt",".tsv.gz",".xlsx"}:
        return ".tsv"
    if suffix == "physio" and ext in {".asc",".edf",".csv",".tsv",".txt"}:
        return ".tsv.gz"
    if modality == "eeg" and suffix == "eeg" and ext in {".fif",".gdf",".cnt",".trc",".mff"}:
        return ".edf"
    return source_extension


def project_conversion(row):
    ext = plan_extension(row["extension"],row["modality"],row["suffix"])
    if ext != row["extension"]:
        row["target_extension"] = ext
        add_reason(row, f"Planned conversion {row['extension']} → {ext}; actual converter and metadata review required.",
                   "conversion deferred; planned target")
    return row


def correct_identity(row, ev):
    subject, sc = explicit_subject(ev.relative)
    session, sec = explicit_entity(ev.relative, ("ses",))
    from nim_studio.services.imaging_proposal import session_candidate
    if not session and not sec and row["extension"] in {".nii", ".nii.gz", ".json", ".bval", ".bvec"}:
        session, sec = session_candidate(ev.relative)
        if session:
            add_reason(row, f"Session candidate inferred from visit label: {session}. Verify study schedule.")
    task, explicit_task, tc = task_candidate(ev.relative)
    run, rc = explicit_entity(ev.relative, ("run",))
    # For this automated layer, avoid old guesses from unlabelled numeric tokens.
    if sc:
        row["subject"] = "unknown"
        add_reason(row,"Conflicting participant labels; no identity selected.")
    elif subject:
        row["subject"] = subject
        for stale in ("Missing subject ID; please correct before transfer.",
                      "Candidate identifier inferred from filename; confirm participant identity."):
            row["warning"] = row.get("warning", "").replace(stale, "").strip()
        if explicit_entity(ev.relative, ("sub",))[0] != subject:
            add_reason(row, f"Participant candidate from legacy ID label: {subject}; verify aliases.")
    elif "Candidate identifier inferred" in row.get("warning",""):
        row["subject"] = "unknown"
        add_reason(row,"Unlabelled numeric token not treated as a participant ID.")
    if sec:
        row["session"] = ""
        add_reason(row,"Conflicting session labels.")
    elif session:
        row["session"] = session.zfill(2) if session.isdigit() else session
    if tc:
        row["task"] = ""
        add_reason(row,"Multiple task tokens; review.")
    elif task:
        row["task"] = task
        if not explicit_task:
            add_reason(row,f"Task candidate inferred from filename token: {task}.")
    elif not row.get("task") or row["task"] in TASK_ALIASES.values():
        # Discard substring-only guesses from the legacy detector.
        row["task"] = ""
    if rc or (run and not run.isdigit()):
        row["run"] = ""
        add_reason(row,"Conflicting or nonnumeric run label.")
    elif run:
        row["run"] = run.zfill(2)
    return bool(subject and not (sc or sec or tc or rc)), explicit_task


def preserve_original(row, reason):
    row.update(modality="sourcedata/vendor", suffix="vendor", status="review")
    # Keep any source data as exact bytes under its original hierarchy.
    row["detection_rule"] = "automatic original preservation candidate"
    row.pop("target_extension", None)
    add_reason(row,reason)



def acquisition_timestamp(relative):
    name = Path(relative).name
    m = re.search(r"(?<![0-9])(20[0-9]{2})[_-]([A-Za-z]{3})[_-]([0-9]{1,2})[_-]([0-9]{4})(?![0-9])", name)
    if not m:
        return None
    months = {m.lower():i for i,m in enumerate(("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"),1)}
    yy, month, day, time = m.groups()
    try:
        return datetime(int(yy),months[month.lower()],int(day),int(time[:2]),int(time[2:]))
    except (ValueError, KeyError):
        return None


def infer_chronological_runs(rows, evidence, cancelled):
    """Only propose indices for repeated primary recordings with distinct timestamps.

    A timestamp is evidence for sequencing acquisitions, never a participant ID.
    No indices are assigned to auxiliary sidecars or ambiguous duplicate times.
    """
    from nim_studio.services.transformer_scan import check_cancelled
    groups=defaultdict(list)
    for i,r in enumerate(rows):
        check_cancelled(cancelled)
        ev=evidence.get(str(r["source_path"]))
        if (not ev or r["status"]=="excluded" or r["subject"] in UNKNOWN or not r["task"]
                or r["modality"]=="sourcedata/vendor"):
            continue
        primary=(r["suffix"] in {"eeg","meg","ieeg","bold"} and r["extension"] in RAW_EXT - {".vmrk",".eeg",".fdt"}
                 or r["modality"]=="beh" and r["suffix"] in {"beh","events"} and ev.role in {"behavioural table candidate","event table candidate"})
        if primary:
            groups[(r["subject"].casefold(),r["session"].casefold(),r["modality"],r["suffix"],r["task"].casefold())].append(i)
    for indices in groups.values():
        check_cancelled(cancelled)
        if len(indices)<2 or any(rows[i].get("run") for i in indices):
            continue
        times=[acquisition_timestamp(evidence[str(rows[i]["source_path"])].relative) for i in indices]
        if None in times or len(set(times))!=len(indices):
            continue
        for n,(_,i) in enumerate(sorted(zip(times,indices)),1):
            rows[i]["run"]=str(n).zfill(2)
            add_reason(rows[i],"Run index proposed from distinct chronological acquisition timestamps; verify repetition structure.",
                       "automatic chronological run candidate")

def infer_recordings(rows, evidence, cancelled=lambda:False, report=lambda *_:None):
    """First classify individual content, then link records within each subject/session.

    Same acquisition stem or an unambiguous explicit task/run match is used as
    evidence. A tentative host is never treated as proof of synchronization.
    """
    from nim_studio.services.transformer_scan import check_cancelled
    from nim_studio.services.imaging_proposal import imaging_candidate, match_detached_gradients
    flags = {}
    report("Automatically interpreting identities and modalities…",0,len(rows))
    for i,row in enumerate(rows):
        check_cancelled(cancelled)
        ev = evidence.get(str(row["source_path"]))
        if ev is None or row.get("existing_support") or row["status"] == "excluded" or row["modality"] == "dataset" or (row["modality"] == "metadata" and not explicit_subject(ev.relative)[0]):
            continue
        flags[i] = correct_identity(row,ev)
        ext, family = row["extension"],ev.family
        suffix = row["suffix"]
        filename = Path(ev.relative).name
        name = filename[:-len(ext)] if ext else filename
        if ev.role=="conflicting evidence":
            preserve_original(row,"Conflicting header and folder evidence; original retained pending resolution.")
        elif ev.layer=="derived candidate" or (family in {"eeg","meg","eye","beh"} and NON_RECORDING_ENDS.search(name)):
            preserve_original(row,"Processed/auxiliary file candidate; keep original hierarchy, not raw BIDS.")
        elif family=="eye" and (ev.role in {"eye-tracking export","gaze/pupil table"} or ext in {".asc",".edf",".tsv.gz",".json"}):
            directories = [part.lower() for part in Path(ev.relative).parts[:-1]]
            explicit_host = next((part for part in reversed(directories) if part in HOSTS | {"beh"}), "")
            row.update(modality=explicit_host if explicit_host and name.lower().endswith("_physio") else "beh",suffix="physio")
            if explicit_host and name.lower().endswith("_physio"):
                row["explicit_physio_host"] = explicit_host
            recording,_ = explicit_entity(ev.relative,("recording",))
            if not recording:
                side = re.findall(r"(?:^|[_-])(left|right|eye1|eye2|eye3)(?=[_.-]|$)", name, re.I)
                recording = side[0].lower() if len(set(side))==1 and side else "eye1"
            row["recording"] = recording
            add_reason(row,"Eye-tracking physiological candidate; verify recording host, RecordedEye, synchronization and whether signals must be split.")
        elif family=="beh" and (ext in TABLE_EXT | {".xlsx"} or ext==".json"):
            row.update(modality="beh",suffix="events" if ev.role=="event table candidate" or suffix=="events" else "beh")
            add_reason(row,"Behavioural target proposed; event timing and experimental context must be checked.")
        elif family=="eeg":
            if ev.role=="event table candidate" or suffix=="events" and ext in TABLE_EXT | {".json"}:
                row.update(modality="eeg",suffix="events")
                add_reason(row,"EEG events candidate; confirm timing and recording match.")
            elif ev.role=="channel table candidate" or suffix=="channels" and ext in TABLE_EXT | {".json"}:
                row.update(modality="eeg",suffix="channels")
                add_reason(row,"EEG channel metadata candidate.")
            elif ev.role=="electrode table candidate" or suffix=="electrodes" and ext in TABLE_EXT | {".json"}:
                row.update(modality="eeg",suffix="electrodes")
                add_reason(row,"EEG electrode coordinates candidate.")
            elif (suffix=="physio" or name.lower().endswith("_physio")) and ext in {".tsv.gz",".json"}:
                row.update(modality="eeg",suffix="physio")
                recording,_ = explicit_entity(ev.relative,("recording",))
                row["recording"] = recording
                add_reason(row,"Existing EEG physiological stream; verify recording link.")
            elif suffix=="coordsystem" and ext==".json":
                row.update(modality="eeg",suffix="coordsystem")
            elif ext in EEG_EXT | {".fif",".gdf",".cnt",".trc"}:
                if ev.role=="unverified" and ext==".fif":
                    preserve_original(row,"FIFF header not verified; retained as source rather than pretending it is raw EEG.")
                else:
                    row.update(modality="eeg",suffix="eeg")
                    add_reason(row,"Recording candidate from EEG source family; confirm content and linked files.")
            elif ext in {".csv",".txt",".xlsx",".tsv",".tsv.gz",".json",".asc",".mat",".png",".jpg",".log"} and row["modality"] in UNKNOWN:
                preserve_original(row,"Unclassified EEG-associated output; preserve original, not a raw EEG recording.")
        if (ev.role != "conflicting evidence" and ev.layer != "derived candidate"
                and row["modality"] != "sourcedata/vendor"):
            imaging_candidate(row, ev, add_reason)
        if row["modality"] != "sourcedata/vendor":
            project_conversion(row)
        if i%128==0:
            report("Automatically interpreting identities and modalities…",i,len(rows))
    match_detached_gradients(rows,evidence,cancelled)
    infer_chronological_runs(rows,evidence,cancelled)
    # Recording anchors, not every separate EEG binary/JSON companion.
    buckets=defaultdict(list)
    for i,row in enumerate(rows):
        check_cancelled(cancelled)
        if row["status"]=="excluded" or row["subject"] in UNKNOWN:
            continue
        if row["modality"] in HOSTS and row["suffix"] in {"eeg","meg","ieeg","bold"} and row["extension"] in RAW_EXT - {".vmrk",".eeg",".fdt"}:
            if row["modality"]=="func" and row["extension"] not in {".nii",".nii.gz"}:
                continue
            buckets[(row["subject"].casefold(),row["session"].casefold())].append(i)
    report("Matching cross-modality recordings…",0,len(rows))
    for i,row in enumerate(rows):
        check_cancelled(cancelled)
        ev=evidence.get(str(row["source_path"]))
        if not ev or row["status"]=="excluded" or row["subject"] in UNKNOWN:
            continue
        if row["modality"]=="sourcedata/vendor":
            continue
        if ev.family not in {"eye","beh"} or row["suffix"] not in {"physio","beh","events"}:
            continue
        cohort=buckets.get((row["subject"].casefold(),row["session"].casefold()),[])
        if row.get("explicit_physio_host"):
            cohort = [j for j in cohort if rows[j]["modality"]==row["explicit_physio_host"]]
        matched=[]
        task_matches = sum(bool(rows[k]["task"] and rows[k]["task"].casefold()==row["task"].casefold()) for k in cohort) if row["task"] else 0
        row_key = acquisition_key(ev.relative,row["extension"])
        for j in cohort:
            anchor=rows[j]
            ae=evidence.get(str(anchor["source_path"]))
            if ae is None:
                continue
            if row["task"] and anchor["task"] and row["task"].casefold()!=anchor["task"].casefold():
                continue
            if row["run"] and anchor["run"] and row["run"]!=anchor["run"]:
                continue
            same_stem=bool(row_key) and row_key==acquisition_key(ae.relative,anchor["extension"])
            explicit_match=(bool(row["task"] and anchor["task"]) and row["task"].casefold()==anchor["task"].casefold()
                            and bool(row["run"] and anchor["run"]) and row["run"]==anchor["run"])
            unique_task_match=(bool(row["task"] and anchor["task"]) and row["task"].casefold()==anchor["task"].casefold()
                               and not row["run"] and task_matches==1)
            if same_stem or explicit_match or unique_task_match:
                matched.append(j)
        if len(matched)==1:
            anchor=rows[matched[0]]
            for entity in ("task","run"):
                if not row[entity]:
                    row[entity]=anchor[entity]
            row["modality"]=anchor["modality"]
            if ev.family=="beh":
                if ev.role=="event table candidate" or row["suffix"]=="events":
                    row["suffix"]="events"
                else:
                    # An associated non-timed log is not automatically an events table.
                    preserve_original(row,"Behavioural log matches neural acquisition but lacks confirmed event timing; retain original pending event conversion.")
                    continue
            add_reason(row,"Candidate recording link from unique acquisition name/entities; verify time alignment.","automatic cross-modal link")
            project_conversion(row)
        elif ev.family=="eye":
            if row.get("explicit_physio_host"):
                add_reason(row,"Existing explicit physiological host retained; recording match not uniquely established.")
                continue
            modalities={rows[j]["modality"] for j in cohort}
            if len(modalities)==1:
                row["modality"]=next(iter(modalities))
                add_reason(row,"Host modality inferred from same participant/session; exact recording link unresolved.")
            elif not modalities:
                row["modality"]="beh"
                add_reason(row,"No neural recording candidate in this participant/session; standalone behavioural host proposed.")
            else:
                row["modality"]="beh"
                add_reason(row,"Multiple possible neural host modalities; provisional standalone host requires review.")
            project_conversion(row)
        elif cohort:
            add_reason(row,"Neural recordings observed in same participant/session; no unique acquisition link. Behavioural target is provisional.")
        if i%128==0:
            report("Matching cross-modality recordings…",i,len(rows))
    # Only automatically 'ok' names that are supported by explicit labels and
    # a recognized recording header. No heuristic link or conversion approved.
    for i,row in enumerate(rows):
        check_cancelled(cancelled)
        ev=evidence.get(str(row["source_path"]))
        if (ev and flags.get(i)==(True,True) and row["modality"]=="eeg" and row["suffix"]=="eeg"
                and ev.format in {"EDF","BDF"} and ev.role=="recording candidate"
                and row["extension"] in {".edf",".bdf"} and row["subject"] not in UNKNOWN
                and row["task"] and row["run"] and "chronological" not in row.get("detection_rule","") and not any(word in row.get("warning","").lower() for word in ("conflicting","multiple task","nonnumeric"))):
            row["status"]="ok"
            row["confidence"]=95
            row["warning"]="Automatic naming from explicit participant/task/run and recording header. Full dataset/metadata validation still required."
            row["detection_rule"]="automatic header + explicit BIDS entities"
    return rows
