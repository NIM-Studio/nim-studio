"""Read-only, extensible research catalogue. Candidate metadata are not BIDS validation."""
from __future__ import annotations

import csv
import io
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

# Family, status, candidate fields. Only the released BIDS schema may set obligations.
BIDS = "BIDS family (review)"
EXT = "BEP037 draft"
NATIVE = "NIM native"
EXTERNAL = "External standard / NIM"
FAMILIES = {
    "anat": ("Anatomical MRI", BIDS, "Manufacturer ManufacturersModelName MagneticFieldStrength EchoTime RepetitionTime InversionTime FlipAngle MRAcquisitionType VoxelSize ImageShape"),
    "func": ("Functional MRI", BIDS, "TaskName RepetitionTime VolumeTiming EchoTime SliceTiming PhaseEncodingDirection TotalReadoutTime MultibandAccelerationFactor TaskDescription Instructions"),
    "dwi": ("Diffusion MRI", BIDS, "EchoTime PhaseEncodingDirection TotalReadoutTime EffectiveEchoSpacing B0FieldSource GradientFile BValueFile"),
    "fmap": ("Field maps", BIDS, "EchoTime EchoTime1 EchoTime2 Units PhaseEncodingDirection TotalReadoutTime B0FieldIdentifier IntendedFor"),
    "perf": ("Perfusion / ASL", BIDS, "ArterialSpinLabelingType PostLabelingDelay BackgroundSuppression M0Type TotalAcquiredPairs LabelingDuration"),
    "pet": ("PET", BIDS, "TracerName TracerRadionuclide InjectedRadioactivity InjectedRadioactivityUnits TimeZero ScanStart InjectionStart FrameTimesStart FrameDuration ImageDecayCorrected ImageDecayCorrectionTime ReconstructionMethod"),
    "mrs": ("MR spectroscopy", BIDS, "ResonantNucleus SpectrometerFrequency EchoTime RepetitionTime SpectralWidth DwellTime SequenceName"),
    "eeg": ("EEG", BIDS, "SamplingFrequency EEGReference PowerLineFrequency SoftwareFilters HardwareFilters EEGChannelCount RecordingDuration TaskName RecordingType"),
    "meg": ("MEG", BIDS, "SamplingFrequency PowerLineFrequency SoftwareFilters DewarPosition MEGChannelCount DigitizedLandmarks DigitizedHeadPoints RecordingDuration TaskName"),
    "ieeg": ("Intracranial EEG / ECoG / sEEG", BIDS, "SamplingFrequency iEEGReference iEEGGround PowerLineFrequency SoftwareFilters ECOGChannelCount SEEGChannelCount RecordingDuration TaskName"),
    "emg": ("EMG", BIDS, "SamplingFrequency RecordingDuration PowerLineFrequency SoftwareFilters ElectrodePlacement RecordingType Synchronization"),
    "nirs": ("NIRS / fNIRS", BIDS, "SamplingFrequency Wavelengths SourceCount DetectorCount ChannelCount CoordinateSystem RecordingDuration"),
    "micr": ("Microscopy", BIDS, "SampleID PixelSize Magnification Objective Stain AcquisitionMethod ImageShape Channels"),
    "motion": ("Motion tracking", BIDS, "SamplingFrequency TrackingSystemName TrackingSystemDescription CoordinateSystem Units TrackedObjects Synchronization"),
    "physio": ("Physiology / ECG / PPG / respiration / EDA", BIDS, "SamplingFrequency StartTime Columns PhysioType Units SensorPlacement Synchronization"),
    "eyetrack": ("Eye tracking / pupillometry", "BIDS physio (review)", "PhysioType RecordedEye SamplingFrequency StartTime Columns Calibration ScreenSize ViewingDistance"),
    "beh": ("Behavior / tasks / stimulus events", BIDS, "TaskName TaskDescription Instructions Stimulus Response Timing TrialTypes EventDictionary"),
    "phenotype": ("Clinical / neuropsychological assessments", "BIDS phenotype / NIM", "Instrument InstrumentVersion Language ScoringRange Units VisitID AssessmentTiming"),
    "tdcs": ("tDCS / HD-tDCS", EXT, "Method Condition Device Current CurrentUnits Polarity ElectrodeLabels ElectrodeMaterial ElectrodeDimensions Montage Target CoordinateSystem Duration RampUp RampDown PlannedDelivered"),
    "tes": ("tACS / tRNS / other tES", EXT, "Method Condition Device Waveform Amplitude AmplitudeDefinition AmplitudeUnits Frequency FrequencyBand Phase Montage Target Duration PlannedDelivered"),
    "tms": ("TMS / rTMS / TBS", EXT, "Method Condition Device Coil Target Orientation CoordinateSystem PulsePattern Frequency Intensity IntensityReference MotorThresholdDefinition TrainDuration IntertrainInterval Duration PlannedDelivered"),
    "neuromodulation": ("DBS / VNS / FUS / peripheral stimulation", NATIVE, "Method Condition Device Target Contact Transducer Waveform ExposureParameters Units Timing PlannedDelivered"),
    "pharmacology": ("Drug / other interventions", NATIVE, "Intervention Condition Drug Dose DoseUnits Route AdministrationTiming Washout Schedule Adherence PlannedDelivered"),
    "rehab": ("Neurofeedback / rehabilitation / training", NATIVE, "Protocol FeedbackModality Target Task Schedule Device Condition Completion"),
    "ct": ("CT / SPECT / ultrasound / other imaging", NATIVE, "Manufacturer Device Modality AcquisitionGeometry Reconstruction Contrast Tracer Timing SpatialUnits Protocol"),
    "ophthalmic": ("Ophthalmic / retinal imaging", NATIVE, "Device Laterality Protocol SamplingFrequency Calibration Geometry"),
    "cellular": ("Cellular neurophysiology", EXTERNAL, "Device Electrode ProbeGeometry SamplingFrequency Units RecordingDuration StimulusTiming"),
    "optical": ("Optical neurophysiology / optogenetics", EXTERNAL, "Indicator Opsin Excitation Emission FrameRate OpticalPath Synchronization StimulusTiming"),
    "wearables": ("Wearables / ambulatory monitoring", NATIVE, "Device Placement SamplingFrequency Axes Units Interval Clock"),
    "sleep": ("Sleep / polysomnography", NATIVE, "Channels SamplingFrequency SensorPlacement RecordingDuration ScoringSystem ScoringVersion"),
    "biomech": ("Biomechanics / gait", NATIVE, "Device CoordinateSystem TrackedObjects Calibration SamplingFrequency Units Synchronization"),
    "audio_behavior": ("Audio / video / speech", NATIVE, "MediaFormat Codec FrameRate SamplingFrequency Duration Timebase Annotation ConsentRestrictions"),
    "digital": ("Digital phenotyping / mobile / EMA", NATIVE, "AppVersion Schedule Timezone VariableUnits DeviceType Missingness"),
    "clinical": ("Clinical / CRF / diagnosis", "BIDS phenotype / NIM", "Instrument InstrumentVersion DiagnosisDefinition Scale Units VisitID AssessmentTiming"),
    "specimen": ("Biospecimens / biobanking", EXTERNAL, "SampleID AliquotID SampleType CollectionTiming Preparation Preservation Storage Batch AssayID"),
    "genomics": ("Genetics / genomics", EXTERNAL, "SampleID Assay Library Platform ReferenceAssembly ReadLayout Coverage"),
    "transcriptomics": ("Transcriptomics / epigenomics", EXTERNAL, "SampleID Tissue CellType LibraryPreparation Platform Batch Reference"),
    "proteomics": ("Proteomics / metabolomics / biomarkers", EXTERNAL, "SampleID Assay Analyte Specimen Instrument Units DetectionLimits Calibration Preparation Batch QCReference"),
    "histology": ("Histology / pathology / spatial biology", "BIDS microscopy / NIM", "SampleID SlideID Stain Region Preparation SectionThickness Magnification ImageAxes SpatialReference"),
    "preclinical": ("Animal / preclinical research", NATIVE, "Species Strain Age Sex Model Group Intervention Anesthesia Preparation"),
    "environment": ("Environmental / exposure", NATIVE, "Exposure Instrument Units Interval Context"),
    "custom": ("Other / custom research data", NATIVE, "DataType Description SourceFormat Units protocol"),
}
ALIASES = {"tdcs":"tdcs", "hdt dcs":"tdcs","hdtdcs":"tdcs","hd-tdcs":"tdcs", "tacs":"tes", "trns":"tes", "rtms":"tms", "tbs":"tms",
           "ecog":"ieeg","seeg":"ieeg","fnirs":"nirs","spect":"ct","ultrasound":"ct",
           "oct":"ophthalmic","ema":"digital","mobile":"digital","vr":"digital","speech":"audio_behavior",
           "biobank":"specimen","genetics":"genomics","rna-seq":"transcriptomics","metabolomics":"proteomics"}
