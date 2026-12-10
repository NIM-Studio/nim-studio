import tempfile
import unittest
from pathlib import Path
from nim_studio.modules.project_setup.plan import project_plan, component
from nim_studio.modules.project_setup.operations import ProjectOperationsMixin
from nim_studio.modules.project_setup.profiles import BETA, COMPACT, default_branches, folder_paths, change_path_selection, PRESETS, preset_branches, COMPLETE_PRESET, LEGACY_PRESET, preset_hierarchy, COMPACT_PROFILE, BETA_PROFILE, BIDS_STUDY_REFERENCE
from nim_studio.standards.project_structure import PROJECT_BRANCHES

class ProjectPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "study"

    def test_beta_preserved(self):
        self.assertEqual({k:list(v) for k,v in BETA.items()}, PROJECT_BRANCHES)
        self.assertEqual(default_branches("Beta / original hierarchy"), PROJECT_BRANCHES)

    def test_compact_design_data_roles(self):
        p = project_plan(self.root, default_branches("Compact research package"))
        self.assertIn(("org","design","protocol"), p.directories)
        self.assertNotIn(("design",), p.directories)
        self.assertEqual([x for x in p.directories if x[:1] == ("data",)], [("data",)])
        self.assertIn(("references","atlases"), p.directories)
        self.assertNotIn(("org","design","tasks","scripts"), p.directories)

    def test_org_and_atlas_boundaries(self):
        branches = default_branches(COMPACT_PROFILE)
        self.assertIn("org", branches)
        self.assertNotIn("admin", branches)
        for folder in ("atlases", "templates", "brainmaps", "lookup_tables", "reference_datasets"):
            self.assertIn(folder, branches["references"])
        p = project_plan(self.root, branches, governance=True)
        self.assertIn(("org", "dmp", "data_management_plan_draft.docx"), p.files)
        self.assertIn("tpl-<label>/", "\n".join(BIDS_STUDY_REFERENCE))

    def test_compact_data_is_container_only(self):
        self.assertEqual(COMPACT["data"], ())
        self.assertEqual(default_branches("Compact research package")["data"], [])
        self.assertEqual(tuple(PROJECT_BRANCHES["data"]), BETA["data"])

    def test_bids_reference_is_not_a_creation_plan(self):
        reference = "\n".join(BIDS_STUDY_REFERENCE)
        for term in ("rawbids/", "sourcedata/", "derivatives/", "DatasetType: study"):
            self.assertIn(term, reference)
        plan = project_plan(self.root, preset_branches(COMPACT_PROFILE, "BIDS data only"))
        self.assertEqual(plan.directories, {(), ("data",)})
        self.assertEqual(plan.files, {})

    def test_nested_selection_has_parents(self):
        self.assertEqual(folder_paths(["design/tasks/scripts", "design/tasks"]), ("design", "design/tasks", "design/tasks/scripts"))
        selected = change_path_selection(set(), "design/tasks/scripts", True)
        self.assertEqual(selected, {"design", "design/tasks", "design/tasks/scripts"})
        self.assertEqual(change_path_selection(selected, "design/tasks", False), {"design"})

    def test_custom_path_for_every_beta_branch(self):
        branches = {key: list(children) + ["my_custom/nested"] for key, children in BETA.items()}
        p = project_plan(self.root, branches)
        p.apply()
        for branch in BETA:
            self.assertTrue((self.root / branch / "my_custom/nested").is_dir())
            self.assertIn("my_custom", p.render(limit=None))

    def test_controller_reads_custom_fields_except_data(self):
        class Text:
            def __init__(self, value): self.value = value
            def text(self): return self.value
        class Checked:
            def isChecked(self): return True
        class Card:
            def selected_paths(self): return ["preset"]
        controller = ProjectOperationsMixin()
        controller.project_component_checks = {b: Checked() for b in BETA}
        controller.active_project_cards = {b: Card() for b in BETA}
        controller.project_custom_subfolder_fields = {b: Text("first, nested/second") for b in BETA}
        controller.custom_project_branch_rows = [(None, Text("consortium"), Text("meetings, notes/archive"))]
        branches = controller.get_project_branches()
        for b in BETA:
            self.assertEqual(branches[b], ["preset"] if b == "data" else ["preset", "first", "nested/second"])
        self.assertEqual(branches["consortium"], ["meetings", "notes/archive"])
        plan = project_plan(self.root, branches)
        plan.apply()
        self.assertTrue((self.root / "consortium/notes/archive").is_dir())
        for b in BETA:
            self.assertEqual((self.root / b / "nested/second").is_dir(), b != "data")

    def test_purpose_presets_preserve_hierarchy(self):
        for hierarchy in ("Compact research package", "Beta / original hierarchy"):
            complete = preset_branches(hierarchy, COMPLETE_PRESET)
            self.assertEqual(set(complete), set(default_branches(hierarchy)))
            admin = preset_branches(hierarchy, "Organization only")
            self.assertEqual(set(admin), {"admin","design"} if hierarchy.startswith("Beta") else {"org"})
            self.assertEqual(preset_branches(hierarchy, "BIDS data only"), {"data":[]})
            core = preset_branches(hierarchy, "Core research package (code + data)")
            self.assertEqual(set(core), {"code","data"})
            self.assertEqual(core["data"], [])
        self.assertIn("atlases", default_branches("Compact research package")["references"])
        self.assertIn("brainmaps", default_branches("Compact research package")["references"])
        self.assertNotIn("papers", default_branches("Compact research package")["references"])

    def test_one_selector_legacy_and_purpose(self):
        self.assertEqual(preset_hierarchy(LEGACY_PRESET), BETA_PROFILE)
        self.assertEqual(preset_hierarchy("Custom", BETA_PROFILE), BETA_PROFILE)
        self.assertEqual(preset_hierarchy("Organization only", BETA_PROFILE), COMPACT_PROFILE)
        self.assertEqual(preset_branches(BETA_PROFILE, LEGACY_PRESET), default_branches(BETA_PROFILE))

    def test_preview_creation_match(self):
        p = project_plan(self.root, {"admin":["design/tasks"], "custom":["a/b"]}, readme=True, governance=True)
        p.must_be_new.append(self.root)
        p.preflight()
        self.assertFalse(self.root.exists())
        self.assertIn("data_management_plan_draft.docx", p.render())
        created, _ = p.apply()
        self.assertEqual(set(created), {self.root.joinpath(*x) for x in p.directories | p.files.keys()})

    def test_dmp_docx_is_neutral_and_preserved(self):
        import io
        import zipfile
        from xml.etree import ElementTree as ET
        p = project_plan(self.root, {"admin":[]}, governance=True)
        p.apply()
        path = self.root / "admin/dmp/data_management_plan_draft.docx"
        with zipfile.ZipFile(io.BytesIO(path.read_bytes())) as z:
            self.assertIsNone(z.testzip())
            body = ET.fromstring(z.read("word/document.xml"))
            ns = {"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            text = " ".join(node.text or "" for node in body.findall(".//w:t", ns))
            for term in ("Responsibilities and governance", "Data collection and reuse", "Ethics, privacy", "FAIR data and sharing", "Preservation"):
                self.assertIn(term, text)
            for forbidden in ("Paris Brain Institute", "Institut du Cerveau", "ICM", "CNIL", "@icm"):
                self.assertNotIn(forbidden, text)
            self.assertGreaterEqual(len(body.findall(".//w:tbl", ns)), 8)
            self.assertNotIn(b"Paris Brain Institute", z.read("docProps/core.xml"))
        original = path.read_bytes()
        p.apply()
        self.assertEqual(path.read_bytes(), original)
        self.assertFalse((path.parent / "data_management_plan_draft.md").exists())

    def test_dmp_header_tracks_app_version(self):
        from io import BytesIO
        from zipfile import ZipFile
        from nim_studio.core.constants import APP_VERSION
        from nim_studio.modules.project_setup.dmp_template import dmp_template_bytes
        with ZipFile(BytesIO(dmp_template_bytes())) as actual, ZipFile(
                BytesIO(dmp_template_bytes("v1.0.0"))) as future:
            header = actual.read("word/header1.xml").decode()
            version = "V." + APP_VERSION.lstrip("vV").lstrip(".")
            self.assertIn(f"NIM-Studio {version} - DMP Template", header)
            self.assertIn("NIM-Studio V.1.0.0 - DMP Template",
                          future.read("word/header1.xml").decode())
            self.assertNotIn("__NIM_DMP_VERSION__", header)
            self.assertEqual(actual.read("word/document.xml"), future.read("word/document.xml"))
            self.assertIsNone(actual.testzip())
            self.assertIsNone(future.testzip())

    def test_bundled_word_template_is_reusable(self):
        from io import BytesIO
        from zipfile import ZipFile
        from nim_studio.templates import template_bytes
        from nim_studio.modules.project_setup.dmp_template import dmp_template_bytes
        source = template_bytes("data_management_plan.docx")
        with ZipFile(BytesIO(source)) as template, ZipFile(
                BytesIO(dmp_template_bytes("v1.0.0"))) as generated:
            self.assertIsNone(template.testzip())
            self.assertIn(b"__NIM_DMP_VERSION__", template.read("word/header1.xml"))
            self.assertEqual(template.read("word/document.xml"), generated.read("word/document.xml"))
        self.assertEqual(source, template_bytes("data_management_plan.docx"))
        with self.assertRaises(ValueError):
            template_bytes("../secret.txt")

    def test_existing_is_additive(self):
        self.root.mkdir()
        (self.root/"README.md").write_text("original")
        p = project_plan(self.root, {"analysis":["tables"]}, readme=True)
        p.must_exist.append(self.root)
        _, preserved = p.apply()
        self.assertEqual((self.root/"README.md").read_text(), "original")
        self.assertIn(self.root/"README.md", preserved)
        self.assertTrue((self.root/"analysis/tables").is_dir())

    def test_new_collision(self):
        self.root.mkdir()
        p = project_plan(self.root, {"admin":[]})
        p.must_be_new.append(self.root)
        with self.assertRaises(ValueError):
            p.apply()
        self.assertFalse((self.root/"admin").exists())

    def test_unsafe(self):
        for name in ("..", "C:\\bad", "/escape", "CON", "a/b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                component(name)
        with self.assertRaises(ValueError):
            project_plan(self.root, {"admin":["../escape"]})

    def test_case_collision(self):
        p = project_plan(self.root, {"admin":["Design", "design"]})
        with self.assertRaises(ValueError):
            p.apply()

    def test_file_conflict_no_partial_writes(self):
        self.root.mkdir()
        (self.root/"analysis").write_text("do not remove")
        p = project_plan(self.root, {"admin":[], "analysis":["tables"]})
        with self.assertRaises(ValueError):
            p.apply()
        self.assertFalse((self.root/"admin").exists())

    def test_existing_case_conflict(self):
        self.root.mkdir()
        (self.root/"Admin").mkdir()
        with self.assertRaises(ValueError):
            project_plan(self.root, {"admin":[]}).apply()

    def test_governance_requires_admin(self):
        with self.assertRaises(ValueError):
            project_plan(self.root, {"analysis":[]}, governance=True)

if __name__ == "__main__":
    unittest.main()
