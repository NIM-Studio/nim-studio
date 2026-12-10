"""Generate a version-stamped copy of the bundled editable Word DMP."""
from functools import lru_cache
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZipFile

from nim_studio.templates import template_bytes

@lru_cache(maxsize=8)
def _versioned_dmp(version):
    """Stamp the actual application version in the repeating Word page header."""
    raw = template_bytes("data_management_plan.docx")
    label = "V." + str(version).strip().lstrip("vV").lstrip(".")
    target = b"__NIM_DMP_VERSION__"
    stamped = escape(label).encode("utf-8")
    out = BytesIO()
    replaced = 0
    with ZipFile(BytesIO(raw), "r") as source, ZipFile(out, "w") as dest:
        for entry in source.infolist():
            content = source.read(entry.filename)
            if entry.filename.startswith("word/header") and entry.filename.endswith(".xml"):
                replaced += content.count(target)
                content = content.replace(target, stamped)
            dest.writestr(entry, content)
    if replaced != 1:
        raise ValueError("DMP template version header could not be stamped.")
    return out.getvalue()

def dmp_template_bytes(version=None):
    if version is None:
        from nim_studio.core.constants import APP_VERSION
        version = APP_VERSION
    return _versioned_dmp(str(version))
