"""Reusable HTML render fragments for the ScholarGuide Streamlit UI."""
from __future__ import annotations

import csv
import html
import io
from datetime import datetime

from theme import APP_LABELS

BRAND_SVG = (
    '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 3l2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5z"/></svg>'
)


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def compact(markup: str) -> str:
    """Collapse indentation so Streamlit Markdown never treats HTML as code.

    Lines are joined with a space so sentences wrapped across source lines keep
    their word boundaries.
    """
    return " ".join(line.strip() for line in markup.strip().splitlines())


def fmt_date(value) -> str:
    if not value:
        return "No deadline listed"
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").strftime("%d %b %Y")
    except (ValueError, TypeError):
        return str(value)


def fmt_inr(value) -> str:
    try:
        amount = int(float(value))
    except (TypeError, ValueError):
        return "Not specified"
    if amount >= 99_000_000 or amount <= 0:
        return "No income cap"
    return f"\u20b9{amount:,}"


def provider_class(provider) -> str:
    key = (provider or "").strip().lower()
    return {
        "central": "b-central",
        "state": "b-state",
        "institutional": "b-inst",
        "corporate": "b-corp",
    }.get(key, "b-central")


def badge(text, cls="b-muted") -> str:
    return f'<span class="sg-badge {cls}">{esc(text)}</span>'


def provider_badge(provider) -> str:
    return badge(provider or "National", provider_class(provider))


def deadline_badge(days_left, status) -> str:
    if days_left is None:
        return badge("Rolling", "b-open")
    days = int(days_left)
    if status == "expired" or days < 0:
        return badge(f"Closed {abs(days)}d ago", "b-expired")
    if days == 0:
        return badge("Due today", "b-urgent")
    if days == 1:
        return badge("Due tomorrow", "b-urgent")
    if days <= 7:
        return badge(f"{days} days left", "b-urgent")
    if days <= 30:
        return badge(f"{days} days left", "b-soon")
    return badge(f"{days} days left", "b-open")


def days_text(days_left, status) -> str:
    if days_left is None:
        return "Rolling deadline"
    if status == "expired" or days_left < 0:
        return "Applications closed"
    if days_left == 0:
        return "Closes today"
    if days_left == 1:
        return "Closes tomorrow"
    return f"Closes in {days_left} days"


def topbar(scheme_count=None, ai_enabled=True) -> str:
    live = f"{scheme_count} live schemes" if scheme_count else "scholarship copilot"
    ai = "AI guide online" if ai_enabled else "Guided templates"
    return compact(f"""
    <div class="sg-topbar">
      <div class="sg-brand">
        <span class="sg-brand-mark">{BRAND_SVG}</span>
        <span class="sg-brand-name">ScholarGuide<span class="sg-brand-dot">.</span></span>
        <span class="sg-brand-ai">AI</span>
      </div>
      <div class="sg-topmeta"><span class="sg-live-dot"></span>{esc(live)} &middot; {esc(ai)}</div>
    </div>
    """)


def page_head(kicker, title_html, subtitle="") -> str:
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    return compact(f"""
    <div class="sg-pagehead">
      <div>
        <div class="sg-kicker">{kicker}</div>
        <h1>{title_html}</h1>
        {sub}
      </div>
    </div>
    """)


def section_head(kicker, title_html, desc="") -> str:
    desc_html = f"<p>{desc}</p>" if desc else ""
    return compact(f"""
    <div class="sg-section-head">
      <div class="sg-kicker">{kicker}</div>
      <h2>{title_html}</h2>
      {desc_html}
    </div>
    """)


