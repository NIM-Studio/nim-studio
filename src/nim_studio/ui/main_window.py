"""Main application window and original initialization sequence."""
from nim_studio.core.compat import QCheckBox, QHBoxLayout, QLabel, QPushButton, QTabWidget, QTimer, QVBoxLayout, QWidget
try:
    from PySide6.QtWidgets import QListWidget
    from PySide6.QtGui import QPixmap
    from PySide6.QtCore import Qt
except ImportError:
    from PySide2.QtWidgets import QListWidget
    from PySide2.QtGui import QPixmap
    from PySide2.QtCore import Qt
from nim_studio.core.constants import APP_NAME, APP_SUBTITLE, APP_VERSION, COPYRIGHT_TEXT
from nim_studio.modules.project_setup.operations import ProjectOperationsMixin
from nim_studio.modules.dataset_setup.operations import DatasetOperationsMixin
from nim_studio.ui.branding import BrandingMixin
from nim_studio.core.preview import PreviewMixin
from nim_studio.ui.start_page import StartPageMixin
from nim_studio.core.resources import ResourceMixin
from nim_studio.core.legal_acceptance import LegalAcceptanceMixin
from nim_studio.ui.dialogs.legal import LegalDialogsMixin
from nim_studio.modules.dataset_setup.view import DatasetViewMixin
from nim_studio.ui.navigation import NavigationMixin
from nim_studio.ui.module_toolbar import ModuleToolbar
from nim_studio.modules.project_setup.view import ProjectViewMixin
from nim_studio.modules.project_setup.architecture import ProjectArchitectureMixin
from nim_studio.modules.dataset_setup.architecture import DatasetArchitectureMixin
from nim_studio.modules.bids_transformer.view import TransformerViewMixin
from nim_studio.modules.bids_transformer.detection import TransformerDetectionMixin
from nim_studio.modules.bids_transformer.transfer import TransformerTransferMixin
from nim_studio.modules.bids_transformer.reporting import TransformerReportingMixin
from nim_studio.modules.metadata_builder.view import MetadataViewMixin
from nim_studio.modules.metadata_builder.extraction import MetadataExtractionMixin
from nim_studio.modules.metadata_builder.generation import MetadataGenerationMixin
from nim_studio.modules.metadata_builder.export import MetadataExportMixin
from nim_studio.modules.data_management.view import DataManagementViewMixin
from nim_studio.modules.data_management.scanner import DataManagementScannerMixin
from nim_studio.modules.data_management.assessment import DataManagementAssessmentMixin
from nim_studio.ui.visualizations.radar_chart import RadarChartMixin
from nim_studio.modules.data_management.reporting import DataManagementReportingMixin
from nim_studio.modules.duplicate_audit.view import DuplicateViewMixin
from nim_studio.modules.duplicate_audit.reporting import DuplicateReportingMixin
from nim_studio.modules.duplicate_audit.scanner import DuplicateScannerMixin
from nim_studio.modules.duplicate_audit.matching import DuplicateMatchingMixin
from nim_studio.modules.duplicate_audit.hashing import DuplicateHashingMixin
from nim_studio.modules.duplicate_audit.quarantine import DuplicateQuarantineMixin
from nim_studio.modules.duplicate_audit.ownership import DuplicateOwnershipMixin
from nim_studio.ui.styles.theme import ThemeMixin
from nim_studio.ui.tutorial_mode import TutorialModeMixin
from nim_studio.ui.processing_status import ProcessingStatus


