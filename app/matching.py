import sqlite3
import numpy as np
from database import get_conn
from rules import evaluate_hard_cutoffs
from sentence_transformers import SentenceTransformer

_model = None

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model

def cosine_similarity(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

def get_all_schemes():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM schemes WHERE is_active = 1")
    rows = [dict(row) for row in c.fetchall()]
    conn.close()
    return rows

def match_schemes(student, top_k=10):
    schemes = get_all_schemes()
    eligible = []

    for s in schemes:
        passed, fail_reasons = evaluate_hard_cutoffs(student, s)
        if passed:
            eligible.append(s)

    if not eligible:
        return []

    model = _get_model()

    student_text = (
        f"{student.get('course_stream', '')} {student.get('academic_level', '')} "
        f"{student.get('percentage', 0)}% {student.get('category', '')} "
        f"{student.get('domicile_state', '')} {student.get('gender', '')}"
    )
    student_emb = model.encode([student_text])[0]

    scored = []
    for s in eligible:
        scheme_text = f"{s['name']} {s['description']} {s.get('course_streams', '')} {s.get('level', '')}"
        scheme_emb = model.encode([scheme_text])[0]
        sim = cosine_similarity(student_emb, scheme_emb)
        scored.append({
            "id": s["id"],
            "name": s["name"],
            "provider": s["provider"],
            "level": s["level"],
            "deadline": s["deadline"],
            "description": s["description"],
            "source_url": s.get("source_url", ""),
            "score": round(sim, 4),
            "fit_reasons": ["Meets all hard eligibility cutoffs (income, percentage, domicile, category, gender, stream)"]
        })

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]