def hero_landing() -> str:
    return compact("""
    <div class="sg-hero">
      <div class="sg-hero-grid">
        <div>
          <div class="sg-eyebrow">Scholarship copilot for India</div>
          <h1>Your next scholarship,<br><em>found in seconds.</em></h1>
          <p class="lede">Tell us about your course, marks and family income. ScholarGuide checks every hard
          eligibility cutoff, ranks the schemes that truly fit you, and turns each application into a
          clear checklist.</p>
          <div class="sg-chips">
            <span class="sg-chip"><b>Eligibility-first</b> matching</span>
            <span class="sg-chip"><b>AI-guided</b> applications</span>
            <span class="sg-chip"><b>One tracker</b> to approval</span>
          </div>
        </div>
        <div class="sg-float-card" aria-hidden="true">
          <div class="sg-float-top">
            <span class="sg-badge b-corp">Corporate</span>
            <span class="sg-float-score">94% MATCH</span>
          </div>
          <h4>Microsoft Scholarship</h4>
          <div class="sub">UG &middot; STEM &middot; closes in 12 days</div>
          <div class="sg-float-bar"><span style="width:94%"></span></div>
          <ul class="sg-float-list">
            <li>Meets every eligibility cutoff</li>
            <li>Income within scheme ceiling</li>
            <li>Documents &amp; steps ready to follow</li>
          </ul>
        </div>
      </div>
    </div>
    """)


def hero_signed_in(student, meta) -> str:
    name = esc(str(student.get("name", "Student")).split(" ")[0])
    eligible = (meta or {}).get("total_eligible", len((meta or {}).get("matches", []) or []))
    top = (meta or {}).get("top_score", 0)
    return compact(f"""
    <div class="sg-hero sg-hero-compact">
      <div class="sg-hero-grid">
        <div>
          <div class="sg-eyebrow">Welcome back</div>
          <h1>Hi {name}, your <em>next move</em><br>is already matched.</h1>
          <p class="lede">We compared your profile against every active scheme using hard cutoffs and
          relevance scoring. Review your matches, track applications and never miss a deadline.</p>
          <div class="sg-chips">
            <span class="sg-chip"><b>{esc(student.get('course_stream', 'N/A'))}</b></span>
            <span class="sg-chip"><b>{esc(student.get('academic_level', 'N/A'))}</b> &middot; {esc(student.get('percentage', 'N/A'))}%</span>
            <span class="sg-chip"><b>{esc(student.get('category', 'N/A'))}</b> &middot; {esc(student.get('domicile_state', 'N/A'))}</span>
            <span class="sg-chip">Income <b>{fmt_inr(student.get('annual_income'))}</b></span>
          </div>
        </div>
        <div class="sg-float-card" aria-hidden="true">
          <div class="sg-float-top">
            <span class="sg-badge b-open">Profile pulse</span>
            <span class="sg-float-score">{esc(eligible)} ELIGIBLE</span>
          </div>
          <h4>You qualify for {esc(eligible)} schemes</h4>
          <div class="sub">Checked against income, marks, level, state, category, gender &amp; stream</div>
          <div class="sg-float-bar"><span style="width:{min(100, max(8, int(top)))}%"></span></div>
          <ul class="sg-float-list">
            <li>Top match strength: {esc(int(top))}%</li>
            <li>Shortlist saves schemes to your tracker</li>
            <li>Open any guide for a document checklist</li>
          </ul>
        </div>
      </div>
    </div>
    """)


def feature_grid(items) -> str:
    """items: list of (icon_svg_or_text, title, description, tone)"""
    cards = []
    for index, (icon, title, desc, tone) in enumerate(items, start=1):
        cards.append(f"""
        <div class="sg-feature">
          <span class="sg-num">0{index}</span>
          <div class="sg-feature-icon {esc(tone)}">{icon}</div>
          <h3>{esc(title)}</h3>
          <p>{esc(desc)}</p>
        </div>""")
    return compact(f'<div class="sg-grid-3">{"".join(cards)}</div>')


def kpi_grid(items) -> str:
    """items: list of (label, value, hint, tone)"""
    cells = []
    for label, value, hint, tone in items:
        cells.append(f"""
        <div class="sg-kpi {esc(tone or '')}">
          <div class="sg-kpi-label">{esc(label)}</div>
          <div class="sg-kpi-val">{esc(value)}</div>
          <div class="sg-kpi-hint">{esc(hint)}</div>
        </div>""")
    return compact(f'<div class="sg-grid-{min(len(items), 5)}">{"".join(cells)}</div>')


