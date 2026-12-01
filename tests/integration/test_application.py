"""Integration tests for NIM Studio application initialization."""

import pytest

from nim_studio.core.constants import APP_NAME, APP_VERSION
from nim_studio.ui.main_window import NIMStudio


MODULES = [
    ("Project Setup", "enable_project_builder"),
    ("Dataset Setup", "enable_study_builder"),
    ("BIDS Transformer", "enable_bids_transformer"),
    ("Metadata Builder", "enable_metadata_builder"),
    ("Data Management", "enable_data_management"),
    ("Duplicate Audit", "enable_duplicate_audit"),
]


@pytest.fixture
def studio(qtbot):
    window = NIMStudio()
    qtbot.addWidget(window)

    yield window

    window.preview_timer.stop()
    window.close()


def test_application_initialization(studio):
    assert APP_NAME in studio.windowTitle()
    assert APP_VERSION in studio.windowTitle()
    assert studio.minimumWidth() >= 1160
    assert studio.minimumHeight() >= 780


def test_registered_modules(studio):
    labels = [
        studio.tabs.tabText(i)
        for i in range(studio.tabs.count())
    ]

    assert labels == [
        "Start",
        "Project Setup",
        "Dataset Setup",
        "BIDS Transformer",
        "Metadata Builder",
        "Data Management",
        "Duplicate Audit",
    ]


def test_initial_application_state(studio):
    assert studio.imported_subjects == []
    assert studio.dup_candidates == []
    assert studio.last_project_root is None


@pytest.mark.parametrize("label, control", MODULES)
def test_module_visibility(studio, label, control):
    checkbox = getattr(studio, control)

    index = next(
        i for i in range(studio.tabs.count())
        if studio.tabs.tabText(i) == label
    )

    checkbox.setChecked(True)
    studio.update_tab_visibility()

    assert studio.tabs.isTabVisible(index)

    checkbox.setChecked(False)
    studio.update_tab_visibility()

    assert not studio.tabs.isTabVisible(index)


@pytest.mark.parametrize("label, control", MODULES)
def test_module_navigation(studio, label, control):
    getattr(studio, control).setChecked(True)

    studio.update_tab_visibility()

    index = next(
        i for i in range(studio.tabs.count())
        if studio.tabs.tabText(i) == label
    )

    studio.tabs.setCurrentIndex(index)

    assert studio.tabs.currentIndex() == index
    assert studio.tabs.tabText(index) == label


def test_application_logo(studio):
    pixmap = studio.logo_label.pixmap()

    assert pixmap is not None
    assert not pixmap.isNull()
