"""Generate NIM-SYN Lite v0.1.0: original tiny procedural test fixtures.

No human/template data, clinical instruments, or research cohorts are used.
NIfTI volumes are engineering phantoms, not biologically calibrated HC/AD images.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json
import struct
import zipfile

VERSION = "0.1.0"
ARCHIVE = f"nim-syn-lite-v{VERSION}.zip"


def nifti(subject, visit, contrast, frames=1):
    """Little-endian NIfTI-1 single-file, uint16, 16×16×16, 4mm isotropic."""
    h = bytearray(352)
    struct.pack_into("<i", h, 0, 348)
    struct.pack_into("<8h", h, 40, 4 if frames > 1 else 3, 16, 16, 16, frames, 1, 1, 1)
    struct.pack_into("<2h", h, 70, 512, 16)  # uint16
    struct.pack_into("<8f", h, 76, 1, 4, 4, 4, 2 if contrast == "bold" else 1, 1, 1, 1)
    struct.pack_into("<3f", h, 108, 352, 1, 0)
    h[123] = 10  # mm + seconds
    h[148:228] = b"NIM-SYN Lite procedural phantom; NOT clinical data".ljust(80, b" ")
    struct.pack_into("<h", h, 254, 1)
    struct.pack_into("<4f", h, 280, 4, 0, 0, -30)
    struct.pack_into("<4f", h, 296, 0, 4, 0, -30)
    struct.pack_into("<4f", h, 312, 0, 0, 4, -30)
    h[344:348] = b"n+1\0"
    voxels = []
    for frame in range(frames):
        for z in range(16):
            for y in range(16):
                for x in range(16):
                    r = ((x-7.5)/6)**2 + ((y-7.5)/6.7)**2 + ((z-7.5)/6.2)**2
                    level = 0 if r > 1 else (700 if r < .45 else 400)
                    if level:
                        level += (subject * 17 + visit * 9 + x * 7 + y * 13 + z * 3 + frame * 11) % 57
                        if contrast == "flair":
                            level = 1050 - level
                        if contrast == "dwi" and frame:
                            level = int(level * (.65 + .07 * frame))
                    voxels.append(level)
    return bytes(h) + struct.pack(f"<{len(voxels)}H", *voxels)


def table(headers, rows, sep=","):
    result = io.StringIO(newline="")
    writer = csv.writer(result, delimiter=sep, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return result.getvalue().encode()


def json_bytes(data):
    return (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()


def create_contents():
    files, inventory = {}, []
    imaging = {1, 2, 11, 12}
    aliases = {1: "Patient01", 2: "S002", 11: "p11", 12: "SUBJECT_012"}
    def add_image(path, participant, visit, suffix, frames=1, sidecar=None, extra=None):
        rel = "source/" + path
        files[rel] = nifti(participant, visit, suffix, frames)
        session = "BL" if visit == 1 else "M12"
        dtype = {"T1w":"anat", "FLAIR":"anat", "bold":"func", "dwi":"dwi", "epi":"fmap"}[suffix]
        entity = "_task-rest" if suffix == "bold" else ("_dir-PA" if suffix == "epi" else "")
        expected = f"sub-{participant:03d}/ses-{session}/{dtype}/sub-{participant:03d}_ses-{session}{entity}_{suffix}.nii"
        inventory.append((path, f"{participant:03d}", session, suffix, expected, "primary"))
        if sidecar is not None:
            files[rel[:-4]+".json"] = json_bytes(sidecar)
        if extra:
            for extension, content in extra.items():
                files[rel[:-4]+extension] = content
    for i in sorted(imaging):
        alias = aliases[i]
        for v, label in ((1, "first"), (2, "month12")):
            if i in (1, 11):
                path = f"MRI_scans/Structural/T1/{alias}_{label}_MPRAGE.nii"
            elif i == 2:
                path = f"Site_A/{alias}/{'Baseline' if v==1 else 'FollowUp'}/T1_scan.nii"
            else:
                path = f"Hospital_B/{alias}/{'V1' if v==1 else 'M12'}/scan1.nii"
            add_image(path, i, v, "T1w")
    for i in (1,11):
        alias = aliases[i]
        add_image(f"MRI_scans/FLAIR/{alias}_baseline_flair.nii", i, 1, "FLAIR")
        add_image(f"Functional/rest/{alias}/BL/rfMRI.nii", i, 1, "bold", 5,
                  {"TaskName":"rest", "RepetitionTime":2.0} if i == 1 else None)
        add_image(f"Diffusion/DWI/{alias}_first_DTI.nii", i, 1, "dwi", 4,
                  {"PhaseEncodingDirection":"j", "TotalReadoutTime":0.04},
                  {".bval": b"0 1000 1000 1000\n", ".bvec": b"0 1 0 0\n0 0 1 0\n0 0 0 1\n"} if i == 1 else None)
        add_image(f"Diffusion/reverse_PE/{alias}_baseline_PA.nii", i, 1, "epi", 1,
                  {"PhaseEncodingDirection":"j-", "TotalReadoutTime":0.04})
    # Intentional disconnected DWI companions; reference records their association.
    files["source/Scanner_exports/gradients/p11_grad.bval"] = b"0 1000 1000 1000\n"
    files["source/Scanner_exports/gradients/p11_grad.bvec"] = b"0 1 0 0\n0 0 1 0\n0 0 0 1\n"
    original = "MRI_scans/Structural/T1/Patient01_first_MPRAGE.nii"
    duplicate = "Backup/Patient01_MPRAGE_copy.nii"
    files["source/"+duplicate] = files["source/"+original]
    inventory.append((duplicate, "001", "BL", "T1w", "", "intentional exact duplicate; exclude"))
    files["source/Clinical files/subjects.csv"] = table(
        ["subject_id","phenotype","site","age_years","imaging_subset"],
        [(f"{i:03d}", "HC" if i <= 10 else "AD-like", "A" if i % 2 else "B",
          60+(i*3)%23, "yes" if i in imaging else "no") for i in range(1,21)])
    clinical = [(f"{i:03d}", v, 50+(i*7)%21-(3 if i>10 else 0))
                for i in range(1,21) for v in ("BL","M12")]
    files["source/Clinical files/cognition_final.csv"] = table(
        ["subject_id","visit","synthetic_example_score"], clinical)
    files["source/Clinical files/cognition_final_copy.csv"] = files["source/Clinical files/cognition_final.csv"]
    files["reference/expected_imaging.tsv"] = table(
        ["source_relative_path","participant_id","session","suffix","proposed_bids_path","status"], inventory, "\t")
    files["reference/coverage.tsv"] = table(["participant_id","session","coverage"],
        [(f"{i:03d}", v, "imaged" if i in imaging else "clinical-only")
         for i in range(1,21) for v in ("BL","M12")], "\t")
    files["reference/issues.txt"] = (
        "Original, procedural engineering fixture. No clinical calibration.\n"
        "16 primary images and one intentional duplicate; 20 fictional participant records.\n"
        "Resolve cross-site aliases, session labels and modality-first folders manually.\n"
        "Only the documented acquisitions are expected; PET is not included.\n"
        "p11 rest JSON deliberately absent; p11 diffusion gradients in Scanner_exports.\n"
        "Do not fabricate missing acquisition metadata. The reference/ directory is not input.\n"
        "Reverse PE linkage needs further review before claiming BIDS validation.\n"
        "All scores are fictional generic examples, not clinical instruments.\n"
    ).encode()
    files["README.txt"] = (
        "NIM-SYN Lite v0.1.0 — educational software-testing fixture.\n"
        "All images are tiny, procedurally generated valid NIfTI containers, not research-grade MRIs.\n"
        "Phenotype labels are tutorial labels, not clinically modeled disease effects.\n"
        "Use source/ in NIM Studio; reference/ is the exercise answer key.\n"
        "The archive is distributed separately from the software.\n"
    ).encode()
    return files


def build(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(create_contents().items()):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(ARCHIVE))
    options = parser.parse_args()
    digest = build(options.output)
    print(f"{options.output}: {options.output.stat().st_size} bytes, SHA256 {digest}")
