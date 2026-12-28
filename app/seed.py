import json
from database import get_conn

def seed_schemes():
    conn = get_conn()
    c = conn.cursor()
    with open("schemes.json", "r") as f:
        schemes = json.load(f)
    for s in schemes:
        c.execute("""
            INSERT INTO schemes (name, provider, level, min_percentage, max_income,
                eligible_states, eligible_categories, eligible_genders, course_streams,
                deadline, description, source_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            s["name"], s["provider"], s["level"], s["min_percentage"], s["max_income"],
            s["eligible_states"], s["eligible_categories"], s["eligible_genders"],
            s["course_streams"], s["deadline"], s["description"], s["source_url"]
        ))
    conn.commit()
    conn.close()
    print(f"Seeded {len(schemes)} schemes.")

if __name__ == "__main__":
    seed_schemes()
