"""Eligibility-first scholarship matching with cached semantic embeddings.

Performance notes
-----------------
* sentence-transformers is imported lazily so API startup stays fast.
* Scheme embeddings are computed once in a single batch and reused across
  requests (invalidated automatically when the scheme catalogue changes).
* A lexical fallback keeps /match working even if the model cannot load.
"""
from __future__ import annotations

import hashlib
import os
import re
import threading
from datetime import date

import numpy as np

from database import get_conn
from rules import evaluate_detailed

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

MODEL_NAME = "all-MiniLM-L6-v2"

_model = None
_model_failed = False
_model_lock = threading.Lock()

_embed_lock = threading.Lock()
_embed_signature = None
_embed_ids: list[int] = []
_embed_matrix = None


def _get_model():
    global _model, _model_failed
    if _model is not None or _model_failed:
        return _model
    with _model_lock:
        if _model is None and not _model_failed:
            try:
                from sentence_transformers import SentenceTransformer

                _model = SentenceTransformer(MODEL_NAME, device="cpu")
            except Exception as exc:  # pragma: no cover - environment dependent
                print(f"[matching] Embedding model unavailable ({exc}); using lexical fallback.")
                _model_failed = True
    return _model


def encode_texts(texts, normalize=True):
    """Encode texts with the shared model. Returns None when unavailable."""
    model = _get_model()
    if model is None:
        return None
    vectors = model.encode(
        list(texts),
        batch_size=64,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=normalize,
    )
    return np.asarray(vectors, dtype=np.float32)


def _scheme_text(scheme):
    return " ".join(
        str(part or "")
        for part in (
            scheme.get("name"),
            scheme.get("provider"),
            scheme.get("level"),
            scheme.get("description"),
            scheme.get("course_streams"),
            scheme.get("eligible_categories"),
            scheme.get("eligible_states"),
        )
    )


def _catalogue_signature(schemes):
    digest = hashlib.md5()
    for s in schemes:
        digest.update(f"{s['id']}|{_scheme_text(s)}\n".encode("utf-8"))
    return digest.hexdigest()


def get_all_schemes():
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM schemes WHERE is_active = 1 ORDER BY id").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def _scheme_embeddings(schemes):
    """Return {scheme_id: normalized vector} using a process-level cache."""
    global _embed_signature, _embed_ids, _embed_matrix
    if not schemes:
        return {}
    signature = _catalogue_signature(schemes)
    if _embed_matrix is not None and signature == _embed_signature:
        return dict(zip(_embed_ids, _embed_matrix))

    with _embed_lock:
        if _embed_matrix is None or signature != _embed_signature:
            vectors = encode_texts([_scheme_text(s) for s in schemes])
            if vectors is None:
                return {}
            _embed_ids = [s["id"] for s in schemes]
            _embed_matrix = vectors
            _embed_signature = signature
        return dict(zip(_embed_ids, _embed_matrix))


# ---------------------------------------------------------------------------
# Deadline helpers
# ---------------------------------------------------------------------------
def parse_deadline(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def deadline_info(value, today=None):
    today = today or date.today()
    parsed = parse_deadline(value)
    if parsed is None:
        return None, "unknown"
    days = (parsed - today).days
    if days < 0:
        status = "expired"
    elif days <= 7:
        status = "urgent"
    elif days <= 30:
        status = "soon"
    else:
        status = "open"
    return days, status


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "students", "student",
    "scholarship", "scheme", "all", "who", "are", "are", "has", "have", "into",
    "their", "under", "over", "annual", "income", "family", "provided", "given",
}


def _tokens(text):
    return {
        word for word in re.findall(r"[a-z]{3,}", str(text or "").lower())
        if word not in _STOPWORDS
    }


def _lexical_similarity(student_text, scheme_text):
    a, b = _tokens(student_text), _tokens(scheme_text)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def _eligibility_strength(student, scheme):
    income = int(student.get("annual_income") or 0)
    ceiling = int(scheme.get("max_income") or 999999999)
    income_fit = 0.7 if ceiling >= 99_000_000 else _clamp(1 - income / max(ceiling, 1))

    pct = float(student.get("percentage") or 0)
    minimum = float(scheme.get("min_percentage") or 0)
    if minimum >= 100:
        pct_fit = 0.0
    elif minimum > 0:
        pct_fit = _clamp((pct - minimum) / max(100 - minimum, 1)) * 0.5 + (pct / 100) * 0.5
    else:
        pct_fit = pct / 100
    return 0.45 * income_fit + 0.55 * pct_fit


