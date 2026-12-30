"""ScholarGuide AI — FastAPI backend.

Endpoints cover eligibility matching, scheme discovery, AI application
guidance, an application tracker, deadline feeds and an admin scheme manager.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from collections import OrderedDict
from contextlib import asynccontextmanager
from datetime import date
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from database import db, get_conn, init_db
from matching import deadline_info, match_schemes_detailed, parse_deadline
from models import (
    ApplicationCreate,
    ApplicationUpdate,
    ChatRequest,
    ChatResponse,
    EligibilityRequest,
    MatchResponse,
    SchemeCreate,
    SchemeMatch,
    SchemeUpdate,
    StudentProfile,
)
from rules import evaluate_detailed, level_matches, scheme_allows

load_dotenv()
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-3.1-flash-lite"]
APP_STATUSES = ["shortlisted", "preparing", "applied", "approved", "rejected"]
SCHEME_FIELDS = [
    "name", "provider", "level", "min_percentage", "max_income",
    "eligible_states", "eligible_categories", "eligible_genders",
    "course_streams", "deadline", "description", "source_url", "is_active",
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="ScholarGuide AI",
    version="2.1.0",
    description="Eligibility-first scholarship matching, guidance and tracking for Indian students.",
    lifespan=lifespan,
)
app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Caches / helpers
# ---------------------------------------------------------------------------
_scheme_cache: Dict[str, Any] = {"all": None, "ts": 0.0}
_cache_lock = threading.Lock()
SCHEME_TTL = 60

_guide_cache: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
_guide_lock = threading.Lock()
GUIDE_CACHE_MAX = 200
_bad_models: Dict[str, float] = {}


def invalidate_scheme_cache():
    with _cache_lock:
        _scheme_cache["all"] = None
        _scheme_cache["ts"] = 0.0


def get_all_schemes_cached(force: bool = False):
    now = time.time()
    with _cache_lock:
        cached = _scheme_cache["all"]
        if cached is not None and not force and (now - _scheme_cache["ts"]) < SCHEME_TTL:
            return cached
    conn = get_conn()
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM schemes ORDER BY id").fetchall()]
    finally:
        conn.close()
    with _cache_lock:
        _scheme_cache["all"] = rows
        _scheme_cache["ts"] = time.time()
    return rows


def get_active_schemes():
    return [s for s in get_all_schemes_cached() if int(s.get("is_active", 1)) == 1]


def decorate_scheme(scheme: Dict[str, Any], today: Optional[date] = None) -> Dict[str, Any]:
    item = dict(scheme)
    days_left, status = deadline_info(item.get("deadline"), today=today)
    item["days_left"] = days_left
    item["deadline_status"] = status
    return item


def _find_scheme(scheme_id: int) -> Optional[Dict[str, Any]]:
    for scheme in get_all_schemes_cached():
        if int(scheme["id"]) == int(scheme_id):
            return scheme
    return None


def _audit(conn, action: str, table: str, record_id: int, old=None, new=None, admin_id: str = "local-admin"):
    conn.execute(
        "INSERT INTO audit_log (admin_id, action, table_name, record_id, old_values, new_values) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            admin_id, action, table, record_id,
            json.dumps(old, ensure_ascii=False, default=str) if old is not None else None,
            json.dumps(new, ensure_ascii=False, default=str) if new is not None else None,
        ),
    )


def _serialize_application(row, today: Optional[date] = None) -> Dict[str, Any]:
    item = dict(row)
    days_left, status = deadline_info(item.get("deadline"), today=today)
    item["days_left"] = days_left
    item["deadline_status"] = status
    try:
        item["documents_submitted"] = json.loads(item.get("documents_submitted") or "[]")
    except (ValueError, TypeError):
        item["documents_submitted"] = []
    return item


APP_SELECT = """
    SELECT a.id, a.student_id, a.scheme_id, a.status, a.notes, a.documents_submitted,
           a.applied_at, a.updated_at,
           s.name AS scheme_name, s.provider, s.level, s.deadline, s.source_url,
           s.description, s.max_income, s.min_percentage, s.is_active AS scheme_active
    FROM applications a
    JOIN schemes s ON s.id = a.scheme_id
