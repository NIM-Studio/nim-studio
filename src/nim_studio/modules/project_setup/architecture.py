"""Project preview and export, using the same planning model as creation."""
from .plan import project_plan

class ProjectArchitectureMixin:
    def generate_project_architecture_markdown(self):
        try:
            get_plan = getattr(self, "get_project_plan", None)
            plan = get_plan() if get_plan else project_plan(self.get_root(), self.get_project_branches())
            return plan.preflight().render(limit=None)
        except (ValueError, OSError, AttributeError) as exc:
            return "Project plan unavailable: " + str(exc)

    def export_project_architecture_markdown(self):
        from .preview import export_preview
        self.refresh_project_architecture_preview()
        export_preview(self, self.project_markdown_preview, "project_architecture")

    def export_project_architecture_pdf(self):
        from .preview import export_preview
        self.refresh_project_architecture_preview()
        export_preview(self, self.project_markdown_preview, "project_architecture", pdf=True)