def _specificity(scheme):
    from rules import _parse_list

    specific = 0
    for field in ("eligible_states", "eligible_categories", "eligible_genders", "course_streams"):
        if _parse_list(scheme.get(field)) is not None:
            specific += 1
    return specific / 4.0


def _fit_reason_extra(scheme, student):
    reasons = []
    if int(scheme.get("max_income") or 999999999) < 99_000_000:
        reasons.append(f"Designed for families earning up to \u20b9{int(scheme['max_income']):,}")
    if scheme.get("provider"):
        reasons.append(f"{scheme['provider']}-funded opportunity")
    return reasons


def match_schemes_detailed(student, top_k=12, include_expired=True, schemes=None, today=None):
    """Return (matches, meta) with ranked, explained matches."""
    schemes = schemes if schemes is not None else get_all_schemes()
    today = today or date.today()

    eligible = []
    for scheme in schemes:
        result = evaluate_detailed(student, scheme)
        if result["passed"]:
            eligible.append((scheme, result))

    meta = {
        "total_schemes": len(schemes),
        "total_eligible": len(eligible),
        "total_active": 0,
        "urgent": 0,
        "expired": 0,
    }
    if not eligible:
        return [], meta

    student_text = " ".join(
        str(student.get(k, ""))
        for k in ("course_stream", "academic_level", "category", "domicile_state", "gender")
    ) + f" {student.get('percentage', 0)}% income {student.get('annual_income', 0)}"

    embeddings = _scheme_embeddings(schemes)
    student_vec = None
    if embeddings:
        query_vec = encode_texts([student_text])
        if query_vec is not None:
            student_vec = query_vec[0]

    scored = []
    for scheme, result in eligible:
        days_left, deadline_status = deadline_info(scheme.get("deadline"), today=today)
        meta["urgent"] += 1 if deadline_status == "urgent" else 0
        meta["expired"] += 1 if deadline_status == "expired" else 0
        if deadline_status != "expired":
            meta["total_active"] += 1

        if student_vec is not None and scheme["id"] in embeddings:
            semantic = float(np.dot(student_vec, embeddings[scheme["id"]]))
            semantic_norm = _clamp((semantic - 0.08) / 0.45)
        else:
            semantic = _lexical_similarity(student_text, _scheme_text(scheme))
            semantic_norm = _clamp(semantic * 2.2)

        strength = _eligibility_strength(student, scheme)
        specificity = _specificity(scheme)
        score = 0.50 * semantic_norm + 0.30 * strength + 0.20 * specificity
        # Keep scores in a confident, readable range (never > 99%).
        score = round(min(0.985, 0.35 + 0.63 * score), 4)

        fit_reasons = list(result["fit_reasons"])
        if len(fit_reasons) < 3:
            fit_reasons.extend(_fit_reason_extra(scheme, student))
        fit_reasons = fit_reasons[:4]

        scored.append({
            "id": scheme["id"],
            "name": scheme["name"],
            "provider": scheme.get("provider") or "National",
            "level": scheme.get("level") or "All",
            "deadline": scheme.get("deadline") or "",
            "description": scheme.get("description") or "",
            "source_url": scheme.get("source_url") or "",
            "min_percentage": scheme.get("min_percentage") or 0,
            "max_income": scheme.get("max_income") or 999999999,
            "eligible_states": scheme.get("eligible_states") or "All",
            "eligible_categories": scheme.get("eligible_categories") or "All",
            "eligible_genders": scheme.get("eligible_genders") or "All",
            "course_streams": scheme.get("course_streams") or "All",
            "score": score,
            "semantic_score": round(float(semantic), 4),
            "fit_reasons": fit_reasons,
            "checks": result["checks"],
            "days_left": days_left,
            "deadline_status": deadline_status,
        })

    # Open schemes first; expired ones only fill remaining slots.
    scored.sort(key=lambda m: (
        1 if m["deadline_status"] == "expired" else 0,
        -m["score"],
        m["days_left"] if m["days_left"] is not None else 99999,
    ))
    if not include_expired:
        scored = [m for m in scored if m["deadline_status"] != "expired"]
    return scored[:top_k], meta


def match_schemes(student, top_k=10):
    """Backwards-compatible API returning only the ranked list."""
    matches, _ = match_schemes_detailed(student, top_k=top_k)
    return matches


def cosine_similarity(a, b):
    a, b = np.asarray(a, dtype=np.float32), np.asarray(b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / denom) if denom else 0.0
