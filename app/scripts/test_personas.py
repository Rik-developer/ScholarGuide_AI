import requests

API_BASE = "http://localhost:8000"

PERSONAS = [
    {"name": "Ravi Kumar", "email": "ravi@example.com", "academic_level": "UG", "percentage": 85, "annual_income": 400000, "category": "General", "domicile_state": "Karnataka", "gender": "Male", "course_stream": "Computer Science"},
    {"name": "Priya Sharma", "email": "priya@example.com", "academic_level": "UG", "percentage": 90, "annual_income": 150000, "category": "OBC", "domicile_state": "Maharashtra", "gender": "Female", "course_stream": "Engineering"},
    {"name": "Arjun Singh", "email": "arjun@example.com", "academic_level": "UG", "percentage": 45, "annual_income": 900000, "category": "General", "domicile_state": "Delhi", "gender": "Male", "course_stream": "Arts"},
    {"name": "Fatima Begum", "email": "fatima@example.com", "academic_level": "UG", "percentage": 75, "annual_income": 200000, "category": "Minority", "domicile_state": "All", "gender": "Female", "course_stream": "All"},
    {"name": "Suresh Naik", "email": "suresh@example.com", "academic_level": "UG", "percentage": 60, "annual_income": 100000, "category": "ST", "domicile_state": "All", "gender": "Male", "course_stream": "All"},
    {"name": "Lakshmi Reddy", "email": "lakshmi@example.com", "academic_level": "UG", "percentage": 80, "annual_income": 300000, "category": "General", "domicile_state": "Tamil Nadu", "gender": "Female", "course_stream": "Engineering"},
    {"name": "Mohammed Ali", "email": "mohammed@example.com", "academic_level": "UG", "percentage": 70, "annual_income": 120000, "category": "OBC", "domicile_state": "Bihar", "gender": "Male", "course_stream": "All"},
    {"name": "Anita Das", "email": "anita@example.com", "academic_level": "UG", "percentage": 92, "annual_income": 600000, "category": "General", "domicile_state": "West Bengal", "gender": "Female", "course_stream": "Science"},
    {"name": "Rohit Mehra", "email": "rohit@example.com", "academic_level": "UG", "percentage": 55, "annual_income": 800000, "category": "General", "domicile_state": "Rajasthan", "gender": "Male", "course_stream": "Engineering"},
    {"name": "Neha Joshi", "email": "neha@example.com", "academic_level": "UG", "percentage": 78, "annual_income": 250000, "category": "General", "domicile_state": "Uttarakhand", "gender": "Female", "course_stream": "All"},
    {"name": "Vikram Patel", "email": "vikram@example.com", "academic_level": "UG", "percentage": 88, "annual_income": 350000, "category": "EBC", "domicile_state": "Gujarat", "gender": "Male", "course_stream": "Engineering"},
    {"name": "Sanjana Nair", "email": "sanjana@example.com", "academic_level": "UG", "percentage": 82, "annual_income": 500000, "category": "General", "domicile_state": "Kerala", "gender": "Female", "course_stream": "Computer Science"},
    {"name": "David Toppo", "email": "david@example.com", "academic_level": "UG", "percentage": 70, "annual_income": 200000, "category": "ST", "domicile_state": "Jharkhand", "gender": "Male", "course_stream": "All"},
    {"name": "Ayesha Khan", "email": "ayesha@example.com", "academic_level": "UG", "percentage": 65, "annual_income": 180000, "category": "Minority", "domicile_state": "Uttar Pradesh", "gender": "Female", "course_stream": "All"},
    {"name": "Karthik S", "email": "karthik@example.com", "academic_level": "UG", "percentage": 79, "annual_income": 420000, "category": "General", "domicile_state": "Tamil Nadu", "gender": "Male", "course_stream": "Mechanical Engineering"},
    {"name": "Pooja Verma", "email": "pooja@example.com", "academic_level": "UG", "percentage": 91, "annual_income": 700000, "category": "General", "domicile_state": "Haryana", "gender": "Female", "course_stream": "Computer Science"},
    {"name": "Rajan Gupta", "email": "rajan@example.com", "academic_level": "UG", "percentage": 62, "annual_income": 950000, "category": "OBC", "domicile_state": "Delhi", "gender": "Male", "course_stream": "Commerce"},
    {"name": "Simran Kaur", "email": "simran@example.com", "academic_level": "UG", "percentage": 84, "annual_income": 280000, "category": "General", "domicile_state": "Punjab", "gender": "Female", "course_stream": "Pharmacy"},
]

def run_tests():
    print("=" * 60)
    print("SCHOLARGUIDE AI — PERSONA TESTING")
    print("=" * 60)
    passed = 0
    failed = 0
    for p in PERSONAS:
        try:
            resp = requests.post(f"{API_BASE}/match", json={k: v for k, v in p.items()})
            data = resp.json()
            matched_names = [m["name"] for m in data["matches"]]
            print(f"✅ {p['name']}: {len(matched_names)} schemes matched")
            passed += 1
        except Exception as e:
            print(f"❌ {p['name']}: Error — {e}")
            failed += 1
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed out of {len(PERSONAS)}")

if __name__ == "__main__":
    run_tests()