BIDS_DATATYPES = frozenset("anat func dwi fmap perf pet mrs eeg meg ieeg emg nirs micr motion beh".split())
INTERVENTIONS = {"tdcs","tes","tms","neuromodulation","pharmacology","rehab"}
ASSESSMENTS = {"clinical","phenotype"}
ASSAYS = {"genomics","transcriptomics","proteomics","histology"}
SCOPES = {"derivatives","sourcedata","code","stimuli","phenotype"}
# Restrict automatic header/export candidates to technical metadata. Arbitrary JSON stays source data.
PRIVATE = {"patientname","patientid","patientbirthdate","patientaddress","institutionaddress",
           "institutionname","institutionaldepartmentname","deviceserialnumber","stationname",
           "protocolname","seriesdescription","email","phone","firstname","lastname","fullname","dateofbirth"}

def extension(name):
    name = str(name).lower()
    for ext in (".nii.gz",".tsv.gz",".fastq.gz",".vcf.gz",".ome.tiff",".ome.tif"):
        if name.endswith(ext):
            return ext
    return Path(name).suffix

def classify(relative):
    """Path/extension cues are proposals, never evidence of a clinical/group label."""
    p = Path(relative)
    for folder in reversed(p.parts[:-1]):
        key = folder.lower()
        if key in FAMILIES:
            return key, "folder hint"
        if key in ALIASES:
            return ALIASES[key], "folder hint"
    name = p.name.lower()
    for suffix in ("t1w","t2w","flair","pdw","bold","dwi","phasediff","fieldmap","asl","pet","eeg","meg","ieeg","emg","mrs","nirs","motion","beh","physio"):
        if re.search(r"_"+suffix+r"\.",name):
            return {"t1w":"anat","t2w":"anat","flair":"anat","pdw":"anat","bold":"func","phasediff":"fmap","fieldmap":"fmap","asl":"perf"}.get(suffix,suffix), "filename hint"
    for token in re.split(r"[_ .-]+", name):
        if token in {"tdcs","tacs","trns","tms","rtms","tbs","ecog","seeg","fnirs"}:
            return ALIASES.get(token, token), "filename hint"
    ext = extension(name)
    if ext in {".snirf"}: return "nirs","format hint"
    if ext in {".vcf",".vcf.gz",".fastq",".fastq.gz",".bam",".cram",".fasta"}: return "genomics","format hint"
    if ext in {".wav",".mp3",".mp4",".avi",".mov",".flac"}: return "audio_behavior","format hint"
    # EDF, DICOM, FIF, generic images and NWB can contain several modalities.
    return "custom","unclassified format"