"""


# ---------------------------------------------------------------------------
# Health / meta
# ---------------------------------------------------------------------------
@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": app.version,
        "schemes": len(get_active_schemes()),
        "ai_enabled": bool(GEMINI_KEY),
    }


@app.get("/stats")
def stats():
    schemes = get_all_schemes_cached()
    active = [s for s in schemes if int(s.get("is_active", 1)) == 1]
    today = date.today()
    providers: Dict[str, int] = {}
    levels: Dict[str, int] = {}
    deadlines_30 = 0
    expired = 0
    for s in active:
        providers[s.get("provider") or "Other"] = providers.get(s.get("provider") or "Other", 0) + 1
        levels[s.get("level") or "Other"] = levels.get(s.get("level") or "Other", 0) + 1
        days_left, _ = deadline_info(s.get("deadline"), today=today)
        if days_left is not None:
            if 0 <= days_left <= 30:
                deadlines_30 += 1
            elif days_left < 0:
                expired += 1

    conn = get_conn()
    try:
        students = conn.execute("SELECT COUNT(*) AS c FROM students").fetchone()["c"]
        applications = conn.execute("SELECT COUNT(*) AS c FROM applications").fetchone()["c"]
        app_rows = conn.execute("SELECT status, COUNT(*) AS c FROM applications GROUP BY status").fetchall()
        app_statuses = {r["status"]: r["c"] for r in app_rows}
    finally:
        conn.close()

    return {
        "schemes_total": len(schemes),
        "schemes_active": len(active),
        "students": students,
        "applications": applications,
        "deadlines_30d": deadlines_30,
        "expired": expired,
        "providers": dict(sorted(providers.items(), key=lambda kv: -kv[1])),
        "levels": dict(sorted(levels.items(), key=lambda kv: -kv[1])),
        "application_statuses": app_statuses,
    }


# ---------------------------------------------------------------------------
# Students & matching
# ---------------------------------------------------------------------------
@app.post("/student")
def create_student(profile: StudentProfile):
    with db() as conn:
        existing = conn.execute("SELECT id FROM students WHERE email = ?", (profile.email,)).fetchone()
        values = (
            profile.name, profile.academic_level, profile.percentage, profile.annual_income,
            profile.category, profile.domicile_state, profile.gender, profile.course_stream,
        )
        if existing:
            conn.execute(
                "UPDATE students SET name=?, academic_level=?, percentage=?, annual_income=?, "
                "category=?, domicile_state=?, gender=?, course_stream=?, updated_at=CURRENT_TIMESTAMP "
                "WHERE id=?",
                values + (existing["id"],),
            )
            return {"student_id": existing["id"], "message": "Profile updated", "updated": True}
        cur = conn.execute(
            "INSERT INTO students (name, email, academic_level, percentage, annual_income, "
            "category, domicile_state, gender, course_stream) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (profile.name, profile.email) + values[1:],
        )
        return {"student_id": cur.lastrowid, "message": "Profile saved", "created": True}


@app.post("/match", response_model=MatchResponse)
def match(
    profile: StudentProfile,
    top_k: int = Query(12, ge=1, le=100),
    include_expired: bool = Query(True),
):
    matches, meta = match_schemes_detailed(
        profile.model_dump(),
        top_k=top_k,
        include_expired=include_expired,
        schemes=get_active_schemes(),
    )
    return MatchResponse(
        student_email=profile.email,
        total_eligible=meta["total_eligible"],
        matches=[SchemeMatch(**m) for m in matches],
        total_schemes=meta["total_schemes"],
        total_active=meta["total_active"],
        urgent=meta["urgent"],
        expired=meta["expired"],
    )


@app.post("/eligibility")
def eligibility(request: EligibilityRequest):
    scheme = _find_scheme(request.scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")
    result = evaluate_detailed(request.profile.model_dump(), scheme)
    days_left, status = deadline_info(scheme.get("deadline"))
    result.update({
        "scheme_id": scheme["id"],
        "scheme_name": scheme["name"],
        "deadline": scheme.get("deadline"),
        "days_left": days_left,
        "deadline_status": status,
    })
    return result


# ---------------------------------------------------------------------------
# Scheme discovery
# ---------------------------------------------------------------------------
@app.get("/schemes")
def list_schemes(
    q: Optional[str] = Query(None, max_length=120),
    provider: Optional[str] = None,
    level: Optional[str] = None,
    state: Optional[str] = None,
    category: Optional[str] = None,
    gender: Optional[str] = None,
    stream: Optional[str] = None,
    income: Optional[int] = Query(None, ge=0),
    active_only: bool = Query(True),
):
    today = date.today()
    source = get_active_schemes() if active_only else get_all_schemes_cached()
    rows = source

    if provider and provider.lower() not in {"all", "any"}:
        wanted = provider.strip().lower()
        rows = [s for s in rows if (s.get("provider") or "").lower() == wanted]
    if level and level.lower() not in {"all", "any"}:
        rows = [s for s in rows if level_matches(level, s.get("level"))]
    if state:
        rows = [s for s in rows if scheme_allows(s, "eligible_states", state)]
    if category:
        rows = [s for s in rows if scheme_allows(s, "eligible_categories", category)]
    if gender:
        rows = [s for s in rows if scheme_allows(s, "eligible_genders", gender)]
    if stream:
        rows = [s for s in rows if scheme_allows(s, "course_streams", stream)]
    if income is not None and income > 0:
        rows = [s for s in rows if int(s.get("max_income") or 999999999) >= income]
    if q:
        tokens = [t for t in q.lower().split() if t]
        def haystack(s):
            return " ".join(str(s.get(k) or "") for k in (
                "name", "provider", "level", "description", "eligible_states",
                "eligible_categories", "eligible_genders", "course_streams", "deadline",
            )).lower()
        rows = [s for s in rows if all(t in haystack(s) for t in tokens)]

    decorated = [decorate_scheme(s, today=today) for s in rows]
    if active_only:
        # Student-facing lists lead with open schemes, soonest deadline first,
        # then rolling schemes, then recently closed cycles.
        def _smart_order(item):
            status = item.get("deadline_status")
            days = item.get("days_left")
            if days is None:
                bucket, order = 1, 0
            elif status == "expired" or days < 0:
                bucket, order = 2, -int(days)
            else:
                bucket, order = 0, int(days)
            return (bucket, order, str(item.get("name") or "").lower())
        decorated.sort(key=_smart_order)

    facets: Dict[str, Dict[str, int]] = {}
    for field in ("provider", "level"):
        counts: Dict[str, int] = {}
        for s in source:
            key = s.get(field) or "Other"
            counts[key] = counts.get(key, 0) + 1
        facets[field] = dict(sorted(counts.items(), key=lambda kv: -kv[1]))

    return {
        "schemes": decorated,
        "total": len(decorated),
        "total_all": len(source),
        "facets": facets,
    }


@app.get("/schemes/{scheme_id}")
def get_scheme(scheme_id: int):
    scheme = _find_scheme(scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")
    return decorate_scheme(scheme)


@app.get("/deadlines")
def deadlines(
    days: int = Query(120, ge=0, le=3650),
    include_expired: bool = Query(False),
    limit: int = Query(400, ge=1, le=1000),
):
    today = date.today()
    items = []
    for scheme in get_active_schemes():
        days_left, status = deadline_info(scheme.get("deadline"), today=today)
        if days_left is None:
            continue
        if status == "expired" and not include_expired:
            continue
        if days and days_left > days:
            continue
        entry = decorate_scheme(scheme, today=today)
        entry["_sort"] = parse_deadline(scheme.get("deadline")) or date.max
        items.append(entry)
    items.sort(key=lambda x: (x["_sort"], x["name"]))
    for item in items:
        item.pop("_sort", None)
    return {"deadlines": items[:limit], "total": len(items)}


# ---------------------------------------------------------------------------
# Application tracker
# ---------------------------------------------------------------------------
def _validate_status(status: str) -> str:
    status = (status or "").strip().lower()
    if status not in APP_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {', '.join(APP_STATUSES)}",
        )
    return status


@app.post("/applications")
def create_application(payload: ApplicationCreate):
    status = _validate_status(payload.status)
    with db() as conn:
        student = conn.execute(
            "SELECT id FROM students WHERE email = ?", (payload.student_email.strip().lower(),)
        ).fetchone()
        if not student:
            raise HTTPException(status_code=404, detail="Student profile not found. Save your profile first.")
        scheme = conn.execute("SELECT id FROM schemes WHERE id = ?", (payload.scheme_id,)).fetchone()
        if not scheme:
            raise HTTPException(status_code=404, detail="Scheme not found")
        existing = conn.execute(
            "SELECT id FROM applications WHERE student_id = ? AND scheme_id = ?",
            (student["id"], payload.scheme_id),
        ).fetchone()
        if existing:
            row = conn.execute(APP_SELECT + " WHERE a.id = ?", (existing["id"],)).fetchone()
            return {"application": _serialize_application(row), "created": False, "message": "Already in tracker"}
        cur = conn.execute(
            "INSERT INTO applications (student_id, scheme_id, status, notes) VALUES (?, ?, ?, ?)",
            (student["id"], payload.scheme_id, status, (payload.notes or "")[:1000]),
        )
        row = conn.execute(APP_SELECT + " WHERE a.id = ?", (cur.lastrowid,)).fetchone()
        return {"application": _serialize_application(row), "created": True, "message": "Added to tracker"}


@app.get("/applications")
def list_applications(
    student_email: Optional[str] = None,
    status: Optional[str] = None,
):
    clauses, params = [], []
    with db() as conn:
        if student_email:
            student = conn.execute(
                "SELECT id FROM students WHERE email = ?", (student_email.strip().lower(),)
            ).fetchone()
            if not student:
                return {"applications": [], "total": 0}
            clauses.append("a.student_id = ?")
            params.append(student["id"])
        if status:
            clauses.append("a.status = ?")
            params.append(status.strip().lower())
        sql = APP_SELECT
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY CASE a.status WHEN 'applied' THEN 0 WHEN 'preparing' THEN 1 WHEN 'shortlisted' THEN 2 WHEN 'approved' THEN 3 ELSE 4 END, s.deadline ASC"
        rows = conn.execute(sql, params).fetchall()
    apps = [_serialize_application(r) for r in rows]
    return {"applications": apps, "total": len(apps)}


@app.patch("/applications/{app_id}")
def update_application(app_id: int, payload: ApplicationUpdate):
    updates, params = [], []
    data = payload.model_dump(exclude_unset=True)
    if "status" in data and data["status"] is not None:
        updates.append("status = ?")
        params.append(_validate_status(data["status"]))
    if "notes" in data and data["notes"] is not None:
        updates.append("notes = ?")
        params.append(str(data["notes"])[:1000])
    if "documents_submitted" in data and data["documents_submitted"] is not None:
        updates.append("documents_submitted = ?")
        params.append(json.dumps(data["documents_submitted"]))
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    updates.append("updated_at = CURRENT_TIMESTAMP")
    with db() as conn:
        exists = conn.execute("SELECT id FROM applications WHERE id = ?", (app_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Application not found")
        conn.execute(f"UPDATE applications SET {', '.join(updates)} WHERE id = ?", params + [app_id])
        row = conn.execute(APP_SELECT + " WHERE a.id = ?", (app_id,)).fetchone()
    return {"application": _serialize_application(row), "message": "Application updated"}


@app.delete("/applications/{app_id}")
def delete_application(app_id: int):
    with db() as conn:
        cur = conn.execute("DELETE FROM applications WHERE id = ?", (app_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Application not found")
    return {"deleted": True, "id": app_id}


# ---------------------------------------------------------------------------
# AI guidance
# ---------------------------------------------------------------------------
def _build_guide_prompt(scheme: Dict[str, Any], student: Dict[str, Any], question: str, context: str) -> str:
    income = student.get("annual_income", "N/A")
    try:
        income_text = f"\u20b9{int(income):,}"
    except (TypeError, ValueError):
        income_text = str(income)
    return f"""You are ScholarGuide AI, an expert scholarship advisor for Indian students.
