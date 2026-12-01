from pathlib import Path


def create_directory_structure(base_dir, project_name, n_subjects, modalities):
    project_dir = Path(base_dir) / project_name
    project_dir.mkdir(exist_ok=True)

    for i in range(1, n_subjects + 1):
        sub_id = f"sub-{i:03d}"

        for modality in modalities:
            path = project_dir / sub_id / "ses-01" / modality
            path.mkdir(parents=True, exist_ok=True)

    for folder in ["code", "derivatives", "metadata", "docs"]:
        (project_dir / folder).mkdir(exist_ok=True)

    return project_dir