def note(text, tone="info") -> str:
    cls = "sg-note" + (f" {tone}" if tone in ("err", "ok") else "")
    return compact(f'<div class="{cls}">{text}</div>')


def empty_state(icon, title, text) -> str:
    return compact(f"""
    <div class="sg-empty">
      <div class="sg-empty-icon">{esc(icon)}</div>
      <h3>{esc(title)}</h3>
      <p>{esc(text)}</p>
    </div>
    """)


def match_card(match: dict, tracked: bool = False) -> str:
    score_pct = max(0, min(99, int(round(float(match.get("score", 0)) * 100))))
    ring_color = "#C98A22" if score_pct >= 85 else "#157A5B"
    reasons = []
    for reason in (match.get("fit_reasons") or [])[:3]:
        reasons.append(f'<span class="sg-reason"><span class="tick">&#10003;</span>{esc(reason)}</span>')
    if not reasons:
        reasons.append('<span class="sg-reason"><span class="tick">&#10003;</span>Meets all hard eligibility cutoffs</span>')

    checks_html = ""
    checks = match.get("checks") or []
    if checks:
        rows = []
        for check in checks:
            ok = bool(check.get("passed"))
            mark = "&#10003;" if ok else "&#10007;"
            cls = "ok" if ok else "no"
            rows.append(
                f'<li class="sg-check {cls}"><span class="mark">{mark}</span>'
                f'<span><b>{esc(check.get("label", ""))}</b>{esc(check.get("detail", ""))}</span></li>'
            )
        checks_html = (
            '<details class="sg-checks"><summary>Why you qualify &middot; eligibility breakdown</summary>'
            f'<ul class="sg-checks-list">{"".join(rows)}</ul></details>'
        )

    cap = "No income cap" if int(match.get("max_income") or 999999999) >= 99_000_000 else fmt_inr(match.get("max_income"))
    min_pct = match.get("min_percentage") or 0
    min_text = "No minimum marks" if float(min_pct) <= 0 else f"{float(min_pct):g}% minimum"
    tracked_badge = badge("In tracker", "b-ai") if tracked else ""
    return compact(f"""
    <div class="sg-match-card">
      <div>
        <div class="sg-card-top">
          {provider_badge(match.get('provider'))}
          {badge(match.get('level') or 'All', 'b-level')}
          {deadline_badge(match.get('days_left'), match.get('deadline_status'))}
          {tracked_badge}
        </div>
        <h3 class="sg-match-title">{esc(match.get('name'))}</h3>
        <div class="sg-meta">
          <span>Deadline <b>{esc(fmt_date(match.get('deadline')))}</b></span>
          <span>Income ceiling <b>{esc(cap)}</b></span>
          <span>Marks <b>{esc(min_text)}</b></span>
        </div>
        <p class="sg-desc">{esc(match.get('description') or '')}</p>
        <div class="sg-reasons">{''.join(reasons)}</div>
        {checks_html}
      </div>
      <div class="sg-score">
        <div class="sg-ring" style="--p:{score_pct}; --ring:{ring_color};"><span>{score_pct}<small>%</small></span></div>
        <div class="sg-score-label">Match score</div>
      </div>
    </div>
    """)


