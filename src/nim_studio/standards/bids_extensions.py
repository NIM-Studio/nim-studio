# ============================================================
# BIDS/BEP REGISTRY
# Keep all BEP logic, but mark whether an item should be shown
# in the extension selector.
#
# Core modality BEPs are kept for routing/metadata logic but hidden
# from the extension UI to avoid duplicate EEG/PET/MRS/etc.
# ============================================================

BEP_REGISTRY = {
    # ---------------- MRI extensions ----------------
    "BEP001": {"status": "merged", "title": "qMRI", "content": "raw", "routes": ["anat"], "folders": [], "ui_group": "MRI extensions", "show_in_extensions": True},
    "BEP004": {"status": "draft", "title": "Susceptibility Weighted Imaging", "content": "raw", "routes": ["anat", "fmap"], "folders": [], "ui_group": "MRI extensions", "show_in_extensions": True},
    "BEP033": {"status": "draft", "title": "Advanced Diffusion Weighted Imaging", "content": "raw", "routes": ["dwi"], "folders": [], "ui_group": "MRI extensions", "show_in_extensions": True},

    # ---------------- Core modality standards: keep for logic, hide from extension UI ----------------
    "BEP005": {"status": "merged", "title": "ASL", "content": "raw", "routes": ["perf"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP006": {"status": "merged", "title": "EEG", "content": "raw", "routes": ["eeg"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP008": {"status": "merged", "title": "MEG", "content": "raw", "routes": ["meg"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP009": {"status": "merged", "title": "PET", "content": "raw", "routes": ["pet"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP010": {"status": "merged", "title": "iEEG", "content": "raw", "routes": ["ieeg"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP020": {"status": "merged", "title": "Eye Tracking", "content": "raw", "routes": ["eyetrack", "beh"], "folders": ["sourcedata"], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP022": {"status": "merged", "title": "MRS", "content": "raw", "routes": ["mrs"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP029": {"status": "merged", "title": "Motion", "content": "raw", "routes": ["motion"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP030": {"status": "merged", "title": "NIRS", "content": "raw", "routes": ["nirs"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP031": {"status": "merged", "title": "Microscopy", "content": "raw", "routes": ["micr"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},
    "BEP042": {"status": "merged", "title": "Electromyography", "content": "raw", "routes": ["emg"], "folders": [], "ui_group": "Core modality standards", "show_in_extensions": False},

    # ---------------- Derivatives and model standards ----------------
    "BEP002": {"status": "merged", "title": "Stats model", "content": "file format", "routes": ["derivatives", "model"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP003": {"status": "merged", "title": "Common derivatives", "content": "derivative", "routes": ["derivatives"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP011": {"status": "proposed", "title": "Structural preprocessing derivatives", "content": "derivative", "routes": ["anat", "derivatives"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP012": {"status": "proposed", "title": "Functional preprocessing derivatives", "content": "derivative", "routes": ["func", "derivatives"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP014": {"status": "draft", "title": "Affine transformations and nonlinear field warps", "content": "derivative", "routes": ["derivatives", "xfm"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP016": {"status": "draft", "title": "Diffusion weighted imaging derivatives", "content": "derivative", "routes": ["dwi", "derivatives"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP021": {"status": "draft", "title": "Common electrophysiological derivatives", "content": "derivative", "routes": ["eeg", "meg", "ieeg", "derivatives"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP023": {"status": "draft", "title": "PET preprocessing derivatives", "content": "derivative", "routes": ["pet", "derivatives"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP034": {"status": "proposed", "title": "Computational modeling", "content": "derivative metadata", "routes": ["model", "derivatives"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP035": {"status": "draft", "title": "Mega-analyses", "content": "derivative", "routes": ["derivatives", "mega"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP038": {"status": "merged", "title": "Atlases", "content": "derivatives", "routes": ["derivatives", "atlas"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP041": {"status": "draft", "title": "Statistical Model Derivatives", "content": "derivative", "routes": ["derivatives", "model"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},
    "BEP046": {"status": "draft", "title": "Tractography", "content": "derivative", "routes": ["dwi", "tractography", "derivatives"], "folders": ["derivatives"], "ui_group": "Derivatives and models", "show_in_extensions": True},

    # ---------------- Connectivity and networks ----------------
    "BEP017": {"status": "draft", "title": "Connectivity schema", "content": "derivative", "routes": ["connectivity", "derivatives"], "folders": ["derivatives"], "ui_group": "Connectivity and networks", "show_in_extensions": True},
    "BEP039": {"status": "draft", "title": "Dimensionality reduction-based networks", "content": "raw", "routes": ["networks", "derivatives"], "folders": ["derivatives"], "ui_group": "Connectivity and networks", "show_in_extensions": True},

    # ---------------- Metadata, terminology, and provenance ----------------
    "BEP007": {"status": "merged", "title": "HED", "content": "raw metadata", "routes": ["events", "beh", "eeg", "ieeg", "meg"], "folders": [], "ui_group": "Metadata, terminology, and provenance", "show_in_extensions": True},
    "BEP027": {"status": "merged", "title": "Execution", "content": "metadata", "routes": ["code", "derivatives"], "folders": ["code", "derivatives"], "ui_group": "Metadata, terminology, and provenance", "show_in_extensions": True},
    "BEP028": {"status": "proposed", "title": "Provenance", "content": "metadata", "routes": ["code", "derivatives", "metadata"], "folders": ["code", "derivatives"], "ui_group": "Metadata, terminology, and provenance", "show_in_extensions": True},
    "BEP043": {"status": "draft", "title": "BIDS Term Mapping", "content": "metadata", "routes": ["metadata", "code"], "folders": ["code"], "ui_group": "Metadata, terminology, and provenance", "show_in_extensions": True},

    # ---------------- Phenotype, clinical, population, and omics ----------------
    "BEP018": {"status": "merged", "title": "Genetic", "content": "raw", "routes": ["phenotype", "genetic"], "folders": ["phenotype"], "ui_group": "Phenotype, clinical, population, and omics", "show_in_extensions": True},
    "BEP025": {"status": "draft", "title": "Medical Imaging Population Data Structure", "content": "raw metadata", "routes": ["mids", "phenotype", "sourcedata"], "folders": ["phenotype", "sourcedata"], "ui_group": "Phenotype, clinical, population, and omics", "show_in_extensions": True},
    "BEP036": {"status": "proposed", "title": "Phenotypic Data Guidelines", "content": "raw", "routes": ["phenotype"], "folders": ["phenotype"], "ui_group": "Phenotype, clinical, population, and omics", "show_in_extensions": True},

    # ---------------- Experimental and specialized data ----------------
    "BEP024": {"status": "draft", "title": "Computed Tomography scan", "content": "raw", "routes": ["ct", "sourcedata"], "folders": ["sourcedata"], "ui_group": "Experimental and specialized data", "show_in_extensions": True},
    "BEP026": {"status": "draft", "title": "Microelectrode Recordings", "content": "raw", "routes": ["microelectrode"], "folders": ["sourcedata"], "ui_group": "Experimental and specialized data", "show_in_extensions": True},
    "BEP032": {"status": "proposed", "title": "Microelectrode electrophysiology", "content": "raw", "routes": ["microelectrode", "ieeg"], "folders": ["sourcedata"], "ui_group": "Experimental and specialized data", "show_in_extensions": True},
    "BEP037": {"status": "draft", "title": "Non-Invasive Brain Stimulation", "content": "raw", "routes": ["stimulation", "sourcedata"], "folders": ["sourcedata"], "ui_group": "Experimental and specialized data", "show_in_extensions": True},
    "BEP040": {"status": "draft", "title": "Functional Ultrasound", "content": "raw", "routes": ["ultrasound", "sourcedata"], "folders": ["sourcedata"], "ui_group": "Experimental and specialized data", "show_in_extensions": True},
    "BEP044": {"status": "proposed", "title": "Stimuli", "content": "raw", "routes": ["stimuli", "events", "beh"], "folders": ["stimuli"], "ui_group": "Experimental and specialized data", "show_in_extensions": True},
    "BEP045": {"status": "proposed", "title": "Physio", "content": "raw", "routes": ["physio", "func", "beh"], "folders": ["sourcedata"], "ui_group": "Experimental and specialized data", "show_in_extensions": True},
    "BEP047": {"status": "proposed", "title": "Behavioral audio/video recordings", "content": "raw", "routes": ["beh", "audio_behavior", "video"], "folders": ["sourcedata"], "ui_group": "Experimental and specialized data", "show_in_extensions": True},
}

DERIVATIVE_BEP_FOLDERS = {
    "BEP011": {"title": "Structural preprocessing derivatives", "folder": "structural_preproc"},
    "BEP012": {"title": "Functional preprocessing derivatives", "folder": "functional_preproc"},
    "BEP014": {"title": "Affine transformations and nonlinear field warps", "folder": "transforms"},
    "BEP016": {"title": "Diffusion weighted imaging derivatives", "folder": "diffusion"},
    "BEP017": {"title": "Connectivity schema", "folder": "connectivity"},
    "BEP021": {"title": "Common electrophysiological derivatives", "folder": "electrophysiology"},
    "BEP023": {"title": "PET preprocessing derivatives", "folder": "pet_preproc"},
    "BEP034": {"title": "Computational modeling", "folder": "models"},
    "BEP035": {"title": "Mega-analyses", "folder": "mega_analysis"},
    "BEP038": {"title": "Atlases", "folder": "atlases"},
    "BEP041": {"title": "Statistical model derivatives", "folder": "statistical_models"},
    "BEP046": {"title": "Tractography", "folder": "tractography"},
}