def role(relative):
    ext = extension(relative)
    stem = Path(relative).name.lower()
    if ext in {".json",".bval",".bvec",".vmrk",".fdt"} or any(stem.endswith("_"+k+e) for k in ("channels","events","electrodes","optodes","coordsystem","scans","sessions") for e in (".tsv",".tsv.gz",".json")):
        return "companion/documentation"
    return "file"

@dataclass
class Entry:
    path: str
    size: int
    family: str
    evidence: str
    scope: str
    role: str

def make_entry(relative, size):
    relative = Path(relative).as_posix()
    family, evidence = classify(relative)
    first = relative.split("/")[0]
    return Entry(relative, size, family, evidence, first if first in SCOPES else "selected dataset", role(relative))

def field_names(family):
    return FAMILIES[family][2].split()

def candidate_header(path):
    """Small, read-only adapters. No sample arrays, full signals or identifying header text."""
    path = Path(path)
    ext = extension(path.name)
    fields = {}
    try:
        if ext in {".edf",".bdf"}:
            with path.open("rb") as f:
                h = f.read(256)
                if len(h) != 256: raise ValueError("truncated fixed header")
                channels = int(h[252:256].decode("ascii").strip())
                records = int(h[236:244].decode("ascii").strip())
                duration = float(h[244:252].decode("ascii").strip())
                if not 0 < channels <= 4096 or not 0 < duration < 86400: raise ValueError("invalid EDF/BDF header")
                # Per-channel sample count is the ninth field (after 216 bytes/channel).
                f.seek(256 + channels * 216)
                samples = f.read(channels * 8)
                if len(samples) != channels * 8: raise ValueError("truncated signal header")
                frequencies = [int(samples[i:i+8].decode("ascii").strip())/duration for i in range(0,len(samples),8)]
                if any(not 0 < value < 1e9 for value in frequencies): raise ValueError("invalid sampling rate")
                fields = {"ChannelCount":channels, "ChannelSamplingFrequencies":frequencies}
                if len(set(frequencies)) == 1: fields["SamplingFrequency"] = frequencies[0]
                if records >= 0: fields["RecordingDuration"] = records*duration
            return fields,"EDF/BDF fixed and signal header"
        if ext == ".vhdr":
            with path.open("rb") as f: content = f.read(262144).decode("utf-8-sig",errors="replace")
            for key, value in re.findall(r"^\s*(SamplingInterval|NumberOfChannels)\s*=\s*([^\r\n;]+)",content,re.M|re.I):
                if key.lower()=="samplinginterval" and float(value)>0: fields["SamplingFrequency"]=1e6/float(value)
                if key.lower()=="numberofchannels": fields["ChannelCount"]=int(value)
            return fields,"BrainVision header"
        if ext in {".nii",".nii.gz"}:
            import nibabel as nib
            image=nib.load(str(path)); h=image.header
            fields={"ImageShape":list(image.shape), "VoxelSize":list(map(float,h.get_zooms()[:3])), "SpatialUnits":h.get_xyzt_units()[0]}
            if "_bold." in path.name and len(h.get_zooms())>3:
                scale={"sec":1,"msec":1e-3,"usec":1e-6}.get(h.get_xyzt_units()[1])
                if scale: fields["RepetitionTime"]=float(h.get_zooms()[3])*scale
            # NIfTI-MRS code 44 JSON: only approved spectroscopy attributes.
            for x in h.extensions:
                if x.get_code()==44:
                    try:
                        obj=json.loads(x.get_content())
                        fields.update({k:v for k,v in obj.items() if k in {"ResonantNucleus","SpectrometerFrequency","EchoTime","RepetitionTime"}})
                    except (NotImplementedError,ValueError,TypeError): pass
            return fields,"NIfTI header (no voxel read)"
        if ext in {".dcm",".ima"}:
            import pydicom
            allowed={"Modality":"Modality","Manufacturer":"Manufacturer","ManufacturerModelName":"ManufacturersModelName","MagneticFieldStrength":"MagneticFieldStrength","FlipAngle":"FlipAngle","Rows":"Rows","Columns":"Columns"}
            ds=pydicom.dcmread(str(path),stop_before_pixels=True,specific_tags=list(allowed)+["EchoTime","RepetitionTime","InversionTime"])
            fields={v:str(getattr(ds,k)) for k,v in allowed.items() if hasattr(ds,k)}
            for key in ("EchoTime","RepetitionTime","InversionTime"):
                if hasattr(ds,key): fields[key]=float(getattr(ds,key))/1000
            return fields,"DICOM approved tags (no pixels)"
        if ext in {".tif",".tiff",".ome.tif",".ome.tiff"}:
            import tifffile
            with tifffile.TiffFile(path) as tif:
                series=tif.series[0]; fields={"ImageShape":list(series.shape),"ImageAxes":series.axes,"DataType":str(series.dtype)}
            return fields,"TIFF series metadata (no pixels)"
        if ext in {".snirf",".nwb",".h5",".hdf5"}:
            import h5py
            with h5py.File(path,"r") as f:
                fields={"ContainerFormat":"HDF5","TopLevelGroupCount":len(f)}
            return fields,"HDF5 container structure only"
        if ext in {".tsv",".csv"}:
            with path.open(encoding="utf-8-sig",newline="") as f:
                line=f.readline(65537)
            if len(line)>65536: raise ValueError("header exceeds review limit")
            fields={"Columns":next(csv.reader([line],delimiter="\t" if ext==".tsv" else ","))}
            return fields,"tabular column names only"
        return {},"No automatic reader; manual/import available"
    except ImportError:
        return {},"Optional reader not installed; manual/import available"
    except Exception:
        return {},"Header unavailable or unsupported; manual/import available"

