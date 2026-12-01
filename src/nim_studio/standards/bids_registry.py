BIDS_SUFFIX_REGISTRY = {
    "anat": [
        "T1w", "T2w", "FLAIR", "PDw", "PDT2", "T2star", "FLASH",
        "inplaneT1", "inplaneT2", "angio", "defacemask",
        "MP2RAGE", "MEGRE", "MESE", "MPM", "MTR", "MTS", "VFA",
        "Chimap", "TB1map", "RB1map", "noRF", "UNIT1",
        "T1map", "T2map", "T2starmap", "R1map", "R2map",
        "R2starmap", "PDmap", "M0map", "MTsat", "MWFmap",
        "MTVmap", "T1rho"
    ],
    "func": ["bold", "cbv", "sbref", "events", "physio", "stim"],
    "dwi": [
        "dwi", "bvec", "bval", "ADC", "FA", "S0map", "colFA",
        "expADC", "trace", "tensor", "ODF", "FOD", "peaks",
        "tractography", "connectivity"
    ],
    "fmap": ["phasediff", "phase1", "phase2", "magnitude", "magnitude1", "magnitude2", "fieldmap", "epi"],
    "perf": ["asl", "m0scan", "aslcontext", "perfusion", "cbf", "att", "scrub"],
    "mrs": ["mrs", "mrsi", "svs", "mrsref", "unloc", "fid", "spec", "basis", "quant"],

    "pet": ["pet", "blood", "events", "recording", "trc", "rec", "proc", "suvr", "centiloid"],
    "micr": [
        "micr", "2PE", "BF", "CARS", "CONF", "DIC", "DF", "FLUO",
        "MPE", "NLO", "OCT", "PC", "PLI", "SEM", "SPIM", "SR",
        "TEM", "XPCT", "uCT", "photo", "stain", "chunk"
    ],
    "ct": ["ct", "dicom", "scan", "image"],

    "eeg": ["eeg", "channels", "events", "electrodes", "coordsystem", "photo", "stim"],
    "ieeg": ["ieeg", "channels", "events", "electrodes", "coordsystem", "photo", "stim"],
    "meg": ["meg", "channels", "events", "coordsystem", "headshape", "markers", "photo", "digitizer"],
    "emg": ["emg", "channels", "events"],
    "nirs": ["nirs", "channels", "events", "optodes", "coordsystem"],

    "beh": ["beh", "events", "stim", "responses", "ratings", "questionnaire"],
    "phenotype": ["phenotype", "assessment", "questionnaire", "clinical", "diagnosis", "demographics"],
    "physio": ["physio", "ecg", "resp", "gsr", "eda", "ppg", "hrv", "ibi", "stim", "cardiac", "pulse", "temperature"],
    "eyetrack": ["eyetrack", "gaze", "pupil", "fixations", "saccades", "blinks", "calibration"],
    "motion": ["motion", "tracksys", "channels", "events", "markers", "kinematics", "pose"],
    "wearables": ["wearables", "accelerometer", "gyroscope", "eda", "ibi", "hr", "sleep", "activity", "actigraphy", "steps"],
    "biomech": ["biomech", "kinematics", "markers", "forceplate", "gait", "pose"],
    "ema": ["ema", "survey", "prompt", "response", "daily", "esm", "momentary"],
    "digital": ["digital", "appusage", "screenuse", "typing", "gps", "smartphone", "touchscreen", "keyboard", "passive"],
    "mobile": ["mobile", "app", "gps", "screenuse", "touch", "typing", "smartphone", "notification", "call", "sms"],
    "vr": ["vr", "position", "controller", "headset", "scene", "event", "pose"],
    "audio_behavior": ["audio", "video", "recording", "behavior", "movie", "camera"],
    "speech": ["speech", "voice", "audio", "transcript", "features", "prosody", "phonation"],
}


