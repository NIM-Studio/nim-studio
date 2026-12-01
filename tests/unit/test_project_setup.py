"""Regression tests for project architecture generation."""

from nim_studio.modules.project_setup.architecture import (
    ProjectArchitectureMixin,
)


class SyntheticProject(ProjectArchitectureMixin):

    def __init__(self, root, branches):
        self.root = root
        self.branches = branches

    def get_root(self):
        return self.root

    def get_project_branches(self):
        return self.branches


def test_project_architecture(tmp_path):
    root = tmp_path / "synthetic_project"

    project = SyntheticProject(
        root,
        {
            "data": ["raw", "derivatives"],
            "code": ["scripts"],
            "documentation": [],
        },
    )

    result = project.generate_project_architecture_markdown()

    assert result.startswith("# synthetic_project")
    assert str(root) in result

    for folder in (
        "data/",
        "raw/",
        "derivatives/",
        "code/",
        "scripts/",
        "documentation/",
    ):
        assert folder in result

    assert not root.exists()


def test_empty_project_architecture(tmp_path):
    root = tmp_path / "empty_project"
    project = SyntheticProject(root, {})

    result = project.generate_project_architecture_markdown()

    assert "empty_project/" in result
    assert str(root) in result
    assert not root.exists()
