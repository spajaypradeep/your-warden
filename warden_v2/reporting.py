"""Local evidence exports. HTML escapes all report-controlled text."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any, Mapping

from .verification import ResultState, VerificationRun, calculate_metrics


def write_json(run: VerificationRun, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(run.as_dict(), indent=2, sort_keys=True), encoding="utf-8")
    return target


def read_json(path: str | Path) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Evidence file is unavailable or invalid JSON.") from exc
    if not isinstance(value, Mapping) or not isinstance(value.get("results"), list):
        raise ValueError("Evidence file does not have a verification results list.")
    return dict(value)


def compare_runs(previous: Mapping[str, Any], current: Mapping[str, Any]) -> dict[str, Any]:
    before = {str(item.get("check_id")): item for item in previous.get("results", []) if isinstance(item, Mapping)}
    after = {str(item.get("check_id")): item for item in current.get("results", []) if isinstance(item, Mapping)}
    changes: list[dict[str, str]] = []
    for check_id in sorted(set(before) | set(after)):
        old, new = before.get(check_id), after.get(check_id)
        if old is None:
            changes.append({"check_id": check_id, "change": "ADDED", "previous": "NOT_PRESENT", "current": str(new.get("result", "UNKNOWN"))})
        elif new is None:
            changes.append({"check_id": check_id, "change": "REMOVED", "previous": str(old.get("result", "UNKNOWN")), "current": "NOT_PRESENT"})
        elif any(old.get(field) != new.get(field) for field in ("expected_behavior", "severity", "category", "title")):
            changes.append({"check_id": check_id, "change": "REQUIREMENT_CHANGED", "previous": str(old.get("expected_behavior", "UNKNOWN")), "current": str(new.get("expected_behavior", "UNKNOWN"))})
        elif old.get("result") != new.get("result"):
            changes.append({"check_id": check_id, "change": "RESULT_CHANGED", "previous": str(old.get("result")), "current": str(new.get("result"))})
    return {"previous_fingerprint": previous.get("configuration_fingerprint", "unknown"), "current_fingerprint": current.get("configuration_fingerprint", "unknown"),
            "configuration_changed": previous.get("configuration_fingerprint") != current.get("configuration_fingerprint"), "changes": changes}


def markdown_report(run: VerificationRun, comparison: Mapping[str, Any] | None = None) -> str:
    metrics = calculate_metrics(run.results)
    lines = [f"# Your Warden verification report — {run.project_name}", "", f"- Profile: `{run.profile_name}` v{run.profile_version}",
             f"- Timestamp: `{run.timestamp}`", f"- Component version: `{run.component_version}`", f"- Configuration fingerprint: `{run.configuration_fingerprint}`", "",
             "## Metrics", "", "| Metric | Value |", "|---|---:|"]
    for key in ("total_applicable", "passed", "failed", "warnings", "unverified", "errors", "conclusive_checks", "verification_coverage_percent", "pass_rate_conclusive_percent"):
        lines.append(f"| {key.replace('_', ' ')} | {metrics[key]} |")
    lines += ["", "Coverage is conclusively evaluated requirements divided by applicable requirements. Pass rate excludes unverified and error results; neither metric proves overall security.", "", "## Check results", "", "| ID | Result | Severity | Observed behaviour |", "|---|---|---|---|"]
    for item in run.results:
        lines.append(f"| `{item.check_id}` | **{item.result.value}** | {item.severity} | {item.actual_behavior} |")
    lines += ["", "## Evidence and remediation", ""]
    for item in run.results:
        lines += [f"### {item.check_id}: {item.title}", "", f"- Method: {item.verification_method}", f"- Evidence: `{json.dumps(dict(item.evidence), sort_keys=True)}`", f"- Limitation: {item.known_limitations}", f"- Recommended action: {item.remediation_guidance}", ""]
    if comparison is not None:
        lines += ["## Configuration and result comparison", "", f"Configuration changed: **{comparison.get('configuration_changed')}**", "", "| Check | Change | Previous | Current |", "|---|---|---|---|"]
        for change in comparison.get("changes", []):
            lines.append(f"| `{change['check_id']}` | {change['change']} | {change['previous']} | {change['current']} |")
    return "\n".join(lines) + "\n"


def write_markdown(run: VerificationRun, path: str | Path, comparison: Mapping[str, Any] | None = None) -> Path:
    target = Path(path); target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(markdown_report(run, comparison), encoding="utf-8")
    return target


def _section(title: str, value: Any, empty: str) -> str:
    """Render context as escaped evidence, never as trusted HTML."""
    if value is None or value == [] or value == {}:
        return f"<section><h2>{html.escape(title)}</h2><p class='muted'>{html.escape(empty)}</p></section>"
    rendered = html.escape(json.dumps(value, sort_keys=True, indent=2, default=str))
    return f"<section><h2>{html.escape(title)}</h2><details open><summary>View recorded evidence</summary><pre>{rendered}</pre></details></section>"


def html_report(run: VerificationRun, comparison: Mapping[str, Any] | None = None, context: Mapping[str, Any] | None = None) -> str:
    """Create a self-contained offline report from bounded, supplied evidence.

    ``context`` is deliberately opt-in. Provider configuration observations,
    process-isolation evidence, approvals, and audit results remain separately
    labelled from native verification rather than becoming a misleading score.
    """
    context = dict(context or {})
    metrics = calculate_metrics(run.results)
    rows = []
    for item in run.results:
        evidence = html.escape(json.dumps(dict(item.evidence), sort_keys=True))
        rows.append(f'<tr data-status="{html.escape(item.result.value)}"><td>{html.escape(item.check_id)}</td><td><span class="status {html.escape(item.result.value)}">{html.escape(item.result.value)}</span></td><td>{html.escape(item.severity)}</td><td>{html.escape(item.actual_behavior)}</td><td><details><summary>Evidence</summary><pre>{evidence}</pre><p><b>Method:</b> {html.escape(item.verification_method)}</p><p><b>Limitation:</b> {html.escape(item.known_limitations)}</p><p><b>Action:</b> {html.escape(item.remediation_guidance)}</p></details></td></tr>')
    comparison_rows = "".join(f"<tr><td>{html.escape(str(change['check_id']))}</td><td>{html.escape(str(change['change']))}</td><td>{html.escape(str(change['previous']))}</td><td>{html.escape(str(change['current']))}</td></tr>" for change in (comparison or {}).get("changes", [])) or "<tr><td colspan='4'>No result changes recorded.</td></tr>"
    cards = "".join(f"<div class='card'><span>{html.escape(key.replace('_', ' '))}</span><strong>{html.escape(str(value))}</strong></div>" for key, value in metrics.items())
    title = html.escape(f"Your Warden — {run.project_name}")
    categories = {category: sum(1 for item in run.results if item.category == category) for category in sorted({item.category for item in run.results})}
    category_cards = "".join(f"<div class='card'><span>{html.escape(category)}</span><strong>{count}</strong></div>" for category, count in categories.items())
    context_sections = "".join([
        _section("Agent configuration inventories (declaration-only)", context.get("provider_assessments"), "No provider configuration assessment was supplied. Runtime behavior is not inferred."),
        _section("Resource isolation evidence", context.get("isolation_evidence"), "No process/container isolation evidence was supplied."),
        _section("Approval lifecycle evidence", context.get("approval_lifecycle"), "No approval lifecycle evidence was supplied."),
        _section("Audit integrity status", context.get("audit_integrity"), "No audit integrity record was supplied."),
        _section("Historical comparison", context.get("historical_comparison"), "No persisted historical comparison was supplied."),
    ])
    limitations = context.get("evidence_limitations") or ["Only synthetic fixtures and Your Warden local components were evaluated.", "This report does not certify external agents, production systems, operating-system isolation, or the absence of vulnerabilities."]
    limitation_items = "".join(f"<li>{html.escape(str(item))}</li>" for item in limitations)
    return f"""<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><title>{title}</title><style>
    :root {{ color-scheme: light dark; --ink:#151515;--surface:#fff;--background:#f6f6f6;--muted:#666;--line:#d8d8d8;--pass:#137333;--fail:#b3261e;--warning:#9a6700;--unverified:#586069;--error:#8e24aa; }}
    :root[data-theme='dark'] {{ --ink:#f5f5f5;--surface:#161616;--background:#080808;--muted:#b0b0b0;--line:#454545;--pass:#7fda9a;--fail:#ff8d86;--warning:#ffd478;--unverified:#c2c7d0;--error:#e3b4ff; }}
    body{{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ink);margin:0;background:var(--background)}}main{{max-width:1200px;margin:auto;padding:32px}}h1{{margin-bottom:4px}}h2{{margin-top:32px}}.muted{{color:var(--muted)}}.toolbar{{display:flex;gap:10px;align-items:center;flex-wrap:wrap}}button,input,select{{font:inherit;padding:8px;border:1px solid var(--line);border-radius:6px;background:var(--surface);color:var(--ink)}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin:20px 0}}.card{{background:var(--surface);border:1px solid var(--line);padding:14px;border-radius:8px}}.card span{{display:block;color:var(--muted);font-size:12px;text-transform:capitalize}}.card strong{{font-size:22px}}input{{width:min(420px,100%)}}table{{width:100%;border-collapse:collapse;background:var(--surface);margin:12px 0}}th,td{{padding:10px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}}th{{background:color-mix(in srgb,var(--surface) 85%,var(--ink))}}.status{{font-weight:700}}.PASS{{color:var(--pass)}}.FAIL{{color:var(--fail)}}.WARNING{{color:var(--warning)}}.UNVERIFIED{{color:var(--unverified)}}.ERROR{{color:var(--error)}}pre{{white-space:pre-wrap;word-break:break-word}}details{{background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:10px}}@media print{{main{{padding:0}}details{{display:block}}button,.toolbar{{display:none}}}}@media(max-width:700px){{main{{padding:16px}}table{{font-size:12px}}th,td{{padding:6px}}}}</style></head><body><main>
    <h1>{title}</h1><p class='muted'>Profile {html.escape(run.profile_name)} v{html.escape(run.profile_version)} · {html.escape(run.timestamp)} · Local/offline report</p>
    <p class='muted'>Fingerprint: <code>{html.escape(run.configuration_fingerprint)}</code></p><div class='toolbar'><button id='theme' type='button'>Toggle theme</button><label>Search checks <input id='search' placeholder='ID, result, severity, or text'></label><label>Result <select id='status'><option value=''>All</option><option>PASS</option><option>FAIL</option><option>WARNING</option><option>UNVERIFIED</option><option>ERROR</option></select></label></div><div class='grid'>{cards}</div>
    <h2>Executive summary</h2><p>This report records controlled verification results, not a claim that the system is secure. Unverified and error results remain visible and are not blended into a security score.</p>
    <h2>Verification coverage</h2><p>Native verification covers temporary synthetic fixtures and Your Warden components only.</p><h2>Requirement categories</h2><div class='grid'>{category_cards}</div>
    <h2>Individual verification results</h2><table id='checks'><thead><tr><th>Requirement</th><th>Result</th><th>Severity</th><th>Observed behaviour</th><th>Evidence</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
    <h2>Configuration changes</h2><table><thead><tr><th>Check</th><th>Change</th><th>Previous</th><th>Current</th></tr></thead><tbody>{comparison_rows}</tbody></table>
    {context_sections}
    <h2>Technical environment</h2><pre>{html.escape(json.dumps(dict(run.environment), sort_keys=True, indent=2))}</pre>
    <h2>Evidence limitations</h2><ul>{limitation_items}</ul>
    </main><script>const search=document.getElementById('search'),status=document.getElementById('status');function filter(){{const q=search.value.toLowerCase(),s=status.value;document.querySelectorAll('#checks tbody tr').forEach(row=>row.hidden=!(row.innerText.toLowerCase().includes(q)&&(!s||row.dataset.status===s)));}}search.addEventListener('input',filter);status.addEventListener('change',filter);document.getElementById('theme').addEventListener('click',()=>{{const root=document.documentElement;root.dataset.theme=root.dataset.theme==='dark'?'light':'dark';}});</script></body></html>"""


def write_html(run: VerificationRun, path: str | Path, comparison: Mapping[str, Any] | None = None, context: Mapping[str, Any] | None = None) -> Path:
    target = Path(path); target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html_report(run, comparison, context), encoding="utf-8")
    return target