class NIMStudio(
    QWidget,
    ProjectOperationsMixin,
    DatasetOperationsMixin,
    BrandingMixin,
    PreviewMixin,
    StartPageMixin,
    ResourceMixin,
    LegalAcceptanceMixin,
    LegalDialogsMixin,
    DatasetViewMixin,
    NavigationMixin,
    ProjectViewMixin,
    ProjectArchitectureMixin,
    DatasetArchitectureMixin,
    TransformerViewMixin,
    TransformerDetectionMixin,
    TransformerTransferMixin,
    TransformerReportingMixin,
    MetadataViewMixin,
    MetadataExtractionMixin,
    MetadataGenerationMixin,
    MetadataExportMixin,
    DataManagementViewMixin,
    DataManagementScannerMixin,
    DataManagementAssessmentMixin,
    RadarChartMixin,
    DataManagementReportingMixin,
    DuplicateViewMixin,
    DuplicateReportingMixin,
    DuplicateScannerMixin,
    DuplicateMatchingMixin,
    DuplicateHashingMixin,
    DuplicateQuarantineMixin,
    DuplicateOwnershipMixin,
    ThemeMixin,
    TutorialModeMixin,
):
    def __init__(self, tutorial_owner=None):
        super().__init__()
        self._tutorial_owner = tutorial_owner
        self._tutorial_worker = None
        self._tutorial_window = None

        self.setWindowTitle(f"{APP_NAME} {APP_VERSION} - {APP_SUBTITLE}")
        self.setMinimumSize(1160, 780)

        self.modality_boxes = {}
        self.custom_project_branch_rows = []
        self.custom_json_field_rows = []
        self.imported_subjects = []
        self.dup_candidates = []
        self.last_project_root = None

        self.create_access_readme = QCheckBox()
        self.create_access_readme.setChecked(False)

        self.preview_timer = QTimer()
        self.preview_timer.setSingleShot(True)
        self.preview_timer.timeout.connect(self.refresh_preview)

        self.load_window_icon()

        root_layout = QVBoxLayout(self)
        top_bar = QHBoxLayout()

        self.logo_label = QLabel()
        self.logo_label.setFixedSize(76, 76)
        self.logo_label.setScaledContents(True)
        self.load_logo()

        title = QLabel(APP_SUBTITLE)
        title.setObjectName("TitleLabel")

        subtitle = QLabel(APP_NAME)
        subtitle.setObjectName("SubtitleLabel")

        version_label = QLabel(APP_VERSION)
        version_label.setObjectName("VersionLabel")

        copyright_label = QLabel(COPYRIGHT_TEXT)
        copyright_label.setObjectName("CopyrightLabel")

        title_box = QVBoxLayout()
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        title_box.addWidget(version_label)
        title_box.addWidget(copyright_label)

        self.create_button_top = QPushButton("CREATE STRUCTURE")
        self.create_button_top.setObjectName("CreateButton")
        self.create_button_top.setEnabled(False)
        self.create_button_top.setVisible(False)
        self.create_button_top.clicked.connect(
            self.handle_top_action_button
        )

        top_bar.addWidget(self.logo_label)
        top_bar.addLayout(title_box)
        top_bar.addStretch()

        # ICM logo and theme toggle
        header_controls = QVBoxLayout()
        header_controls.setSpacing(4)

        icm_logo = QLabel()
        icm_logo.setObjectName("ICMHeaderLogo")
        icm_logo.setAccessibleName("Paris Brain Institute")
        icm_logo.setToolTip("Paris Brain Institute (ICM)")
        icm_logo.setAlignment(Qt.AlignCenter)
        icm_logo.setAutoFillBackground(False)
        icm_logo.setAttribute(Qt.WA_TranslucentBackground, True)
        icm_logo.setStyleSheet("""
            QLabel#ICMHeaderLogo {
                background: transparent;
                background-color: transparent;
                border: none;
            }
        """)

        pixmap = QPixmap(
            str(self.get_asset_path("ICM_logo.png"))
        )

        if not pixmap.isNull():
            icm_logo.setPixmap(
                pixmap.scaled(
                    100,
                    29,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
            )
            icm_logo.setFixedSize(106, 35)
            header_controls.addWidget(
                icm_logo, 0, Qt.AlignRight
            )

        header_controls.addWidget(
            self.create_theme_toggle(), 0, Qt.AlignRight
        )

        top_bar.addLayout(header_controls)

        self.tabs = QTabWidget()

        root_layout.addLayout(top_bar)
        navigation_layout = QHBoxLayout()
        self.module_sidebar = QListWidget()
        self.module_sidebar.setObjectName("ModuleSidebar")
        self.module_sidebar.setFixedWidth(200)
        self.tabs.tabBar().hide()
        # Keep the existing sidebar width and styles; only add the bottom toggle.
        sidebar_layout = QVBoxLayout()
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(6)
        sidebar_layout.addWidget(self.module_sidebar, 1)
        self.processing_status = ProcessingStatus(self)
        self.processing_status.cancel.clicked.connect(self.cancel_transformer_operation)
        sidebar_layout.addWidget(self.processing_status)
        self.tutorial_card = self.create_tutorial_control()
        sidebar_layout.addWidget(self.tutorial_card)
        navigation_layout.addLayout(sidebar_layout)
        # A compact shared header above existing module content; sidebar and logos unchanged.
        module_column = QVBoxLayout()
        module_column.setContentsMargins(0, 0, 0, 0)
        module_column.setSpacing(6)
        module_column.addWidget(self.tabs, 1)
        navigation_layout.addLayout(module_column, 1)
        root_layout.addLayout(navigation_layout, 1)

        self.start_tab = QWidget()
        self.project_tab = QWidget()
        self.study_tab = QWidget()
        self.transformer_tab = QWidget()
        self.metadata_tab = QWidget()
        self.data_management_tab = QWidget()
        self.preview_tab = QWidget()
        self.report_tab = QWidget()
        self.duplicate_tab = QWidget()
        # self.catalogue_tab = QWidget()

        self.tabs.addTab(
            self.start_tab,
            "Start"
        )

        self.tabs.addTab(
            self.project_tab,
            "Project Setup"
        )

        self.tabs.addTab(
            self.study_tab,
            "Dataset Setup"
        )

        self.tabs.addTab(
            self.transformer_tab,
            "BIDS Transformer"
        )

        self.tabs.addTab(
            self.metadata_tab,
            "Metadata Builder"
        )

        self.tabs.addTab(
            self.data_management_tab,
            "Data Management"
        )

        self.tabs.addTab(
            self.duplicate_tab,
            "Duplicate Audit"
        )

        # self.tabs.addTab(
        #     self.catalogue_tab,
        #     "Catalogue Builder"
        # )

        for index in range(self.tabs.count()):
            self.module_sidebar.addItem(self.tabs.tabText(index))
        self.module_sidebar.currentRowChanged.connect(self.tabs.setCurrentIndex)
        self.tabs.currentChanged.connect(self.module_sidebar.setCurrentRow)
        self.module_sidebar.setCurrentRow(0)
        self.tabs.currentChanged.connect(self.update_top_action_button)

        self.build_start_tab()
        self.build_project_tab()
        self.build_study_tab()
        self.build_transformer_tab()
        self.build_metadata_tab()
        self.build_data_management_tab()
        self.build_preview_tab()
        self.build_report_tab()
        self.build_duplicate_tab()
        self.module_action_toolbar = ModuleToolbar(self)
        module_column.insertWidget(0, self.module_action_toolbar)
        # self.build_catalogue_tab()

        self.apply_style()
        self.connect_auto_preview()
        QTimer.singleShot(0, self.update_tab_visibility)
        self.schedule_preview()

    def closeEvent(self, event):
        if self._tutorial_owner is not None and not getattr(self, "_tutorial_disposing", False):
            self._tutorial_owner.suspend_tutorial_workspace(self)
            event.ignore()
            return
        if getattr(self, "_transform_busy", False):
            self.cancel_transformer_operation()
            event.ignore()
            return
        if self._tutorial_worker is not None:
            self._tutorial_cancel_requested = True
            self._tutorial_worker.requestInterruption()
            event.ignore()
            return
        duplicate_worker = getattr(self, "dup_worker", None)
        if duplicate_worker is not None and duplicate_worker.isRunning():
            duplicate_worker.requestInterruption()
            event.ignore()
            return
        metadata_worker = getattr(self, "metadata_worker", None)
        if metadata_worker is not None and metadata_worker.isRunning():
            self.metadata_scan_summary_label.setText("Metadata scan is still running. Wait before closing.")
            event.ignore()
            return
        # Never destroy a Qt worker while its local scan is still running.
        worker = getattr(self, "dm_worker", None)
        if worker is not None and worker.isRunning():
            self.dm_summary_label.setText(
                "An assessment is running. Wait for it to finish before closing."
            )
            event.ignore()
            return
        if self._tutorial_owner is None and not self.tutorial_prepare_owner_close():
            event.ignore()
            return
        timer = getattr(self, "dm_refresh_timer", None)
        if timer is not None:
            timer.stop()
        if self._tutorial_owner is not None:
            self._tutorial_owner.tutorial_exit(self)
        super().closeEvent(event)
