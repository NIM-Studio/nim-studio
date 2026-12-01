# ============================================================
# PROJECT-LEVEL ORGANIZATION
# Belongs under the Project tab, not under BIDS structure.
# Users can still add additional custom folders elsewhere through
# a comma-separated custom folder field.
# ============================================================

PROJECT_BRANCHES = {
    "admin": ["recruitment", "ethics", "dmp", "preregistration", "protocol", "budget", "team", "communication"],
    "design": ["protocol", "tasks", "stimuli", "instruments", "case_report_forms"],
    "code": ["pipelines", "scripts", "notebooks", "configs", "temp", "archive"],
    "data": ["sourcedata", "raw", "derivatives", "metadata", "qc", "logs"],
    "analysis": ["exploratory", "confirmatory", "models", "statistics", "figures", "tables", "temp", "final"],
    "manuscript": ["drafts", "submissions", "cover_letters", "reviews", "responses", "literature", "figures", "tables"],
    "references": ["atlases", "templates", "documentation", "standards", "papers"]
}
