"""ScholarGuide AI — Streamlit frontend.

Pages: Home (profile), Matches, Explore, Guide, Tracker, Deadlines, Admin.
All data comes from the FastAPI backend (default http://localhost:8000).
"""
from __future__ import annotations

import os
import re
import sys
from datetime import date, datetime
from pathlib import Path

import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

import components as C  # noqa: E402
from theme import (
    APP_KEYS,
    APP_LABELS,
    CATEGORIES,
    CSS,
    GENDERS,
    LEVELS,
    PAGES,
    PROVIDERS,
    STATES,
    STREAMS,
)

st.set_page_config(
    page_title="ScholarGuide AI — Scholarships, matched.",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

API_BASE = os.getenv("SCHOLARGUIDE_API", "http://localhost:8000").rstrip("/")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PAGE_SIZE_EXPLORE = 8
PAGE_SIZE_ADMIN = 6

DEMO_PROFILE = {
    "name": "Ravi Kumar",
    "email": "ravi.kumar@example.com",
    "academic_level": "UG",
    "percentage": 85.0,
    "annual_income": 400000,
    "category": "General",
    "domicile_state": "Karnataka",
    "gender": "Male",
    "course_stream": "Computer Science",
}

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------
def _format_error(detail) -> str:
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list):
        parts = []
        for item in detail:
            if isinstance(item, dict):
                loc = [str(x) for x in item.get("loc", []) if x not in ("body", "query", "path")]
                msg = item.get("msg", "Invalid value")
                parts.append(f"{'.'.join(loc)}: {msg}" if loc else msg)
            else:
                parts.append(str(item))
        return "; ".join(parts) or "Invalid request"
    return str(detail)


def _request(method: str, path: str, *, params=None, json_body=None, timeout=25):
    try:
        response = requests.request(
            method, f"{API_BASE}{path}", params=params, json=json_body, timeout=timeout
        )
    except requests.exceptions.Timeout:
        return False, "The backend is taking too long to respond. Please try again."
    except requests.exceptions.ConnectionError:
        return False, f"Cannot reach the backend at {API_BASE}. Start it with `python run_app.py`."
    except requests.RequestException as exc:
        return False, f"Request failed: {exc}"
    if response.status_code >= 400:
        try:
            payload = response.json()
            detail = payload.get("detail", payload)
        except ValueError:
            detail = response.text[:200] or f"HTTP {response.status_code}"
        return False, _format_error(detail)
    try:
        return True, response.json()
    except ValueError:
        return False, "The backend returned an unexpected response."


@st.cache_data(ttl=60, show_spinner=False)
def api_get_cached(path: str, params_tuple=()):
    return _request("GET", path, params=dict(params_tuple), timeout=12)


def clear_api_cache():
    api_get_cached.clear()


# ---------------------------------------------------------------------------
# Session defaults
# ---------------------------------------------------------------------------
DEFAULTS = {
    "page": "Home",
    "student": None,
    "student_id": None,
    "student_email": None,
    "matches": None,
    "match_meta": None,
    "selected_scheme_id": None,
    "guide_result": None,
    "tracked_ids": set(),
    "flash": None,
    "profile_prefill": None,
    "deadline_items": None,
    "deadline_meta": None,
    "deadline_label": None,
    "admin_edit_id": None,
    "admin_page": 1,
    "explore_page": 1,
    "confirm_remove": None,
}
for _key, _value in DEFAULTS.items():
    if _key not in st.session_state:
        st.session_state[_key] = _value

if "_sync_nav" in st.session_state:
    _target = st.session_state.pop("_sync_nav")
    st.session_state.page = _target
    st.session_state["nav_radio"] = _target
if "nav_radio" not in st.session_state:
    st.session_state["nav_radio"] = st.session_state.page
if st.session_state.page not in PAGES:
    st.session_state.page = "Home"


def go(page: str):
    st.session_state.page = page
    st.session_state["_sync_nav"] = page
    st.rerun()


def _on_nav_change():
    st.session_state.page = st.session_state.nav_radio


def flash(kind: str, message: str):
    st.session_state.flash = (kind, message)


def show_flash():
    item = st.session_state.pop("flash", None)
    if item:
        st.toast(item[1], icon="✅" if item[0] == "ok" else "⚠️")


def _opts(base, current):
    base = list(base)
    if current and current not in base:
        return [current] + base
    return base


def get_tracked_ids():
    email = st.session_state.student_email
    if not email:
        return set()
    ok, data = api_get_cached("/applications", (("student_email", email),))
    if not ok:
        return set(st.session_state.get("tracked_ids") or set())
    return {a["scheme_id"] for a in data.get("applications", [])}


def open_guide(scheme_id: int):
    st.session_state.selected_scheme_id = int(scheme_id)
    st.session_state.pop("guide_scheme_select", None)
    st.session_state.guide_result = None
    go("Guide")


def track_scheme(scheme_id: int):
    email = st.session_state.student_email
    if not email or not st.session_state.student:
        flash("err", "Build and save your profile first to start tracking schemes.")
        go("Home")
    ok, data = _request(
        "POST", "/applications",
        json_body={"student_email": email, "scheme_id": int(scheme_id)},
        timeout=15,
    )
    if ok:
        st.session_state.tracked_ids = set(st.session_state.tracked_ids) | {int(scheme_id)}
        clear_api_cache()
        flash("ok", data.get("message", "Added to tracker"))
    else:
        flash("err", data)
    st.rerun()


def edit_profile():
    prefill = dict(st.session_state.student or {})
    st.session_state.profile_prefill = prefill
    st.session_state.student = None
    st.session_state.matches = None
    st.session_state.match_meta = None
    st.session_state["_seed_profile"] = True
    go("Home")


def _profile_widgets(prefill: dict):
    prefill = prefill or {}
    st.session_state["pf_name"] = str(prefill.get("name") or "")
    st.session_state["pf_email"] = str(prefill.get("email") or "")
    st.session_state["pf_level"] = str(prefill.get("academic_level") or "UG")
    st.session_state["pf_pct"] = float(prefill.get("percentage") or 80.0)
    st.session_state["pf_income"] = int(prefill.get("annual_income") or 500000)
    st.session_state["pf_category"] = str(prefill.get("category") or "General")
    st.session_state["pf_gender"] = str(prefill.get("gender") or "Male")
    st.session_state["pf_state"] = str(prefill.get("domicile_state") or "Karnataka")
    st.session_state["pf_stream"] = str(prefill.get("course_stream") or "Computer Science")


# ---------------------------------------------------------------------------
# HOME
# ---------------------------------------------------------------------------
def profile_detail_card(student: dict) -> str:
    cells = [
        ("Name", student.get("name")), ("Email", student.get("email")),
        ("Academic level", student.get("academic_level")),
        ("Percentage", f"{student.get('percentage', 'N/A')}%"),
        ("Family income", C.fmt_inr(student.get("annual_income"))),
        ("Category", student.get("category")), ("Domicile", student.get("domicile_state")),
        ("Gender", student.get("gender")), ("Course stream", student.get("course_stream")),
    ]
    html_cells = "".join(
        f'<div class="sg-detail-cell"><span class="k">{C.esc(k)}</span><span class="v">{C.esc(v)}</span></div>'
        for k, v in cells
    )
    return (
        '<div class="sg-detail-card"><div class="sg-card-top">'
        '<span class="sg-badge b-open">Saved profile</span></div>'
        '<h2>Your eligibility profile</h2>'
        f'<div class="sg-detail-grid" style="grid-template-columns:repeat(3,minmax(0,1fr))">{html_cells}</div></div>'
    )


