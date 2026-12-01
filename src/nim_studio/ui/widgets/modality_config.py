from nim_studio.core.compat import QCheckBox, QGridLayout, QGroupBox, QLabel, QLineEdit, QSpinBox
from nim_studio.standards.bids_modalities import BIDS_SUBJECT_LEVEL_DATATYPES


class ModalityConfigBox(QGroupBox):
    def __init__(self, modality_key, modality_label, parent=None):
        super().__init__(modality_label, parent)
        self.modality_key = modality_key

        layout = QGridLayout()

        self.create_subject_folders = QCheckBox("Create subject-level folders for this modality")
        self.create_subject_folders.setChecked(modality_key in BIDS_SUBJECT_LEVEL_DATATYPES)

        self.custom_subjects = QCheckBox("Use custom subject count for this modality")
        self.subject_count = QSpinBox()
        self.subject_count.setMinimum(1)
        self.subject_count.setMaximum(100000)
        self.subject_count.setValue(1)
        self.subject_count.setEnabled(False)

        self.custom_subjects.stateChanged.connect(
            lambda: self.subject_count.setEnabled(self.custom_subjects.isChecked())
        )

        self.task = QLineEdit()
        self.task.setPlaceholderText("task label, e.g. rest, nback, memory")

        self.acq = QLineEdit()
        self.acq.setPlaceholderText("acq label, e.g. 7T, highres, tracer")

        self.run_count = QSpinBox()
        self.run_count.setMinimum(1)
        self.run_count.setMaximum(1000)
        self.run_count.setValue(1)

        self.extra_entities = QLineEdit()
        self.extra_entities.setPlaceholderText("optional custom entities, e.g. rec-v1 desc-preproc")

        layout.addWidget(self.create_subject_folders, 0, 0, 1, 2)
        layout.addWidget(self.custom_subjects, 1, 0)
        layout.addWidget(self.subject_count, 1, 1)
        layout.addWidget(QLabel("task-"), 2, 0)
        layout.addWidget(self.task, 2, 1)
        layout.addWidget(QLabel("acq-"), 3, 0)
        layout.addWidget(self.acq, 3, 1)
        layout.addWidget(QLabel("Runs"), 4, 0)
        layout.addWidget(self.run_count, 4, 1)
        layout.addWidget(QLabel("Extra entities"), 5, 0)
        layout.addWidget(self.extra_entities, 5, 1)

        self.setLayout(layout)

    def apply_global_entities(self, task, acq, runs, extra):
        self.task.setText(task)
        self.acq.setText(acq)
        self.run_count.setValue(max(1, runs))
        self.extra_entities.setText(extra)

    def get_config(self):
        return {
            "modality": self.modality_key,
            "create_subject_folders": self.create_subject_folders.isChecked(),
            "custom_subjects": self.custom_subjects.isChecked(),
            "subject_count": self.subject_count.value(),
            "task": self.task.text().strip(),
            "acq": self.acq.text().strip(),
            "runs": self.run_count.value(),
            "extra_entities": self.extra_entities.text().strip()
        }