def scheme_summary_card(scheme: dict) -> str:
    url = str(scheme.get("source_url") or "").strip()
    link = ""
    if url.startswith("http://") or url.startswith("https://"):
        link = f'<a class="sg-link" href="{esc(url)}" target="_blank" rel="noopener noreferrer">Visit official portal &#8599;</a>'
    cap = "No income cap" if int(scheme.get("max_income") or 999999999) >= 99_000_000 else fmt_inr(scheme.get("max_income"))
    min_pct = scheme.get("min_percentage") or 0
    min_text = "No minimum" if float(min_pct) <= 0 else f"{float(min_pct):g}%"
    return compact(f"""
    <div class="sg-detail-card">
      <div class="sg-card-top">
        {provider_badge(scheme.get('provider'))}
        {badge(scheme.get('level') or 'All', 'b-level')}
        {deadline_badge(scheme.get('days_left'), scheme.get('deadline_status'))}
      </div>
      <h2>{esc(scheme.get('name'))}</h2>
      <p class="sg-desc">{esc(scheme.get('description') or '')}</p>
      <div class="sg-detail-grid">
        <div class="sg-detail-cell"><span class="k">Deadline</span><span class="v">{esc(fmt_date(scheme.get('deadline')))}</span></div>
        <div class="sg-detail-cell"><span class="k">Marks</span><span class="v">{esc(min_text)}</span></div>
        <div class="sg-detail-cell"><span class="k">Income ceiling</span><span class="v">{esc(cap)}</span></div>
        <div class="sg-detail-cell"><span class="k">States</span><span class="v">{esc(scheme.get('eligible_states') or 'All')}</span></div>
        <div class="sg-detail-cell"><span class="k">Categories</span><span class="v">{esc(scheme.get('eligible_categories') or 'All')}</span></div>
        <div class="sg-detail-cell"><span class="k">Streams</span><span class="v">{esc(scheme.get('course_streams') or 'All')}</span></div>
      </div>
      {link}
    </div>
    """)


def compact_scheme_card(scheme: dict) -> str:
    cap = "No income cap" if int(scheme.get("max_income") or 999999999) >= 99_000_000 else fmt_inr(scheme.get("max_income"))
    min_pct = scheme.get("min_percentage") or 0
    min_text = "No min marks" if float(min_pct) <= 0 else f"{float(min_pct):g}% min"
    desc = str(scheme.get("description") or "")
    if len(desc) > 150:
        desc = desc[:147].rstrip() + "\u2026"
    return compact(f"""
    <div class="sg-scheme-card">
      <div class="sg-card-top">
        {provider_badge(scheme.get('provider'))}
        {badge(scheme.get('level') or 'All', 'b-level')}
        {deadline_badge(scheme.get('days_left'), scheme.get('deadline_status'))}
      </div>
      <div class="sg-mini-title">{esc(scheme.get('name'))}</div>
      <div class="sg-meta">
        <span><b>{esc(fmt_date(scheme.get('deadline')))}</b></span>
        <span>{esc(cap)}</span>
        <span>{esc(min_text)}</span>
      </div>
      <p class="sg-mini-desc">{esc(desc)}</p>
    </div>
    """)


def eligibility_panel(result: dict) -> str:
    passed = bool(result.get("passed"))
    head_badge = badge("All cutoffs met", "sg-elig-pass") if passed else badge("Not eligible yet", "sg-elig-fail")
    rows = []
    for check in result.get("checks") or []:
        ok = bool(check.get("passed"))
        mark = "&#10003;" if ok else "&#10007;"
        rows.append(
            f'<li class="sg-check {"ok" if ok else "no"}"><span class="mark">{mark}</span>'
            f'<span><b>{esc(check.get("label", ""))}</b>{esc(check.get("detail", ""))}</span></li>'
        )
    return compact(f"""
    <div class="sg-elig">
      <div class="sg-elig-head">
        <h3>Eligibility check</h3>
        {head_badge}
      </div>
      <ul class="sg-checks-list">{''.join(rows)}</ul>
    </div>
    """)