def read_table(path):
    """Read column names and records as strings; preserve identifiers from text files."""
    path=Path(path)
    if path.stat().st_size>32*1024*1024: raise ValueError("Table exceeds 32 MiB import limit")
    if path.suffix.lower()==".xlsx":
        import openpyxl
        wb=openpyxl.load_workbook(path,read_only=True,data_only=True)
        try:
            rows=([str(v) if v is not None else "" for v in row] for row in wb.active.values)
            header=next(rows,[])
            data=list(rows)
        finally: wb.close()
    else:
        with path.open(encoding="utf-8-sig",newline="") as f:
            reader=csv.reader(f,delimiter="\t" if path.suffix.lower()==".tsv" else ",")
            header=next(reader,[]); data=list(reader)
    if not header or any(not x.strip() for x in header) or len(set(header))!=len(header) or any(len(row)!=len(header) for row in data):
        raise ValueError("Expected unique nonempty column names and rectangular rows.")
    return header,[dict(zip(header,row)) for row in data]

def tsv(rows, columns):
    out=io.StringIO(newline="")
    writer=csv.DictWriter(out,fieldnames=columns,delimiter="\t",lineterminator="\n",extrasaction="ignore")
    writer.writeheader(); writer.writerows(rows); return out.getvalue()

def cohort_import(rows, id_column, known_ids):
    result={}; known=set(known_ids)
    for row in rows:
        identifier=row[id_column].strip()
        if not identifier.startswith("sub-"): identifier="sub-"+identifier
        if not re.fullmatch(r"sub-[A-Za-z0-9]+",identifier) or identifier in result:
            raise ValueError("Participant IDs must be unique BIDS labels; check imported identifiers.")
        if identifier not in known: raise ValueError("Unmatched participant ID: "+identifier)
        result[identifier]={k:v for k,v in row.items() if k!=id_column}
    return result

