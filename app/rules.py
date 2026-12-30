"""Eligibility rules for scholarships.

Hard cutoffs (income, percentage, level, domicile, category, gender, stream)
plus human-friendly explanations used for fit reasons and UI breakdowns.
"""
import re


def _norm(value):
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def _parse_list(value):
    """Parse a comma/slash separated eligibility list.

    Returns None when the scheme is open to everyone ("All"), otherwise a
    lower-cased set of tokens. Handles values like "SC/ST/OBC/Minority" and
    "UG/PG".
    """
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    tokens = set()
    for part in re.split(r"[,/;|]+", text):
        token = _norm(part)
        if not token:
            continue
        if token in {"all", "any", "all states", "all categories", "all streams"}:
            return None
        tokens.add(token)
    return tokens or None


def _stream_matches(student_stream, tokens):
    student = _norm(student_stream)
    if not student:
        return False
    for token in tokens:
        if token == student:
            return True
        # "Engineering" covers "Mechanical Engineering"; "Computer Science"
        # covers "Computer Science & Engineering". Require >= 3 chars to
        # avoid short tokens such as "it" matching unrelated words.
        if len(token) >= 3 and (token in student or student in token):
            return True
    return False


def level_matches(student_level, scheme_level):
    tokens = _parse_list(scheme_level)
    if tokens is None:
        return True
    student = _norm(student_level)
    if student in tokens:
        return True
    # "UG/PG" etc. are already split. Common synonyms:
    aliases = {"undergraduate": "ug", "postgraduate": "pg", "phd": "phd", "doctorate": "phd"}
    return aliases.get(student, student) in tokens


def scheme_allows(scheme, field, value):
    """Return True if a scheme's eligibility list for a field allows value.

    field is one of eligible_states / eligible_categories / eligible_genders /
    course_streams. Used by the browse/search filters.
    """
    tokens = _parse_list(scheme.get(field))
    if tokens is None:
        return True
    val = _norm(value)
    if not val or val in {"all", "any"}:
        return True
    if field == "course_streams":
        return _stream_matches(val, tokens)
    return val in tokens


def _check_income(student, scheme):
    income = int(student.get("annual_income") or 0)
    ceiling = int(scheme.get("max_income") or 999999999)
    passed = income <= ceiling
    if ceiling >= 99_000_000:
        detail = "No upper income ceiling"
    elif passed:
        detail = f"Income \u20b9{income:,} is within the \u20b9{ceiling:,} ceiling"
    else:
        detail = f"Income \u20b9{income:,} exceeds the \u20b9{ceiling:,} ceiling"
    return passed, detail


def _check_percentage(student, scheme):
    pct = float(student.get("percentage") or 0)
    minimum = float(scheme.get("min_percentage") or 0)
    passed = pct >= minimum
    if minimum <= 0:
        detail = "No minimum marks requirement"
    elif passed:
        detail = f"{pct:g}% meets the {minimum:g}% minimum"
    else:
        detail = f"{pct:g}% is below the {minimum:g}% minimum"
    return passed, detail


def _check_level(student, scheme):
    passed = level_matches(student.get("academic_level", ""), scheme.get("level"))
    level = student.get("academic_level", "N/A")
    detail = (
        f"Valid for {level} students"
        if passed
        else f"{level} is not covered (scheme is for {scheme.get('level', 'N/A')})"
    )
    return passed, detail


def _check_state(student, scheme):
    tokens = _parse_list(scheme.get("eligible_states"))
    state = student.get("domicile_state", "")
    if tokens is None:
        return True, "Open to students from all states"
    if _norm(state) in {"all", "any", ""}:
        return True, "Open to all domicile states"
    passed = _norm(state) in tokens
    if passed:
        return True, f"Domicile state {state} is eligible"
    return False, f"State '{state}' is not eligible"


def _check_category(student, scheme):
    tokens = _parse_list(scheme.get("eligible_categories"))
    if tokens is None:
        return True, "Open to all categories"
    category = student.get("category", "")
    passed = _norm(category) in tokens
    if passed:
        return True, f"Category {category} is eligible"
    return False, f"Category '{category}' is not eligible"


def _check_gender(student, scheme):
    tokens = _parse_list(scheme.get("eligible_genders"))
    if tokens is None:
        return True, "Open to all genders"
    gender = student.get("gender", "")
    passed = _norm(gender) in tokens
    if passed:
        return True, f"Open to {gender} students"
    return False, f"Gender '{gender}' is not eligible"


def _check_stream(student, scheme):
    tokens = _parse_list(scheme.get("course_streams"))
    stream = student.get("course_stream", "")
    if tokens is None:
        return True, "Open to all course streams"
    passed = _stream_matches(stream, tokens)
    if passed:
        return True, f"Course stream {stream} is covered"
    return False, f"Course stream '{stream}' is not covered"


_CHECKS = [
    ("Income", _check_income),
    ("Percentage", _check_percentage),
    ("Academic level", _check_level),
    ("Domicile", _check_state),
    ("Category", _check_category),
    ("Gender", _check_gender),
    ("Course stream", _check_stream),
]


def evaluate_detailed(student, scheme):
    """Evaluate a student against a scheme.

    Returns dict with:
      passed: bool
      fail_reasons: list[str]
      fit_reasons: list[str]
      checks: list[{label, passed, detail}]
    """
    fail_reasons, fit_reasons, checks = [], [], []
    passed_all = True
    for label, fn in _CHECKS:
        ok, detail = fn(student, scheme)
        checks.append({"label": label, "passed": bool(ok), "detail": detail})
        if ok:
            if len(fit_reasons) < 4:
                fit_reasons.append(detail)
        else:
            passed_all = False
            fail_reasons.append(detail)
    return {
        "passed": passed_all,
        "fail_reasons": fail_reasons,
        "fit_reasons": fit_reasons,
        "checks": checks,
    }


def evaluate_hard_cutoffs(student, scheme):
    """Backwards-compatible wrapper returning (passed, fail_reasons)."""
    result = evaluate_detailed(student, scheme)
    return result["passed"], result["fail_reasons"]