def timeline_html(items, limit=40) -> str:
    if not items:
        return ""
    groups = {}
    order = []
    for item in sorted(items, key=lambda x: (x.get("days_left") if x.get("days_left") is not None else 99999, x.get("name", ""))):
        deadline = str(item.get("deadline") or "")
        try:
            month = datetime.strptime(deadline[:10], "%Y-%m-%d").strftime("%B %Y")
        except ValueError:
            month = "Deadline to be announced"
        if month not in groups:
            groups[month] = []
            order.append(month)
        groups[month].append(item)

    parts = ['<div class="sg-timeline">']
    count = 0
    for month in order:
        parts.append(f'<div class="sg-tl-month">{esc(month)}</div>')
        for item in groups[month]:
            if count >= limit:
                break
            count += 1
            parts.append(compact(f"""
            <div class="sg-tl-item">
              <div>
                <div class="sg-tl-name">{esc(item.get('name'))}</div>
                <div class="sg-tl-meta">
                  {provider_badge(item.get('provider'))}
                  {badge(item.get('level') or 'All', 'b-level')}
                  <span>{esc(days_text(item.get('days_left'), item.get('deadline_status')))}</span>
                </div>
              </div>
              <div class="sg-tl-right">
                <span class="sg-tl-date">{esc(fmt_date(item.get('deadline')))}</span>
                {deadline_badge(item.get('days_left'), item.get('deadline_status'))}
              </div>
            </div>"""))
        if count >= limit:
            break
    parts.append("</div>")
    return "".join(parts)


def tracker_card(app: dict) -> str:
    status = app.get("status", "shortlisted")
    label = APP_LABELS.get(status, status.title())
    notes = (app.get("notes") or "").strip()
    notes_html = f'<div class="sg-meta" style="margin-top:.35rem"><span>Notes: <b>{esc(notes)}</b></span></div>' if notes else ""
    return compact(f"""
    <div class="sg-app-head">
      <div>
        <div class="sg-card-top">
          {provider_badge(app.get('provider'))}
          {badge(app.get('level') or 'All', 'b-level')}
          {deadline_badge(app.get('days_left'), app.get('deadline_status'))}
        </div>
        <div class="sg-app-title">{esc(app.get('scheme_name'))}</div>
        <div class="sg-meta">
          <span>Deadline <b>{esc(fmt_date(app.get('deadline')))}</b></span>
          <span>{esc(days_text(app.get('days_left'), app.get('deadline_status')))}</span>
          <span>Status <b>{esc(label)}</b></span>
        </div>
        {notes_html}
      </div>
    </div>
    """)


def status_badge(status: str) -> str:
    return badge(APP_LABELS.get(status, status), f"st-{status}")


def bars_html(counts: dict, tone="") -> str:
    if not counts:
        return ""
    max_value = max(counts.values()) or 1
    rows = []
    for label, value in counts.items():
        width = max(3, round(int(value) / max_value * 100))
        rows.append(compact(f"""
        <div class="sg-bar-row">
          <div class="sg-bar-label">{esc(label)}</div>
          <div class="sg-bar-track"><div class="sg-bar-fill {tone}" style="width:{width}%"></div></div>
          <div class="sg-bar-val">{int(value)}</div>
        </div>"""))
    return f'<div class="sg-bars">{"".join(rows)}</div>'


def audit_html(logs) -> str:
    if not logs:
        return empty_state("0", "No admin activity yet", "Creating, editing or deactivating a scheme will be recorded here.")
    rows = []
    for log in logs:
        action = str(log.get("action", "update")).title()
        when = str(log.get("created_at", "")).replace("T", " ")[:16]
        rows.append(compact(f"""
        <div class="sg-audit-item">
          <div><b>{esc(action)}</b> &middot; {esc(log.get('table_name', 'schemes'))} #{esc(log.get('record_id', ''))}
          <span class="sg-badge b-muted" style="margin-left:.35rem">{esc(log.get('admin_id') or 'admin')}</span></div>
          <div class="sg-audit-meta">{esc(when)}</div>
        </div>"""))
    return f'<div class="sg-audit">{"".join(rows)}</div>'


def guide_answer_head(scheme_name: str, ai_generated: bool) -> str:
    chip = badge("AI generated", "b-ai") if ai_generated else badge("Guided template", "b-level")
    return compact(f"""
    <div class="sg-guide-head">
      <h3>{esc(scheme_name)}</h3>
      {chip}
    </div>
    """)


def csv_bytes(headers, rows) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")
