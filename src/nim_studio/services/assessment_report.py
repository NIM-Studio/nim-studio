"""Shared visual report renderer and privacy-conscious snapshot exports."""
import csv
import html
import json
from collections import Counter
from pathlib import Path

from nim_studio.services.assessment import ratio


def format_ratio(metric):
    p = metric["percent"]
    return "Not assessed" if p is None else f"{p:g}% ({metric['numerator']}/{metric['denominator']})"


def report_data(snapshot, comparison, detailed=False):
    """Return an export-safe snapshot; paths are omitted unless explicitly requested."""
    aliases = {}
    ids = {}

    def clean(f):
        location = f["location"]
        if location and not detailed:
            location = aliases.setdefault(location, f"Item {len(aliases) + 1}")
        record = dict(f)
        if not detailed and f["source"] == "official validator":
            record["rule"] = f["rule"].split(":", 1)[0]
            record["message"] = "Reference validator reported " + record["rule"] + "."
        return {**record, "id": f["id"] if detailed else ids.setdefault(f["id"], f"Finding {len(ids) + 1}"),
                "location": location, "affects": f["affects"] if detailed else []}

    compare = {k: [clean(f) for f in comparison[k]] for k in ("resolved", "new", "persistent", "unverified")}
    compare["comparable"] = comparison["comparable"]
    if comparison["comparable"]:
        for key in ("baseline_counts", "current_counts", "verified_resolved_rate"):
            compare[key] = comparison[key]
    return {
        "schema_version": snapshot["schema_version"], "software_version": snapshot["software_version"], "timestamp": snapshot["timestamp"],
        "dataset": snapshot["root"] if detailed else "Selected dataset",
        "manifest": snapshot["manifest"] if detailed else ("Confirmed manifest" if snapshot["manifest"] else None),
        "inventory": snapshot["inventory"], "validator": snapshot["validator"],
        "fair": snapshot["fair"], "gdpr": snapshot["gdpr"], "quality": snapshot["quality"],
        "findings": [clean(f) for f in snapshot["findings"]], "comparison": compare,
        "truncated": snapshot["truncated"], "detailed_paths": detailed,
        "scope": "Local selected folder; hidden and symlinked entries excluded from NIM inventory.",
        "limitations": "FAIR is a limited NIM evidence subset, not a complete RDA assessment. "
                       "GDPR screening is not a legal compliance or anonymization certification. "
                       "Availability is measured at the datatype level, not scientific imaging quality."
    }


