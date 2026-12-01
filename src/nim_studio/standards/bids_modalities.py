# ============================================================
# CORE MODALITIES
# Ordered and grouped for UI rendering.
# These are the primary BIDS/NIM data modality selections.
# ============================================================

BIDS_MODALITIES = {
    # ---------------- MRI ----------------
    "anat": "MRI anatomical / anat (T1w, T2w, FLAIR, PDw, MP2RAGE, MEGRE, MPM, qMRI maps)",
    "func": "Functional MRI / func (BOLD, CBV, SBRef, events, physio, stim)",
    "dwi": "Diffusion MRI / dwi (DWI, bvec, bval, ADC, FA, tensor, ODF, FOD, tractography)",
    "fmap": "Field maps / fmap (phasediff, phase, magnitude, fieldmap, EPI)",
    "perf": "Perfusion imaging / perf (ASL, M0 scan, CBF, ATT, perfusion maps)",
    "mrs": "MR spectroscopy / mrs (MRS, MRSI, SVS, FID, spectra, basis, quantification)",

    # ---------------- Nuclear imaging ----------------
    "pet": "PET / pet (PET images, blood data, tracer metadata, SUVR, Centiloid)",
    # ---------------- Microscopy ----------------
    "micr": "Microscopy / micr (2PE, BF, CARS, CONF, DIC, FLUO, OCT, SEM, TEM, uCT)",
    # ---------------- X-Ray imaging ----------------
    "ct": "Computed tomography / ct (CT and clinical structural imaging source exports)",

    # ---------------- Electrophysiology ----------------
    "eeg": "EEG / eeg (recordings, channels, events, electrodes, coordinates)",
    "ieeg": "iEEG / ieeg (intracranial EEG, channels, events, electrodes, coordinates)",
    "meg": "MEG / meg (recordings, channels, headshape, markers, digitizer)",
    "emg": "Electromyography / emg (EMG recordings, channels, events)",
    "nirs": "Near-infrared spectroscopy / nirs (NIRS recordings, channels, optodes, coordinates)",
    "physio": "Physiological streams / physio (ECG, respiration, GSR/EDA, PPG, HRV, pulse, temperature)",

    # ---------------- Behavioral, clinical, sensors, and digital ----------------
    "beh": "Behavioral / beh (events, responses, ratings, questionnaires, task behavior)",
    "phenotype": "Phenotype / phenotype (assessments, diagnosis, demographics, clinical tables)",
    "eyetrack": "Eye tracking / eyetrack (gaze, pupil, fixations, saccades, blinks, calibration)",
    "motion": "Motion tracking / motion (tracking systems, markers, kinematics, pose)",
    "wearables": "Wearable sensors / wearables (accelerometer, gyroscope, EDA, HR, sleep, actigraphy, steps)",
    "biomech": "Biomechanics / biomech (kinematics, markers, force plates, gait, pose)",
    "ema": "Ecological momentary assessment / ema (EMA, ESM, surveys, prompts, daily responses)",
    "digital": "Digital phenotyping / digital (app usage, screen use, typing, GPS, passive sensing)",
    "mobile": "Mobile app data / mobile (app logs, GPS, screen use, touch, notifications, calls, SMS)",
    "vr": "Virtual reality / vr (position, controller, headset, scene, events, pose)",
    "audio_behavior": "Behavioral audio/video / audio_behavior (audio, video, recordings, camera, behavior)",
    "speech": "Speech and voice / speech (speech, voice, transcripts, acoustic features, prosody, phonation)",
}


BIDS_SUBJECT_LEVEL_DATATYPES = {
    "anat", "func", "dwi", "fmap", "perf", "mrs",
    "pet", "micr", "ct",
    "eeg", "ieeg", "meg", "emg", "nirs",
    "beh", "physio", "eyetrack", "motion", "wearables", "biomech",
    "ema", "digital", "mobile", "vr", "audio_behavior", "speech"
}


BIDS_ROOT_LEVEL_DATATYPES = {
    "phenotype"
}


BIDS_TRANSFORMER_DETECTION_MODES = [
    "Auto detect all",
    "anat", "func", "dwi", "fmap", "perf", "mrs",
    "pet", "micr", "ct",
    "eeg", "ieeg", "meg", "emg", "nirs",
    "beh", "phenotype", "physio", "eyetrack", "motion", "wearables", "biomech",
    "ema", "digital", "mobile", "vr", "audio_behavior", "speech",
    "sourcedata/vendor"
]