Use ONLY the official scheme context below plus the student's profile. Be accurate, warm and concise.

SCHEME
Name: {scheme.get('name')}
Provider: {scheme.get('provider')} | Level: {scheme.get('level')}
Deadline: {scheme.get('deadline') or 'Not specified'}
Minimum percentage: {scheme.get('min_percentage')}%
Maximum family income: {scheme.get('max_income')}
Eligible states: {scheme.get('eligible_states')}
Eligible categories: {scheme.get('eligible_categories')}
Eligible genders: {scheme.get('eligible_genders')}
Course streams: {scheme.get('course_streams')}
Official link: {scheme.get('source_url') or 'Not provided'}
Description: {scheme.get('description')}

OFFICIAL CONTEXT (retrieved):
{context or 'No additional guideline text retrieved; rely on the scheme fields above.'}

STUDENT PROFILE
Level: {student.get('academic_level', 'N/A')} | Course stream: {student.get('course_stream', 'N/A')}
Percentage: {student.get('percentage', 'N/A')}% | Family income: {income_text}
Category: {student.get('category', 'N/A')} | Domicile: {student.get('domicile_state', 'N/A')} | Gender: {student.get('gender', 'N/A')}

QUESTION
{question}

Answer in short Markdown sections using these headings when relevant:
## Quick answer
## Eligibility snapshot
## Document checklist
## Step-by-step application
## Deadlines & important notes
If the official context does not mention something, write "Not specified in official guidelines." and suggest checking the official portal ({scheme.get('source_url') or 'the provider portal'}). Never invent deadlines, amounts or document requirements.
"""


def _fallback_guide(scheme: Dict[str, Any], student: Dict[str, Any], question: str, eligibility=None) -> str:
    income = student.get("annual_income")
    try:
        income_text = f"\u20b9{int(income):,}"
    except (TypeError, ValueError):
        income_text = "N/A"
    deadline = scheme.get("deadline") or "Not specified"
    url = scheme.get("source_url") or "the official provider portal"
    lines = [
        f"## Quick answer",
        f"To apply for **{scheme['name']}** ({scheme.get('provider', 'N/A')}), gather your academic, identity, income and category documents, then complete the application on the official portal before **{deadline}**.",
        "",
        "## Eligibility snapshot",
        f"- Level: {student.get('academic_level', 'N/A')} (scheme covers {scheme.get('level', 'N/A')})",
        f"- Minimum percentage: {scheme.get('min_percentage', 0)}% — your score: {student.get('percentage', 'N/A')}%",
        f"- Income ceiling: {scheme.get('max_income', 'N/A')} — your family income: {income_text}",
        f"- Domicile: {student.get('domicile_state', 'N/A')} (eligible: {scheme.get('eligible_states', 'All')})",
        f"- Category: {student.get('category', 'N/A')} (eligible: {scheme.get('eligible_categories', 'All')})",
        f"- Course stream: {student.get('course_stream', 'N/A')} (eligible: {scheme.get('course_streams', 'All')})",
    ]
    if eligibility is not None:
        if eligibility.get("passed"):
            lines.append("- **Result:** You meet all the hard eligibility cutoffs for this scheme.")
        else:
            lines.append("- **Result:** Some cutoffs are not met: " + "; ".join(eligibility.get("fail_reasons", [])))
    lines += [
        "",
        "## Document checklist",
        "1. Academic mark sheets and passing certificates (Class 10, 12 and current course)",
        "2. Identity proof (Aadhaar / PAN / Voter ID) and passport-size photograph",
        "3. Family income certificate issued by the competent authority",
        "4. Category / caste certificate (if applicable)",
        "5. Domicile or residence certificate",
        "6. Bank passbook (student's own account, Aadhaar-linked)",
        "7. Admission proof / fee receipt / bonafide certificate from the institute",
        "8. Disability certificate (if applying under the PwD category)",
        "",
        "## Step-by-step application",
        f"1. Visit {url} and create or log in to your account.",
        f"2. Open the application form for **{scheme['name']}** and fill in your personal and academic details.",
        "3. Upload clear scanned copies of the documents listed above.",
        "4. Review every field and submit the application.",
        f"5. Submit before **{deadline}** and save the application / reference number.",
        "6. Track your application status and respond to any verification requests.",
        "",
        "## Deadlines & important notes",
        f"- Application deadline: **{deadline}**.",
        "- Not specified in official guidelines: exact document formats and renewal rules — confirm on the official portal before submitting.",
        f"- Official source: {url}",
    ]
    return "\n".join(lines)


def _gemini_answer(prompt: str) -> Optional[str]:
    if not GEMINI_KEY:
        return None
    try:
        import google.generativeai as genai

        genai.configure(api_key=GEMINI_KEY)
    except Exception as exc:  # pragma: no cover
        print(f"[guide] Gemini SDK unavailable: {exc}")
        return None
    now = time.time()
    for model_name in GEMINI_MODELS:
        # Skip models that failed recently (quota / model unavailable).
        if now - _bad_models.get(model_name, 0) < 600:
            continue
        try:
            model = genai.GenerativeModel(model_name)
            resp = model.generate_content(prompt, request_options={"timeout": 20})
            text = getattr(resp, "text", None)
            if text and text.strip():
                return text.strip()
        except Exception as exc:  # pragma: no cover - network dependent
            print(f"[guide] {model_name} failed: {type(exc).__name__}")
            _bad_models[model_name] = now
            continue
    return None


@app.post("/guide", response_model=ChatResponse)
def get_guide(request: ChatRequest):
    scheme = _find_scheme(request.scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")
    student = request.student_profile or {}

    profile_key = "|".join(str(student.get(k, "")) for k in (
        "academic_level", "percentage", "annual_income", "category",
        "domicile_state", "gender", "course_stream",
    ))
    cache_key = hashlib.sha1(
        f"{scheme['id']}|{request.question.strip().lower()}|{profile_key}".encode("utf-8")
    ).hexdigest()
    with _guide_lock:
        cached = _guide_cache.get(cache_key)
        if cached:
            _guide_cache.move_to_end(cache_key)
            return ChatResponse(**cached)

    try:
        from rag import search_scheme_text

        chunks = search_scheme_text(scheme["id"], request.question, top_k=3)
    except Exception:
        chunks = []
    context = "\n\n".join(chunks) if chunks else (scheme.get("description") or "")

    prompt = _build_guide_prompt(scheme, student, request.question, context)
    answer = _gemini_answer(prompt)
    ai_generated = answer is not None
    if answer is None:
        eligibility = None
        if student:
            try:
                eligibility = evaluate_detailed(student, scheme)
            except Exception:
                eligibility = None
        answer = _fallback_guide(scheme, student, request.question, eligibility)

    response = {
        "answer": answer,
        "sources": [scheme["name"], scheme.get("source_url") or ""],
        "ai_generated": ai_generated,
    }
    with _guide_lock:
        _guide_cache[cache_key] = response
        _guide_cache.move_to_end(cache_key)
        while len(_guide_cache) > GUIDE_CACHE_MAX:
            _guide_cache.popitem(last=False)
    return ChatResponse(**response)


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    return get_guide(request)


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------
@app.post("/admin/index")
def index_schemes():
    from rag import index_all_schemes

    count = index_all_schemes()
    return {"message": f"Indexed {count} schemes", "indexed": count}


@app.post("/admin/schemes")
def create_scheme(payload: SchemeCreate):
    data = payload.model_dump()
    columns = ", ".join(SCHEME_FIELDS)
    placeholders = ", ".join("?" for _ in SCHEME_FIELDS)
    with db() as conn:
        cur = conn.execute(
            f"INSERT INTO schemes ({columns}) VALUES ({placeholders})",
            [data.get(f) for f in SCHEME_FIELDS],
        )
        scheme_id = cur.lastrowid
        _audit(conn, "create", "schemes", scheme_id, new=data)
    invalidate_scheme_cache()
    return {"scheme": decorate_scheme(_find_scheme(scheme_id) or {"id": scheme_id, **data}), "message": "Scheme created"}


@app.put("/admin/schemes/{scheme_id}")
def update_scheme(scheme_id: int, payload: SchemeUpdate):
    updates = payload.model_dump(exclude_unset=True)
    updates = {k: v for k, v in updates.items() if k in SCHEME_FIELDS}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    with db() as conn:
        existing = conn.execute("SELECT * FROM schemes WHERE id = ?", (scheme_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Scheme not found")
        old = dict(existing)
        if "name" in updates and (not updates["name"] or len(updates["name"].strip()) < 2):
            raise HTTPException(status_code=400, detail="Scheme name is too short")
        assignments = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(f"UPDATE schemes SET {assignments} WHERE id = ?", list(updates.values()) + [scheme_id])
        _audit(conn, "update", "schemes", scheme_id, old=old, new=updates)
    invalidate_scheme_cache()
    return {"scheme": decorate_scheme(_find_scheme(scheme_id)), "message": "Scheme updated"}


@app.delete("/admin/schemes/{scheme_id}")
def deactivate_scheme(scheme_id: int):
    with db() as conn:
        existing = conn.execute("SELECT * FROM schemes WHERE id = ?", (scheme_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Scheme not found")
        old = dict(existing)
        conn.execute("UPDATE schemes SET is_active = 0 WHERE id = ?", (scheme_id,))
        _audit(conn, "deactivate", "schemes", scheme_id, old=old, new={"is_active": 0})
    invalidate_scheme_cache()
    return {"deactivated": True, "id": scheme_id, "message": "Scheme deactivated"}


@app.get("/admin/audit")
def audit_log(limit: int = Query(25, ge=1, le=200)):
    conn = get_conn()
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT id, admin_id, action, table_name, record_id, old_values, new_values, created_at "
            "FROM audit_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()]
    finally:
        conn.close()
    return {"logs": rows, "total": len(rows)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