def schema_catalog(path):
    """Official exported schema JSON, metadata definitions only; no selector evaluation."""
    obj=json.loads(Path(path).read_text(encoding="utf-8"))
    definitions=obj.get("objects",{}).get("metadata",{})
    if not isinstance(definitions,dict) or not definitions: raise ValueError("Expected exported BIDS schema JSON with objects.metadata")
    return str(obj.get("bids_version",obj.get("schema_version","unspecified"))), {
        k:v for k,v in definitions.items() if isinstance(v,dict)}


def plan_export_paths(names, review_root, source_root=None, standard=False):
    """Propose new eligible BIDS participant files only; never replace existing files.

    Both companion files must be selected and absent, to avoid a mismatched dictionary.
    All other outputs, including unresolved templates, are review files.
    """
    review_root=Path(review_root).resolve()
    source=Path(source_root).resolve() if source_root else None
    if source and (source==review_root or source in review_root.parents):
        raise ValueError("Choose a review directory outside the selected source dataset.")
    for name in names:
        if Path(name).name!=name or "/" in name or "\\" in name or name in (".",".."):
            raise ValueError("Unsafe export filename")
    planned={name:review_root/name for name in names}
    pair={"participants.tsv","participants.json"}
    if standard and source and pair.issubset(names) and not any((source/name).exists() or (source/name).is_symlink() for name in pair):
        for name in pair: planned[name]=source/name
    return planned