def page_home():
    if st.session_state.student:
        student = st.session_state.student
        matches = st.session_state.matches or []
        meta = st.session_state.match_meta or {}
        top = 0
        if matches:
            top = round(max(float(m.get("score", 0)) for m in matches) * 100)
        hero_meta = dict(meta)
        hero_meta["top_score"] = top
        hero_meta["matches"] = matches
        st.markdown(C.hero_signed_in(student, hero_meta), unsafe_allow_html=True)

        c1, c2, _ = st.columns([1.15, 1.0, 3.2])
        with c1:
            if st.button("View my matches →", type="primary", use_container_width=True, key="home_go_matches"):
                go("Matches")
        with c2:
            if st.button("Edit profile", use_container_width=True, key="home_edit"):
                edit_profile()

        st.markdown(
            C.section_head(
                "Your profile",
                "The details behind every <em>match</em>.",
                "Every score and cutoff is evaluated against these fields. Keep them current for accurate results.",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(C.compact(profile_detail_card(student)), unsafe_allow_html=True)

        st.markdown(
            C.section_head("How it works", "Three steps from <em>profile</em> to <em>submitted</em>."),
            unsafe_allow_html=True,
        )
        st.markdown(C.feature_grid([
            ("◎", "Eligibility-first matching", "We enforce income, marks, level, domicile, category, gender and stream cutoffs before ranking by relevance.", ""),
            ("✦", "Grounded AI guidance", "Each scheme gets a document checklist, step-by-step plan and deadline notes drawn from the official guidelines.", "gold"),
            ("✓", "One application tracker", "Shortlist from matches or Explore, move status from preparing to applied, and export your deadlines.", "coral"),
        ]), unsafe_allow_html=True)
        return

    # Landing / profile builder
    st.markdown(C.hero_landing(), unsafe_allow_html=True)
    st.markdown(C.feature_grid([
        ("◎", "Match on real cutoffs", "Income ceilings, minimum marks, academic level, domicile, category, gender and course stream — all checked, no guesses.", ""),
        ("✦", "Guide with sources", "Ask about documents, steps or deadlines and get a structured plan linked to the official scheme page.", "gold"),
        ("✓", "Track every application", "Save schemes, move them through your pipeline and export a deadline calendar you can act on.", "coral"),
    ]), unsafe_allow_html=True)

    if st.session_state.pop("_seed_profile", False):
        _profile_widgets(st.session_state.get("profile_prefill") or {})
    if "pf_name" not in st.session_state:
        _profile_widgets(st.session_state.get("profile_prefill") or {})

    st.markdown(
        C.section_head(
            "Step 01 — eligibility profile",
            "Tell us about you. We'll do the <em>matchmaking</em>.",
            "Takes under a minute. No documents needed yet — just your academic and family details.",
        ),
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.62, 0.88], gap="large")
    with left:
        with st.form("profile_form"):
            st.markdown(
                '<div class="sg-card-top"><span class="sg-badge b-open">Profile builder</span></div>'
                '<h3 class="sg-mini-title" style="font-size:1.55rem;margin-bottom:.8rem">Your details</h3>',
                unsafe_allow_html=True,
            )
            f1, f2 = st.columns(2)
            with f1:
                st.text_input("Full name", key="pf_name", placeholder="Ravi Kumar")
            with f2:
                st.text_input("Email address", key="pf_email", placeholder="ravi@example.com")

            g1, g2, g3 = st.columns(3)
            with g1:
                st.selectbox("Academic level", _opts(LEVELS, st.session_state.pf_level), key="pf_level")
            with g2:
                st.number_input("Percentage / CGPA (%)", min_value=0.0, max_value=100.0, step=0.5, key="pf_pct")
            with g3:
                st.number_input("Annual family income (₹)", min_value=0, max_value=1000000000, step=10000, key="pf_income")

            h1, h2, h3 = st.columns(3)
            with h1:
                st.selectbox("Category", _opts(CATEGORIES, st.session_state.pf_category), key="pf_category")
            with h2:
                st.selectbox("Gender", _opts(GENDERS, st.session_state.pf_gender), key="pf_gender")
            with h3:
                st.selectbox("Domicile state", _opts(STATES, st.session_state.pf_state), key="pf_state")

            st.selectbox(
                "Course stream",
                _opts(STREAMS, st.session_state.pf_stream),
                key="pf_stream",
                help="Pick the closest stream. Engineering covers Mechanical, Civil and similar branches.",
            )
            submitted = st.form_submit_button("Find my scholarships →", type="primary", use_container_width=True)

        if submitted:
            name = str(st.session_state.pf_name or "").strip()
            email = str(st.session_state.pf_email or "").strip().lower()
            if len(name) < 2:
                st.error("Please enter your full name.")
            elif not EMAIL_RE.match(email):
                st.error("Please enter a valid email address.")
            else:
                profile = {
                    "name": name,
                    "email": email,
                    "academic_level": st.session_state.pf_level,
                    "percentage": float(st.session_state.pf_pct),
                    "annual_income": int(st.session_state.pf_income),
                    "category": st.session_state.pf_category,
                    "domicile_state": st.session_state.pf_state,
                    "gender": st.session_state.pf_gender,
                    "course_stream": st.session_state.pf_stream,
                }
                ok_s, saved = _request("POST", "/student", json_body=profile, timeout=15)
                if not ok_s:
                    st.error(saved)
                else:
                    st.session_state.student = profile
                    st.session_state.student_email = email
                    st.session_state.student_id = saved.get("student_id")
                    st.session_state.profile_prefill = None
                    with st.spinner("Checking every scheme against your profile…"):
                        ok_m, data_m = _request("POST", "/match", params={"top_k": 12}, json_body=profile, timeout=90)
                    if ok_m:
                        st.session_state.matches = data_m.get("matches", [])
                        st.session_state.match_meta = {
                            "total_eligible": data_m.get("total_eligible", len(st.session_state.matches)),
                            "total_schemes": data_m.get("total_schemes"),
                            "total_active": data_m.get("total_active"),
                            "urgent": data_m.get("urgent"),
                            "expired": data_m.get("expired"),
                        }
                    else:
                        st.session_state.matches = None
                        st.session_state.match_meta = None
                        flash("err", f"Profile saved, but matching failed: {data_m}")
                    clear_api_cache()
                    go("Matches")

    with right:
        st.markdown(C.compact("""
        <div class="sg-detail-card">
          <div class="sg-card-top"><span class="sg-badge b-ai">What you unlock</span></div>
          <h2 style="font-size:1.55rem">Built around your profile</h2>
          <ul class="sg-float-list" style="gap:.55rem;margin-top:.4rem">
            <li><span><b>Ranked matches</b> with a score, fit reasons and a full cutoff breakdown.</span></li>
            <li><span><b>Eligibility checks</b> for any of the active schemes you open.</span></li>
            <li><span><b>Application guide</b> with documents, steps and deadline notes.</span></li>
            <li><span><b>Tracker + exportable calendar</b> so nothing slips past.</span></li>
          </ul>
        </div>
        """), unsafe_allow_html=True)
        if st.button("Try a demo profile", use_container_width=True, key="demo_profile"):
            st.session_state.profile_prefill = dict(DEMO_PROFILE)
            st.session_state["_seed_profile"] = True
            flash("ok", "Demo profile loaded — press Find my scholarships.")
            st.rerun()
        st.caption("Demo: Ravi Kumar · UG · 85% · ₹4,00,000 · General · Karnataka · Computer Science")


# ---------------------------------------------------------------------------
# MATCHES
# ---------------------------------------------------------------------------
def _run_live_match(profile: dict, top_k: int = 12, include_expired: bool = True):
    return _request(
        "POST", "/match",
        params={"top_k": top_k, "include_expired": "true" if include_expired else "false"},
        json_body=profile, timeout=90,
    )


def _store_match_payload(data: dict):
    st.session_state.matches = data.get("matches", [])
    st.session_state.match_meta = {
        "total_eligible": data.get("total_eligible", len(data.get("matches", []))),
        "total_schemes": data.get("total_schemes"),
        "total_active": data.get("total_active"),
        "urgent": data.get("urgent"),
        "expired": data.get("expired"),
    }


def page_matches():
    if not st.session_state.student:
        st.markdown(C.page_head("Matches", "Your matches are waiting for a <em>profile</em>."), unsafe_allow_html=True)
        st.markdown(C.empty_state("◎", "Build your profile first", "It takes under a minute and unlocks ranked matches, guidance and the tracker."), unsafe_allow_html=True)
        c1, _ = st.columns([1.2, 3])
        with c1:
            if st.button("Build my profile →", type="primary", use_container_width=True, key="matches_build_profile"):
                go("Home")
        return

    student = st.session_state.student
    if st.session_state.matches is None:
        with st.spinner("Finding your best-fit schemes…"):
            ok, data = _run_live_match(student, top_k=12)
        if ok:
            _store_match_payload(data)
        else:
            st.markdown(C.page_head("Matches", "Ranked for <em>you</em>."), unsafe_allow_html=True)
            st.markdown(C.note(C.esc(data), "err"), unsafe_allow_html=True)
            if st.button("Retry matching", type="primary", key="matches_retry"):
                st.rerun()
            return

    matches = st.session_state.matches or []
    meta = st.session_state.match_meta or {}
    total_eligible = meta.get("total_eligible", len(matches))
    total_active = meta.get("total_active")
    urgent = meta.get("urgent", 0)
    expired = meta.get("expired", 0)
    top_pct = round(max([float(m.get("score", 0)) for m in matches] or [0]) * 100)
    first_name = str(student.get("name", "")).split(" ")[0]

    st.markdown(C.page_head(
        "Matches",
        f"{C.esc(first_name)}, here are your <em>best-fit</em> schemes.",
        f"Evaluated against {C.esc(meta.get('total_schemes', 'all'))} active schemes using your eligibility cutoffs, "
        "eligibility strength and relevance. Open any scheme for a full guide.",
    ), unsafe_allow_html=True)

    st.markdown(C.kpi_grid([
        ("Eligible schemes", total_eligible, "Meet every hard cutoff", ""),
        ("Open right now", total_active if total_active is not None else "—", "Applications still accepted", "blue"),
        ("Closing within 7 days", urgent, "Prioritise these first", "coral"),
        ("Top match score", f"{top_pct}%", "Highest composite fit", "gold"),
    ]), unsafe_allow_html=True)

    a1, a2, _ = st.columns([1.25, 1.0, 3.2])
    with a1:
        if st.button("Refresh matches", use_container_width=True, key="matches_refresh"):
            with st.spinner("Re-running matching…"):
                ok, data = _run_live_match(student, top_k=12)
            if ok:
                _store_match_payload(data)
                flash("ok", "Matches updated")
            else:
                flash("err", data)
            st.rerun()
    with a2:
        if st.button("Edit profile", use_container_width=True, key="matches_edit"):
            edit_profile()

    f1, f2, f3 = st.columns([2.1, 1.15, 1.25])
    with f1:
        query = st.text_input("Search matches", key="match_q", placeholder="Scheme name or keyword")
    providers_in_matches = [p for p in PROVIDERS if any((m.get("provider") == p) for m in matches)]
    others = sorted({m.get("provider") or "Other" for m in matches} - set(providers_in_matches))
    with f2:
        provider = st.selectbox("Provider", ["All providers"] + providers_in_matches + others, key="match_provider")
    with f3:
        sort_by = st.selectbox("Sort by", ["Best match", "Deadline soonest", "Name A–Z"], key="match_sort")

    if expired:
        st.markdown(
            C.note(f"{expired} eligible scheme(s) have already closed for this cycle and are listed after open schemes.", "info"),
            unsafe_allow_html=True,
        )

    filtered = list(matches)
    if provider != "All providers":
        filtered = [m for m in filtered if m.get("provider") == provider]
    if query.strip():
        tokens = [t for t in query.lower().split() if t]
        filtered = [
            m for m in filtered
            if all(t in f"{m.get('name', '')} {m.get('description', '')} {m.get('provider', '')}".lower() for t in tokens)
        ]
    if sort_by == "Deadline soonest":
        filtered.sort(key=lambda m: (m.get("days_left") if m.get("days_left") is not None and m.get("days_left") >= 0 else 99999, -float(m.get("score", 0))))
    elif sort_by == "Name A–Z":
        filtered.sort(key=lambda m: str(m.get("name", "")).lower())
    else:
        filtered.sort(key=lambda m: (1 if m.get("deadline_status") == "expired" else 0, -float(m.get("score", 0))))

    st.caption(f"Showing {len(filtered)} of {len(matches)} top matches · {total_eligible} eligible in total")

    if not filtered:
        st.markdown(C.empty_state("◎", "No matches fit these filters", "Try clearing the search, switching provider, or editing your profile to widen the eligible pool."), unsafe_allow_html=True)
        return

    tracked_ids = get_tracked_ids()
    st.session_state.tracked_ids = tracked_ids

    for match in filtered:
        mid = int(match["id"])
        is_tracked = mid in tracked_ids
        st.markdown(C.compact(C.match_card(match, tracked=is_tracked)), unsafe_allow_html=True)
        b1, b2, _ = st.columns([1.3, 1.3, 2.6])
        with b1:
            if st.button("Open application guide →", key=f"m_guide_{mid}", type="primary", use_container_width=True):
                open_guide(mid)
        with b2:
            if st.button(
                "In tracker ✓" if is_tracked else "Track application",
                key=f"m_track_{mid}",
                disabled=is_tracked,
                use_container_width=True,
            ):
                track_scheme(mid)


# ---------------------------------------------------------------------------
# EXPLORE
# ---------------------------------------------------------------------------
EXPLORE_FILTER_KEYS = [
    "ex_q", "ex_provider", "ex_level", "ex_state", "ex_category", "ex_stream", "ex_income",
]


def page_explore():
    if st.session_state.pop("_reset_explore", False):
        for key in EXPLORE_FILTER_KEYS:
            st.session_state.pop(key, None)
        st.session_state.explore_page = 1

    st.markdown(C.page_head(
        "Explore",
        "Every scheme, <em>one shelf</em>.",
        "Search and filter the full catalogue by provider, level, state, category, stream and income. "
        "Track any scheme you like or open its guide.",
    ), unsafe_allow_html=True)

    with st.container(border=True):
        r1c1, r1c2, r1c3 = st.columns([2.0, 1.0, 1.0])
        with r1c1:
            st.text_input("Search schemes", key="ex_q", placeholder="Name, keyword, provider or deadline")
        with r1c2:
            st.selectbox("Provider", ["All providers"] + PROVIDERS, key="ex_provider")
        with r1c3:
            st.selectbox("Level", ["All levels"] + LEVELS, key="ex_level")
        r2c1, r2c2, r2c3, r2c4 = st.columns([1.05, 1.0, 1.15, 1.0])
        with r2c1:
            st.selectbox("State", ["All states"] + STATES, key="ex_state")
        with r2c2:
            st.selectbox("Category", ["All categories"] + CATEGORIES, key="ex_category")
        with r2c3:
            st.selectbox("Course stream", ["All streams"] + STREAMS, key="ex_stream")
        with r2c4:
            st.number_input(
                "Income (optional)", min_value=0, max_value=1000000000, step=50000,
                key="ex_income", help="Show schemes whose income ceiling covers this amount. 0 ignores income.",
            )

    params = []
    q = str(st.session_state.get("ex_q") or "").strip()
    if q:
        params.append(("q", q))
    if st.session_state.get("ex_provider", "All providers") != "All providers":
        params.append(("provider", st.session_state.ex_provider))
    if st.session_state.get("ex_level", "All levels") != "All levels":
        params.append(("level", st.session_state.ex_level))
    if st.session_state.get("ex_state", "All states") != "All states":
        params.append(("state", st.session_state.ex_state))
    if st.session_state.get("ex_category", "All categories") != "All categories":
        params.append(("category", st.session_state.ex_category))
    if st.session_state.get("ex_stream", "All streams") != "All streams":
        params.append(("stream", st.session_state.ex_stream))
    income = int(st.session_state.get("ex_income") or 0)
    if income > 0:
        params.append(("income", str(income)))

    ok, data = api_get_cached("/schemes", tuple(sorted(params)))
    if not ok:
        st.markdown(C.note(C.esc(data), "err"), unsafe_allow_html=True)
        return

    schemes = data.get("schemes", [])
    total = int(data.get("total", len(schemes)))
    total_all = int(data.get("total_all", total))
    active_filters = len(params)

    info_col, reset_col = st.columns([4, 1])
    with info_col:
        filter_text = f" · {active_filters} filter(s) applied" if active_filters else " · showing the full catalogue"
        st.caption(f"{total} of {total_all} active schemes{filter_text}")
    with reset_col:
        if st.button("Reset filters", key="ex_reset", use_container_width=True, disabled=active_filters == 0):
            st.session_state["_reset_explore"] = True
            st.rerun()

    if not schemes:
        st.markdown(C.empty_state("◎", "Nothing matches those filters", "Try a broader keyword, reset some filters, or check a different state or category."), unsafe_allow_html=True)
        return

    total_pages = max(1, (total + PAGE_SIZE_EXPLORE - 1) // PAGE_SIZE_EXPLORE)
    page = min(max(1, int(st.session_state.explore_page or 1)), total_pages)
    st.session_state.explore_page = page
    start = (page - 1) * PAGE_SIZE_EXPLORE
    page_items = schemes[start:start + PAGE_SIZE_EXPLORE]

    tracked_ids = get_tracked_ids()
    st.session_state.tracked_ids = tracked_ids

    cols = st.columns(2, gap="medium")
    for index, scheme in enumerate(page_items):
        sid = int(scheme["id"])
        is_tracked = sid in tracked_ids
        with cols[index % 2]:
            with st.container(border=True):
                st.markdown(C.compact(C.compact_scheme_card(scheme)), unsafe_allow_html=True)
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("View guide →", key=f"ex_guide_{sid}", type="primary", use_container_width=True):
                        open_guide(sid)
                with b2:
                    if st.button(
                        "In tracker ✓" if is_tracked else "Track",
                        key=f"ex_track_{sid}", disabled=is_tracked, use_container_width=True,
                    ):
                        track_scheme(sid)

    p1, p2, p3 = st.columns([1, 1.4, 1])
    with p1:
        if st.button("← Previous", key="ex_prev", disabled=page <= 1, use_container_width=True):
            st.session_state.explore_page = page - 1
            st.rerun()
    with p2:
        st.markdown(
            f'<div style="text-align:center;padding:.55rem 0;font-family:JetBrains Mono,monospace;'
            f'font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;color:#68766F">'
            f'Page {page} of {total_pages} &middot; {total} schemes</div>',
            unsafe_allow_html=True,
        )
    with p3:
        if st.button("Next →", key="ex_next", disabled=page >= total_pages, use_container_width=True):
            st.session_state.explore_page = page + 1
            st.rerun()


# ---------------------------------------------------------------------------
# GUIDE
# ---------------------------------------------------------------------------
QUICK_QUESTIONS = [
    ("Documents needed?", "What documents do I need and how do I apply?"),
    ("How do I apply?", "Give me the step-by-step application process."),
    ("Key dates?", "What are the important dates and deadline for this scheme?"),
    ("Am I eligible?", "Am I eligible for this scheme based on my profile?"),
]


def _on_guide_scheme_change():
    mapping = st.session_state.get("_guide_label_map") or {}
    chosen = mapping.get(st.session_state.guide_scheme_select)
    if chosen is not None:
        st.session_state.selected_scheme_id = int(chosen)
    st.session_state.guide_result = None


def page_guide():
    # Text-area state must be initialised before the widget is created and may
    # only be changed before instantiating it (or inside a callback).
    if "_pending_guide_question" in st.session_state:
        st.session_state["guide_question"] = str(st.session_state.pop("_pending_guide_question"))
    elif "guide_question" not in st.session_state:
        st.session_state["guide_question"] = QUICK_QUESTIONS[0][1]

    st.markdown(C.page_head(
        "Guide",
        "Your personal <em>application plan</em>.",
        "Pick any scheme, check your eligibility at a glance, then ask about documents, steps or deadlines. "
        "Answers are grounded in the scheme's official details.",
    ), unsafe_allow_html=True)

    ok, data = api_get_cached("/schemes", ())
    if not ok:
        st.markdown(C.note(C.esc(data), "err"), unsafe_allow_html=True)
        return
    schemes = data.get("schemes", [])
    if not schemes:
        st.markdown(C.empty_state("✦", "No active schemes", "Add or activate schemes from the Admin page."), unsafe_allow_html=True)
        return
    by_id = {int(s["id"]): s for s in schemes}
    id_by_label = {
        f"{s['name']}  ·  {s.get('provider', '')}  ·  {C.fmt_date(s.get('deadline'))}": int(s["id"])
        for s in schemes
    }
    labels = list(id_by_label.keys())
    st.session_state["_guide_label_map"] = id_by_label

    if "guide_scheme_select" not in st.session_state or st.session_state.guide_scheme_select not in id_by_label:
        wanted = st.session_state.selected_scheme_id
        st.session_state["guide_scheme_select"] = next(
            (label for label, scheme_id in id_by_label.items() if scheme_id == wanted), labels[0]
        )
    st.selectbox(
        "Choose a scheme",
        labels,
        key="guide_scheme_select",
        on_change=_on_guide_scheme_change,
    )
    chosen_id = id_by_label.get(st.session_state.guide_scheme_select, int(schemes[0]["id"]))
    st.session_state.selected_scheme_id = chosen_id
    scheme = by_id[chosen_id]
    sid = int(scheme["id"])
    student = st.session_state.student

    left, right = st.columns([1.02, 1.6], gap="large")
    with left:
        st.markdown(C.compact(C.scheme_summary_card(scheme)), unsafe_allow_html=True)
        if student:
            ok_e, result = _request(
                "POST", "/eligibility",
                json_body={"scheme_id": sid, "profile": student}, timeout=15,
            )
            if ok_e:
                st.markdown(C.compact(C.eligibility_panel(result)), unsafe_allow_html=True)
            else:
                st.markdown(C.note(C.esc(result), "err"), unsafe_allow_html=True)
        else:
            st.markdown(C.compact("""
            <div class="sg-elig">
              <div class="sg-elig-head"><h3>Eligibility check</h3></div>
              <p class="sg-mini-desc" style="margin:0">Build your profile to check every cutoff for this scheme automatically.</p>
            </div>
            """), unsafe_allow_html=True)
        tracked_ids = get_tracked_ids()
        st.session_state.tracked_ids = tracked_ids
        is_tracked = sid in tracked_ids
        if st.button("In tracker ✓" if is_tracked else "Track this scheme", key=f"guide_track_{sid}", disabled=is_tracked, use_container_width=True):
            track_scheme(sid)

    with right:
        with st.container(border=True):
            st.text_area("Ask about this scheme", key="guide_question", height=110)
            q1, q2 = st.columns(2)
            q3, q4 = st.columns(2)
            qcols = [q1, q2, q3, q4]
            for index, (short_label, full_question) in enumerate(QUICK_QUESTIONS):
                with qcols[index]:
                    if st.button(short_label, key=f"guide_quick_{index}", use_container_width=True):
                        st.session_state["_pending_guide_question"] = full_question
                        st.session_state["_auto_guide"] = True
                        st.rerun()
            generate_clicked = st.button("Generate guidance →", key="guide_generate", type="primary", use_container_width=True)
            auto = bool(st.session_state.pop("_auto_guide", False))

        gen_error = None
        if generate_clicked or auto:
            question = str(st.session_state.get("guide_question") or "").strip()
            if not question:
                gen_error = "Type a question about this scheme first."
            else:
                with st.spinner("Reading official details and drafting your plan…"):
                    ok_g, payload = _request(
                        "POST", "/guide",
                        json_body={
                            "scheme_id": sid,
                            "question": question,
                            "student_profile": student or None,
                        },
                        timeout=95,
                    )
                if ok_g:
                    st.session_state.guide_result = {
                        "scheme_id": sid,
                        "scheme_name": scheme["name"],
                        "answer": payload.get("answer", ""),
                        "sources": payload.get("sources", []),
                        "ai_generated": bool(payload.get("ai_generated")),
                    }
                else:
                    gen_error = payload
        if gen_error:
            st.markdown(C.note(C.esc(gen_error), "err"), unsafe_allow_html=True)

        result = st.session_state.guide_result
        if result and result.get("scheme_id") == sid:
            with st.container(border=True):
                st.markdown(
                    C.compact(C.guide_answer_head(result.get("scheme_name") or scheme["name"], bool(result.get("ai_generated")))),
                    unsafe_allow_html=True,
                )
                st.markdown(result.get("answer", ""))
                sources = [s for s in (result.get("sources") or []) if s]
                source_html = "".join(
                    f'<a class="sg-link" style="margin-top:0" href="{C.esc(s)}" target="_blank" rel="noopener noreferrer">Official portal ↗</a>'
                    if str(s).startswith("http") else f'<span>{C.esc(s)}</span>'
                    for s in sources
                )
                st.markdown(f'<div class="sg-guide-source"><span>Source</span>{source_html}</div>', unsafe_allow_html=True)
            c_clear, _ = st.columns([1, 2.4])
            with c_clear:
                if st.button("Clear guidance", key="guide_clear", use_container_width=True):
                    st.session_state.guide_result = None
                    st.rerun()
        else:
            st.markdown(C.empty_state("✦", "Ready when you are", "Choose a quick question or type your own, then generate a personalised checklist and step-by-step plan. You can ask follow-ups any time."), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# TRACKER
# ---------------------------------------------------------------------------
def page_tracker():
    st.markdown(C.page_head(
        "Tracker",
        "From shortlist to <em>submitted</em>.",
        "Move each scheme through your personal pipeline, keep notes and jump back to its guide whenever you need it.",
    ), unsafe_allow_html=True)

    email = st.session_state.student_email
    if not email:
        st.markdown(C.empty_state("✓", "No profile yet", "Build your profile and save a few matches to start tracking applications."), unsafe_allow_html=True)
        c1, _ = st.columns([1.2, 3])
        with c1:
            if st.button("Build my profile →", type="primary", use_container_width=True, key="tracker_build"):
                go("Home")
        return

    ok, data = api_get_cached("/applications", (("student_email", email),))
    if not ok:
        st.markdown(C.note(C.esc(data), "err"), unsafe_allow_html=True)
        return
    apps = data.get("applications", [])
    st.session_state.tracked_ids = {int(a["scheme_id"]) for a in apps}

    counts = {k: 0 for k in APP_KEYS}
    for app in apps:
        if app.get("status") in counts:
            counts[app["status"]] += 1
    st.markdown(C.kpi_grid([
        ("Shortlisted", counts["shortlisted"], "Saved to review", "gold"),
        ("Preparing docs", counts["preparing"], "Gathering documents", "blue"),
        ("Applied", counts["applied"], "Submitted to portal", ""),
        ("Approved", counts["approved"], "Scholarship confirmed", ""),
        ("Not selected", counts["rejected"], "Try again next cycle", "coral"),
    ]), unsafe_allow_html=True)

    if not apps:
        st.markdown(C.empty_state("✓", "Your tracker is empty", "Open your matches or explore the catalogue, then press Track to save schemes here."), unsafe_allow_html=True)
        b1, b2, _ = st.columns([1.25, 1.25, 2.5])
        with b1:
            if st.button("See my matches →", type="primary", use_container_width=True, key="tracker_to_matches"):
                go("Matches")
        with b2:
            if st.button("Explore all schemes", use_container_width=True, key="tracker_to_explore"):
                go("Explore")
        return

    reverse_labels = {v: k for k, v in APP_LABELS.items()}
    f1, _ = st.columns([1.2, 2.8])
    with f1:
        selected_label = st.selectbox(
            "Filter by status", ["All statuses"] + [APP_LABELS[k] for k in APP_KEYS], key="tr_filter"
        )
    filtered = apps
    if selected_label != "All statuses":
        wanted_status = reverse_labels.get(selected_label)
        filtered = [a for a in apps if a.get("status") == wanted_status]

    if not filtered:
        st.markdown(C.note("No tracked schemes have this status yet."), unsafe_allow_html=True)
        return

    for app in filtered:
        aid = int(app["id"])
        status = app.get("status") if app.get("status") in APP_KEYS else "shortlisted"
        with st.container(border=True):
            st.markdown(C.compact(C.tracker_card(app)), unsafe_allow_html=True)
            if st.session_state.confirm_remove == aid:
                st.markdown(C.note("Click <b>Confirm</b> to remove this scheme from your tracker. This cannot be undone.", "err"), unsafe_allow_html=True)
            c1, c2, c3, c4, c5 = st.columns([1.15, 2.1, 0.85, 0.8, 1.05])
            status_labels = [APP_LABELS[k] for k in APP_KEYS]
            with c1:
                st.selectbox(
                    "Status", status_labels, index=status_labels.index(APP_LABELS.get(status, "Shortlisted")),
                    key=f"tr_status_{aid}",
                )
            with c2:
                st.text_input("Notes", value=str(app.get("notes") or ""), key=f"tr_notes_{aid}", placeholder="Portal reference no., pending docs…")
            with c3:
                st.markdown('<div style="height:.95rem"></div>', unsafe_allow_html=True)
                if st.button("Update", key=f"tr_update_{aid}", type="primary", use_container_width=True):
                    chosen_label = st.session_state.get(f"tr_status_{aid}", APP_LABELS.get(status))
                    ok_u, res_u = _request(
                        "PATCH", f"/applications/{aid}",
                        json_body={
                            "status": reverse_labels.get(chosen_label, status),
                            "notes": st.session_state.get(f"tr_notes_{aid}", ""),
                        },
                        timeout=15,
                    )
                    if ok_u:
                        clear_api_cache()
                        flash("ok", "Application updated")
                    else:
                        flash("err", res_u)
                    st.rerun()
            with c4:
                st.markdown('<div style="height:.95rem"></div>', unsafe_allow_html=True)
                if st.button("Guide", key=f"tr_guide_{aid}", use_container_width=True):
                    open_guide(app["scheme_id"])
            with c5:
                st.markdown('<div style="height:.95rem"></div>', unsafe_allow_html=True)
                remove_label = "Confirm" if st.session_state.confirm_remove == aid else "Remove"
                if st.button(remove_label, key=f"tr_remove_{aid}", use_container_width=True):
                    if st.session_state.confirm_remove == aid:
                        ok_d, res_d = _request("DELETE", f"/applications/{aid}", timeout=15)
                        st.session_state.confirm_remove = None
                        if ok_d:
                            clear_api_cache()
                            flash("ok", "Removed from tracker")
                        else:
                            flash("err", res_d)
                    else:
                        st.session_state.confirm_remove = aid
                    st.rerun()


# ---------------------------------------------------------------------------
# DEADLINES
# ---------------------------------------------------------------------------
def _build_checklist_text(items) -> str:
    lines = [
        "SCHOLARGUIDE AI — APPLICATION PREP CHECKLIST",
        "Generated " + date.today().strftime("%d %b %Y"),
        "=" * 52,
        "",
        "COMMON DOCUMENTS (keep scanned copies ready)",
        "  [ ] Academic mark sheets & passing certificates",
        "  [ ] Photo ID (Aadhaar / PAN / Voter ID) and passport photo",
        "  [ ] Family income certificate",
        "  [ ] Category / caste certificate (if applicable)",
        "  [ ] Domicile / residence certificate",
        "  [ ] Bank passbook (Aadhaar-linked student account)",
        "  [ ] Admission proof / bonafide certificate",
        "",
        "SCHEMES & DEADLINES",
    ]
    for item in items:
        lines.extend([
            "",
            f"[ ] {item.get('name')} ({item.get('provider')})",
            f"    Deadline: {C.fmt_date(item.get('deadline'))} ({C.days_text(item.get('days_left'), item.get('deadline_status'))})",
            f"    Portal:   {item.get('source_url') or 'Check official provider portal'}",
            f"    Docs:     mark sheets, ID, income, category, domicile, bank passbook",
            "    Status:   [ ] docs collected  [ ] form filled  [ ] submitted",
        ])
    return "\n".join(lines)


def page_deadlines():
    st.markdown(C.page_head(
        "Deadlines",
        "Never miss a <em>closing date</em>.",
        "A month-by-month view of upcoming deadlines with CSV exports and a printable preparation checklist.",
    ), unsafe_allow_html=True)

    student = st.session_state.student
    items = []
    label = "All active schemes"
    meta = {}
    if student:
        with st.spinner("Loading your deadline calendar…"):
            ok, data = _run_live_match(student, top_k=60, include_expired=False)
        if ok:
            items = data.get("matches", [])
            meta = {
                "expired": data.get("expired", 0),
                "total_schemes": data.get("total_schemes"),
            }
            label = "Eligible for your profile"
        else:
            st.markdown(C.note(C.esc(data), "err"), unsafe_allow_html=True)
    if not student or not items:
        if not student:
            ok_d, data_d = api_get_cached("/deadlines", (("days", "3650"), ("limit", "500")))
            if not ok_d:
                st.markdown(C.note(C.esc(data_d), "err"), unsafe_allow_html=True)
                return
            items = data_d.get("deadlines", [])
        elif not items:
            st.markdown(
                C.empty_state("◷", "No upcoming eligible deadlines", "Your eligible schemes have closed for this cycle. Check Explore for other schemes or edit your profile."),
                unsafe_allow_html=True,
            )

    upcoming = [i for i in items if i.get("days_left") is not None and i.get("days_left") >= 0]
    upcoming.sort(key=lambda x: (x.get("days_left", 99999), x.get("name", "")))

    week = sum(1 for i in upcoming if i.get("days_left", 99) <= 7)
    month = sum(1 for i in upcoming if i.get("days_left", 99) <= 30)
    last = max([i.get("days_left", 0) for i in upcoming] or [0])
    st.markdown(C.kpi_grid([
        ("Upcoming deadlines", len(upcoming), label, ""),
        ("Next 7 days", week, "Urgent — act now", "coral"),
        ("Next 30 days", month, "Plan your submissions", "gold"),
        ("Calendar span", f"{last}d", "Furthest listed deadline", "blue"),
    ]), unsafe_allow_html=True)

    if meta.get("expired"):
        st.markdown(
            C.note(f"{meta['expired']} eligible scheme(s) have already closed this cycle and are not shown on the calendar.", "info"),
            unsafe_allow_html=True,
        )

    if upcoming:
        st.markdown(C.section_head("Calendar", f"<em>{len(upcoming)}</em> deadlines ahead.", f"Showing {label.lower()}, grouped by month."), unsafe_allow_html=True)
        st.markdown(C.compact(C.timeline_html(upcoming, limit=60)), unsafe_allow_html=True)
        if len(upcoming) > 60:
            st.caption(f"Showing the first 60 of {len(upcoming)} upcoming deadlines. Export the CSV for the full list.")
    elif student:
        st.markdown(C.note("No upcoming deadlines to display right now."), unsafe_allow_html=True)

    # Exports --------------------------------------------------------------
    st.markdown(C.section_head("Exports", "Take your plan <em>with you</em>.", "Download a spreadsheet for tracking or a printable checklist for your desk."), unsafe_allow_html=True)

    export_items = upcoming if upcoming else items
    match_rows = []
    for m in export_items:
        match_rows.append([
            m.get("name", ""), m.get("provider", ""), m.get("level", ""),
            round(float(m.get("score", 0)) * 100) if m.get("score") is not None else "",
            m.get("deadline", ""), m.get("days_left", ""),
            f"{float(m.get('min_percentage') or 0):g}",
            m.get("max_income", ""), m.get("source_url", ""), (m.get("description") or "").replace("\n", " "),
        ])
    matches_csv = C.csv_bytes(
        ["Scheme", "Provider", "Level", "Match %", "Deadline", "Days Left", "Min %", "Max Income", "Source URL", "Description"],
        match_rows,
    )

    tracker_rows = []
    if st.session_state.student_email:
        ok_a, data_a = api_get_cached("/applications", (("student_email", st.session_state.student_email),))
        if ok_a:
            for a in data_a.get("applications", []):
                tracker_rows.append([
                    a.get("scheme_name", ""), a.get("provider", ""), APP_LABELS.get(a.get("status"), a.get("status", "")),
                    a.get("deadline", ""), a.get("days_left", ""), (a.get("notes") or "").replace("\n", " "),
                    a.get("applied_at", ""), a.get("updated_at", ""), a.get("source_url", ""),
                ])
    tracker_csv = C.csv_bytes(
        ["Scheme", "Provider", "Status", "Deadline", "Days Left", "Notes", "Applied At", "Updated At", "Source URL"],
        tracker_rows,
    )
    checklist_txt = _build_checklist_text(export_items[:30]).encode("utf-8")

    d1, d2, d3 = st.columns(3)
    with d1:
        st.download_button(
            "Download matches (CSV)", data=matches_csv, file_name="scholarguide_matches.csv",
            mime="text/csv", use_container_width=True, key="dl_matches", disabled=not match_rows,
        )
    with d2:
        st.download_button(
            "Download tracker (CSV)", data=tracker_csv, file_name="scholarguide_tracker.csv",
            mime="text/csv", use_container_width=True, key="dl_tracker", disabled=not tracker_rows,
        )
    with d3:
        st.download_button(
            "Download prep checklist", data=checklist_txt, file_name="scholarguide_checklist.txt",
            mime="text/plain", use_container_width=True, key="dl_checklist", disabled=not export_items,
        )
    if not tracker_rows:
        st.caption("Track at least one scheme to enable the tracker CSV export.")


# ---------------------------------------------------------------------------
# ADMIN
# ---------------------------------------------------------------------------
SCHEME_LEVEL_OPTIONS = ["UG", "PG", "PhD", "School", "UG/PG", "All", "School/UG"]


def scheme_form(prefix: str, existing: dict | None, submit_label: str, show_active: bool = False):
    existing = existing or {}
    provider_opts = _opts(PROVIDERS, existing.get("provider"))
    level_opts = _opts(SCHEME_LEVEL_OPTIONS, existing.get("level"))
    try:
        default_deadline = datetime.strptime(str(existing.get("deadline") or "")[:10], "%Y-%m-%d").date()
    except ValueError:
        default_deadline = date(2027, 3, 31)

    defaults = {
        "name": str(existing.get("name") or ""),
        "provider": str(existing.get("provider") or "Central"),
        "level": str(existing.get("level") or "UG"),
        "deadline": default_deadline,
        "minpct": float(existing.get("min_percentage") or 0),
        "maxinc": int(existing.get("max_income") or 999999999),
        "states": str(existing.get("eligible_states") or "All"),
        "categories": str(existing.get("eligible_categories") or "All"),
        "genders": str(existing.get("eligible_genders") or "All"),
        "streams": str(existing.get("course_streams") or "All"),
        "description": str(existing.get("description") or ""),
        "source": str(existing.get("source_url") or ""),
        "active": bool(existing.get("is_active", 1)),
    }
    for key, value in defaults.items():
        full = f"{prefix}_{key}"
        if full not in st.session_state:
            st.session_state[full] = value

    with st.form(f"{prefix}_form"):
        st.text_input("Scheme name", key=f"{prefix}_name", placeholder="e.g. State Merit Scholarship 2027")
        r1, r2, r3 = st.columns(3)
        with r1:
            st.selectbox("Provider", provider_opts, key=f"{prefix}_provider")
        with r2:
            st.selectbox("Academic level", level_opts, key=f"{prefix}_level")
        with r3:
            st.date_input("Deadline", key=f"{prefix}_deadline", format="YYYY-MM-DD")
        r4, r5 = st.columns(2)
        with r4:
            st.number_input("Minimum percentage", min_value=0.0, max_value=100.0, step=1.0, key=f"{prefix}_minpct")
        with r5:
            st.number_input("Maximum family income (₹)", min_value=0, max_value=1000000000, step=10000, key=f"{prefix}_maxinc")
        r6, r7 = st.columns(2)
        with r6:
            st.text_input("Eligible states", key=f"{prefix}_states", help="Comma-separated state names, or All")
            st.text_input("Eligible genders", key=f"{prefix}_genders", help="Male, Female, Other or All")
        with r7:
            st.text_input("Eligible categories", key=f"{prefix}_categories", help="Comma-separated categories, or All")
            st.text_input("Course streams", key=f"{prefix}_streams", help="Comma-separated streams, or All")
        st.text_area("Description", key=f"{prefix}_description", height=90)
        st.text_input("Official source URL", key=f"{prefix}_source", placeholder="https://scholarships.gov.in")
        if show_active:
            st.checkbox("Active (visible to students)", key=f"{prefix}_active")
        submitted = st.form_submit_button(submit_label, type="primary", use_container_width=True)

    deadline_value = st.session_state.get(f"{prefix}_deadline")
    payload = {
        "name": str(st.session_state.get(f"{prefix}_name") or "").strip(),
        "provider": st.session_state.get(f"{prefix}_provider") or "Central",
        "level": st.session_state.get(f"{prefix}_level") or "UG",
        "min_percentage": float(st.session_state.get(f"{prefix}_minpct") or 0),
        "max_income": int(st.session_state.get(f"{prefix}_maxinc") or 0),
        "eligible_states": str(st.session_state.get(f"{prefix}_states") or "All").strip() or "All",
        "eligible_categories": str(st.session_state.get(f"{prefix}_categories") or "All").strip() or "All",
        "eligible_genders": str(st.session_state.get(f"{prefix}_genders") or "All").strip() or "All",
        "course_streams": str(st.session_state.get(f"{prefix}_streams") or "All").strip() or "All",
        "deadline": str(deadline_value) if deadline_value else "",
        "description": str(st.session_state.get(f"{prefix}_description") or "").strip(),
        "source_url": str(st.session_state.get(f"{prefix}_source") or "").strip(),
    }
    if show_active:
        payload["is_active"] = 1 if st.session_state.get(f"{prefix}_active") else 0
    return submitted, payload


def page_admin():
    st.markdown(C.page_head(
        "Admin",
        "Catalogue <em>control room</em>.",
        "Monitor coverage, add or edit schemes, deactivate outdated ones and re-index the AI search store. "
        "Every change is written to the audit log.",
    ), unsafe_allow_html=True)

    ok_s, stats = api_get_cached("/stats", ())
    if not ok_s:
        st.markdown(C.note(C.esc(stats), "err"), unsafe_allow_html=True)
        return

    st.markdown(C.kpi_grid([
        ("Active schemes", stats.get("schemes_active", 0), f"of {stats.get('schemes_total', 0)} in catalogue", ""),
        ("Students", stats.get("students", 0), "profiles saved", "blue"),
        ("Tracked applications", stats.get("applications", 0), "across all students", "gold"),
        ("Closing ≤ 30 days", stats.get("deadlines_30d", 0), "active schemes", "coral"),
        ("Closed cycles", stats.get("expired", 0), "past their deadline", ""),
    ]), unsafe_allow_html=True)

    d1, d2, d3 = st.columns(3)
    with d1:
        st.markdown(
            '<div class="sg-detail-card" style="margin-bottom:0"><h2 style="font-size:1.3rem;margin-top:0">By provider</h2>'
            + C.bars_html(stats.get("providers") or {}) + '</div>',
            unsafe_allow_html=True,
        )
    with d2:
        st.markdown(
            '<div class="sg-detail-card" style="margin-bottom:0"><h2 style="font-size:1.3rem;margin-top:0">By academic level</h2>'
            + C.bars_html(stats.get("levels") or {}, "gold") + '</div>',
            unsafe_allow_html=True,
        )
    with d3:
        app_counts = {APP_LABELS.get(k, k): v for k, v in (stats.get("application_statuses") or {}).items()}
        body = C.bars_html(app_counts) if app_counts else '<p class="sg-mini-desc" style="margin:.4rem 0 0">No tracked applications yet. Student pipeline counts will appear here.</p>'
        st.markdown(
            '<div class="sg-detail-card" style="margin-bottom:0"><h2 style="font-size:1.3rem;margin-top:0">Student pipeline</h2>'
            + body + '</div>',
            unsafe_allow_html=True,
        )

    a1, a2, _ = st.columns([1.4, 1.1, 2.8])
    with a1:
        if st.button("Re-index AI search", key="admin_reindex", type="primary", use_container_width=True):
            with st.spinner("Embedding schemes into the vector store…"):
                ok_i, res_i = _request("POST", "/admin/index", json_body={}, timeout=180)
            if ok_i:
                flash("ok", res_i.get("message", "Schemes indexed"))
            else:
                flash("err", res_i)
            clear_api_cache()
            st.rerun()
    with a2:
        if st.button("Refresh data cache", key="admin_refresh", use_container_width=True):
            clear_api_cache()
            flash("ok", "Fresh data loaded")
            st.rerun()

    tab_manage, tab_add, tab_audit = st.tabs(["Scheme manager", "Add a scheme", "Audit log"])

    # --- Manage -----------------------------------------------------------
    with tab_manage:
        ok_all, all_data = api_get_cached("/schemes", (("active_only", "false"),))
        if not ok_all:
            st.markdown(C.note(C.esc(all_data), "err"), unsafe_allow_html=True)
        else:
            all_schemes = all_data.get("schemes", [])
            edit_id = st.session_state.admin_edit_id
            if edit_id is not None:
                current = next((s for s in all_schemes if int(s["id"]) == int(edit_id)), None)
                if current:
                    with st.container(border=True):
                        st.markdown(
                            f'<div class="sg-card-top"><span class="sg-badge b-ai">Editing</span>'
                            f'{C.provider_badge(current.get("provider"))}'
                            f'<span class="sg-badge b-level">#{int(current["id"])}</span></div>'
                            f'<h3 class="sg-mini-title" style="font-size:1.55rem">{C.esc(current.get("name"))}</h3>',
                            unsafe_allow_html=True,
                        )
                        submitted, payload = scheme_form(
                            f"edit_{int(edit_id)}_{st.session_state.get('admin_edit_nonce', 0)}",
                            current, "Save changes", show_active=True,
                        )
                        if submitted:
                            if len(payload["name"]) < 2:
                                flash("err", "Scheme name must be at least 2 characters.")
                            else:
                                ok_u, res_u = _request("PUT", f"/admin/schemes/{int(edit_id)}", json_body=payload, timeout=20)
                                if ok_u:
                                    st.session_state.admin_edit_id = None
                                    clear_api_cache()
                                    flash("ok", "Scheme updated")
                                else:
                                    flash("err", res_u)
                            st.rerun()
                        if st.button("Cancel editing", key="admin_edit_cancel", use_container_width=True):
                            st.session_state.admin_edit_id = None
                            st.rerun()
                else:
                    st.session_state.admin_edit_id = None

            f1, f2, f3 = st.columns([2.0, 1.0, 1.0])
            with f1:
                st.text_input("Search catalogue", key="adm_q", placeholder="Name, description or provider")
            with f2:
                st.selectbox("Provider filter", ["All providers"] + PROVIDERS, key="adm_provider")
            with f3:
                st.selectbox("Status filter", ["All", "Active", "Inactive"], key="adm_status")

            q = str(st.session_state.get("adm_q") or "").strip().lower()
            p_filter = st.session_state.get("adm_provider", "All providers")
            s_filter = st.session_state.get("adm_status", "All")
            filtered = []
            for scheme in all_schemes:
                if p_filter != "All providers" and scheme.get("provider") != p_filter:
                    continue
                active = int(scheme.get("is_active", 1)) == 1
                if s_filter == "Active" and not active:
                    continue
                if s_filter == "Inactive" and active:
                    continue
                if q:
                    hay = f"{scheme.get('name', '')} {scheme.get('description', '')} {scheme.get('provider', '')}".lower()
                    if not all(t in hay for t in q.split()):
                        continue
                filtered.append(scheme)

            st.caption(f"{len(filtered)} of {len(all_schemes)} schemes")
            total_pages = max(1, (len(filtered) + PAGE_SIZE_ADMIN - 1) // PAGE_SIZE_ADMIN)
            page = min(max(1, int(st.session_state.admin_page or 1)), total_pages)
            st.session_state.admin_page = page
            start = (page - 1) * PAGE_SIZE_ADMIN
            page_items = filtered[start:start + PAGE_SIZE_ADMIN]

            if not page_items:
                st.markdown(C.note("No schemes match these filters."), unsafe_allow_html=True)

            for scheme in page_items:
                sid = int(scheme["id"])
                active = int(scheme.get("is_active", 1)) == 1
                with st.container(border=True):
                    if not active:
                        st.markdown('<span class="sg-badge b-expired">Inactive &middot; hidden from students</span>', unsafe_allow_html=True)
                    st.markdown(C.compact(C.compact_scheme_card(scheme)), unsafe_allow_html=True)
                    c1, c2, _ = st.columns([1, 1.25, 2.2])
                    with c1:
                        if st.button("Edit", key=f"adm_edit_{sid}", use_container_width=True):
                            st.session_state.admin_edit_id = sid
                            st.session_state["admin_edit_nonce"] = int(st.session_state.get("admin_edit_nonce", 0)) + 1
                            st.rerun()
                    with c2:
                        toggle_label = "Deactivate" if active else "Reactivate"
                        if st.button(toggle_label, key=f"adm_toggle_{sid}", use_container_width=True):
                            if active:
                                ok_t, res_t = _request("DELETE", f"/admin/schemes/{sid}", timeout=20)
                            else:
                                ok_t, res_t = _request("PUT", f"/admin/schemes/{sid}", json_body={"is_active": 1}, timeout=20)
                            if ok_t:
                                clear_api_cache()
                                flash("ok", "Scheme deactivated" if active else "Scheme reactivated")
                            else:
                                flash("err", res_t)
                            st.rerun()

            p1, p2, p3 = st.columns([1, 1.4, 1])
            with p1:
                if st.button("← Previous", key="adm_prev", disabled=page <= 1, use_container_width=True):
                    st.session_state.admin_page = page - 1
                    st.rerun()
            with p2:
                st.markdown(
                    f'<div style="text-align:center;padding:.55rem 0;font-family:JetBrains Mono,monospace;'
                    f'font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;color:#68766F">Page {page} of {total_pages}</div>',
                    unsafe_allow_html=True,
                )
            with p3:
                if st.button("Next →", key="adm_next", disabled=page >= total_pages, use_container_width=True):
                    st.session_state.admin_page = page + 1
                    st.rerun()

    # --- Add --------------------------------------------------------------
    with tab_add:
        with st.container(border=True):
            st.markdown(
                '<div class="sg-card-top"><span class="sg-badge b-open">New scheme</span></div>'
                '<h3 class="sg-mini-title" style="font-size:1.55rem">Add a scheme to the catalogue</h3>'
                '<p class="sg-mini-desc">Use <b>All</b> for open eligibility fields, or comma-separated values. '
                'The scheme becomes available to matching and Explore immediately.</p>',
                unsafe_allow_html=True,
            )
            add_prefix = f"add_{st.session_state.get('admin_add_nonce', 0)}"
            submitted, payload = scheme_form(add_prefix, None, "Create scheme", show_active=False)
            if submitted:
                if len(payload["name"]) < 2:
                    flash("err", "Scheme name must be at least 2 characters.")
                else:
                    ok_c, res_c = _request("POST", "/admin/schemes", json_body=payload, timeout=20)
                    if ok_c:
                        st.session_state["admin_add_nonce"] = int(st.session_state.get("admin_add_nonce", 0)) + 1
                        clear_api_cache()
                        flash("ok", "Scheme created and added to the catalogue")
                    else:
                        flash("err", res_c)
                st.rerun()

    # --- Audit ------------------------------------------------------------
    with tab_audit:
        ok_l, log_data = api_get_cached("/admin/audit", (("limit", "25"),))
        if not ok_l:
            st.markdown(C.note(C.esc(log_data), "err"), unsafe_allow_html=True)
        else:
            c_ref, _ = st.columns([1, 3])
            with c_ref:
                if st.button("Refresh log", key="adm_audit_refresh", use_container_width=True):
                    clear_api_cache()
                    st.rerun()
            st.markdown(C.compact(C.audit_html(log_data.get("logs", []))), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# MAIN ROUTER
# ---------------------------------------------------------------------------
def main():
    ok_health, health = api_get_cached("/health", ())
    if ok_health:
        scheme_count = health.get("schemes")
        ai_enabled = bool(health.get("ai_enabled", True))
    else:
        scheme_count = None
        ai_enabled = True
    st.markdown(C.topbar(scheme_count, ai_enabled), unsafe_allow_html=True)

    if not ok_health:
        st.markdown(
            C.note(
                "<b>Backend offline.</b> ScholarGuide could not reach "
                f"<code>{C.esc(API_BASE)}</code>. Start the full app with <code>python run_app.py</code> "
                "from the project folder, then refresh this page.",
                "err",
            ),
            unsafe_allow_html=True,
        )
        st.stop()

    st.radio(
        "Navigate",
        PAGES,
        key="nav_radio",
        horizontal=True,
        label_visibility="collapsed",
        on_change=_on_nav_change,
    )
    show_flash()
    st.markdown('<div style="height:.35rem"></div>', unsafe_allow_html=True)

    page = st.session_state.page
    if page == "Home":
        page_home()
    elif page == "Matches":
        page_matches()
    elif page == "Explore":
        page_explore()
    elif page == "Guide":
        page_guide()
    elif page == "Tracker":
        page_tracker()
    elif page == "Deadlines":
        page_deadlines()
    elif page == "Admin":
        page_admin()
    else:
        st.session_state.page = "Home"
        go("Home")


main()