BIDS_DEFAULT_SUFFIX = {
    "anat": "T1w",
    "func": "bold",
    "dwi": "dwi",
    "fmap": "epi",
    "perf": "asl",
    "mrs": "mrs",

    "pet": "pet",
    "micr": "micr",
    "ct": "ct",

    "eeg": "eeg",
    "ieeg": "ieeg",
    "meg": "meg",
    "emg": "emg",
    "nirs": "nirs",

    "beh": "beh",
    "phenotype": "phenotype",
    "physio": "physio",
    "eyetrack": "eyetrack",
    "motion": "motion",
    "wearables": "wearables",
    "biomech": "biomech",
    "ema": "ema",
    "digital": "digital",
    "mobile": "mobile",
    "vr": "vr",
    "audio_behavior": "audio",
    "speech": "speech",
}


BIDS_EXTENSIONS_BY_DATATYPE = {
    "anat": [".nii", ".nii.gz", ".json"],
    "func": [".nii", ".nii.gz", ".json", ".tsv", ".tsv.gz"],
    "dwi": [".nii", ".nii.gz", ".json", ".bvec", ".bval"],
    "fmap": [".nii", ".nii.gz", ".json"],
    "perf": [".nii", ".nii.gz", ".json", ".tsv", ".tsv.gz"],
    "mrs": [".nii", ".nii.gz", ".json", ".tsv"],

    "pet": [".nii", ".nii.gz", ".json", ".tsv"],
    "micr": [".ome.tif", ".ome.tiff", ".tif", ".tiff", ".png", ".jpg", ".jpeg", ".json", ".tsv"],
    "ct": [".nii", ".nii.gz", ".json", ".dcm"],

    "eeg": [".edf", ".bdf", ".vhdr", ".eeg", ".set", ".json", ".tsv"],
    "ieeg": [".edf", ".vhdr", ".eeg", ".set", ".json", ".tsv"],
    "meg": [".fif", ".ds", ".json", ".tsv"],
    "emg": [".tsv", ".json", ".edf"],
    "nirs": [".snirf", ".json", ".tsv"],

    "beh": [".tsv", ".json", ".csv"],
    "phenotype": [".tsv", ".json", ".csv", ".xlsx"],
    "physio": [".tsv", ".tsv.gz", ".json", ".csv", ".edf"],
    "eyetrack": [".tsv", ".tsv.gz", ".json", ".csv", ".asc"],
    "motion": [".tsv", ".json", ".tsv.gz", ".c3d", ".trc"],
    "wearables": [".tsv", ".tsv.gz", ".json", ".csv", ".parquet"],
    "biomech": [".tsv", ".json", ".csv", ".c3d", ".trc"],
    "ema": [".tsv", ".json", ".csv", ".xlsx"],
    "digital": [".tsv", ".tsv.gz", ".json", ".csv", ".parquet"],
    "mobile": [".tsv", ".tsv.gz", ".json", ".csv", ".parquet"],
    "vr": [".tsv", ".json", ".csv", ".parquet"],
    "audio_behavior": [".wav", ".mp3", ".mp4", ".mov", ".json", ".tsv", ".csv"],
    "speech": [".wav", ".mp3", ".json", ".tsv", ".csv", ".txt"],
}


# ============================================================
# BIDS ROOT-LEVEL STRUCTURES
# Keep this strictly BIDS-root-level.
# Do not repeat subject-level modalities here.
# General project folders belong in PROJECT_BRANCHES / Project tab.
# ============================================================

BIDS_ROOT_SUPPORT_STRUCTURES = {
    "phenotype": "participant-level assessment, questionnaire, clinical, demographic, and survey tables",
    "stimuli": "task stimulus files such as images, audio, video, scripts, or stimulus sets",
    "sourcedata": "untouched source/vendor exports before BIDS conversion or harmonization",
    "derivatives": "processed outputs, pipeline results, models, connectomes, maps, and standardized derivatives",
    "code": "scripts, conversion utilities, pipeline code, and reproducibility files",
}
