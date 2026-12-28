def _parse_list(value):
    if not value or value.strip().lower() == "all":
        return None
    return {item.strip() for item in value.split(",")}

def evaluate_hard_cutoffs(student, scheme):
    reasons = []

    # 1. Income ceiling
    if student.get("annual_income", 0) > scheme["max_income"]:
        reasons.append(f"Annual income ₹{student['annual_income']:,} exceeds ceiling of ₹{scheme['max_income']:,}")

    # 2. Minimum percentage
    if student.get("percentage", 0) < scheme["min_percentage"]:
        reasons.append(f"Percentage {student['percentage']}% is below minimum {scheme['min_percentage']}%")

    # 3. Domicile state
    states = _parse_list(scheme["eligible_states"])
    if states is not None and student.get("domicile_state") not in states:
        reasons.append(f"State '{student['domicile_state']}' not eligible. Eligible: {', '.join(states)}")

    # 4. Category
    categories = _parse_list(scheme["eligible_categories"])
    if categories is not None and student.get("category") not in categories:
        reasons.append(f"Category '{student['category']}' not eligible. Eligible: {', '.join(categories)}")

    # 5. Gender
    genders = _parse_list(scheme["eligible_genders"])
    if genders is not None and student.get("gender") not in genders:
        reasons.append(f"Gender '{student['gender']}' not eligible. Eligible: {', '.join(genders)}")

    # 6. Course stream
    streams = _parse_list(scheme["course_streams"])
    if streams is not None and student.get("course_stream") not in streams:
        reasons.append(f"Course stream '{student['course_stream']}' not covered. Eligible: {', '.join(streams)}")

    passed = len(reasons) == 0
    return passed, reasons