def report_html(data):
    e = lambda x: html.escape(str(x))
    counts = Counter(f["severity"] for f in data["findings"])
    cmp = data["comparison"]
    rows = []
    for f in data["findings"]:
        color = {"error": "#a52d39", "warning": "#996616", "review": "#996616"}.get(f["severity"], "#657184")
        rows.append(f"<tr><td style='color:{color}'><b>{e(f['severity'].upper())}</b></td>"
                    f"<td>{e(f['framework'])}<br><small>{e(f['rule'])}</small></td>"
                    f"<td><b>{e(f['message'])}</b><br>{e(f['location'] or 'Dataset')}</td>"
                    f"<td>{e(f['action'])}<br><small>{e(f['source'])}</small></td></tr>")
    resolved = "".join(f"<li>{e(f['rule'])} · {e(f['location'] or 'Dataset')}</li>" for f in cmp["resolved"])
    fair = "".join(f"<tr><td>{e(k)}</td><td>{e(format_ratio(v['satisfaction']))}</td>"
                   f"<td>{e(format_ratio(v['assessment_coverage']))}</td></tr>" for k, v in data["fair"].items())
    validator = data["validator"]
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>NIM Studio assessment</title>
<style>body{{font-family:Arial,sans-serif;color:#202b3a;background:white;font-size:11pt;line-height:1.45}}
h1{{color:#164971;font-size:25pt}} h2{{color:#164971;font-size:15pt;margin-top:24px}}
table{{width:100%;border-collapse:collapse}}td,th{{padding:8px;border-bottom:1px solid #cbd5e1;text-align:left;vertical-align:top}}
th{{background:#edf2f7;color:#34465a}} small{{color:#516171}} .note{{background:#edf2f7;padding:10px}} a{{color:#164971}}
</style></head><body><small>NIM STUDIO / RESEARCH DATA ASSESSMENT</small><h1>Dataset assessment &amp; findings</h1>
<p>{e(data['dataset'])} · {e(data['timestamp'])} · NIM Studio {e(data['software_version'])}</p><p class="note">{e(data['scope'])}<br>{e(data['limitations'])}
{'<br>Finding list truncated: counts may be incomplete.' if data['truncated'] else ''}</p>
<table><tr><th>Errors</th><th>Warnings</th><th>Review required</th><th>Resolved since baseline</th></tr>
<tr><td><h2>{counts['error']}</h2></td><td><h2>{counts['warning']}</h2></td><td><h2>{counts['review']}</h2></td>
<td><h2>{len(cmp['resolved']) if cmp['comparable'] else 'N/A'}</h2></td></tr></table>
<h2>BIDS reference validator</h2><p><b>{e(validator['status'].replace('_',' '))}</b> · version {e(validator['version'] or 'unknown')}<br>{e(validator['detail'])}</p>
<p>Official issue records: {e(validator.get('counts', {}))}. Distinct inventory error locations: {validator.get('distinct_inventory_error_locations', 0)}. No official compliance percentage.</p>
<h2>FAIR evidence indicators (limited subset)</h2><table><tr><th>Principle</th><th>Satisfied applicable criteria</th><th>Assessment coverage</th></tr>{fair}</table>
<h2>GDPR-aware privacy screening</h2><p>Screening coverage: {e(format_ratio(data['gdpr']['screening_coverage']))}. Manual governance review required.</p>
<h2>Inventory and expected availability</h2><p>Files: {data['inventory']['files']} · observed participant/session/datatype tuples: {data['inventory']['observed_tuples']}<br>
Expected datatype coverage: {e(format_ratio(data['quality']['expected_datatype_coverage']))}</p>
<h2>Current findings</h2><table><tr><th>Severity</th><th>Rule</th><th>Evidence / location</th><th>Recommended action</th></tr>{''.join(rows) or '<tr><td colspan="4">No findings reported in assessed scope.</td></tr>'}</table>
<h2>Comparison with initial assessment</h2><p>{'Comparable snapshot' if cmp['comparable'] else 'No comparable baseline'} ·
Resolved: {len(cmp['resolved'])} · New: {len(cmp['new'])} · Persistent: {len(cmp['persistent'])} · Unverified: {len(cmp['unverified'])}</p>
<p>Verified resolution rate: {e(format_ratio(cmp["verified_resolved_rate"])) if cmp["comparable"] else "Not assessed"}</p><ul>{resolved}</ul><h2>Methodology &amp; references</h2><p><a href="https://github.com/bids-standard/bids-validator">Official BIDS Validator</a> ·
<a href="https://doi.org/10.15497/rda00050">RDA FAIR Data Maturity Model</a> ·
<a href="https://eur-lex.europa.eu/eli/reg/2016/679/oj">GDPR Regulation 2016/679</a> ·
<a href="https://nipoppy.readthedocs.io/en/latest/explanations/manifest.html">Nipoppy manifest</a>.
See docs/assessment-methodology.md for formulas, scope and limitations.</p></body></html>"""


def export_report(path, data, kind):
    path = Path(path)
    if kind == "html":
        path.write_text(report_html(data), encoding="utf-8")
    elif kind == "json":
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    elif kind in {"tsv", "csv"}:
        columns = ["id", "framework", "rule", "severity", "location", "message", "action", "source", "status"]
        def safe(value):
            value = str(value)
            return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=columns, delimiter="\t" if kind == "tsv" else ",")
            writer.writeheader()
            for f in data["findings"]:
                writer.writerow({k: safe("open" if k == "status" else f[k]) for k in columns})
            for state in ("resolved", "unverified"):
                for f in data["comparison"][state]:
                    writer.writerow({k: safe(state if k == "status" else f[k]) for k in columns})
    else:
        raise ValueError("Unsupported export format.")
