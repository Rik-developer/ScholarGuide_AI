import os
import json
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import google.generativeai as genai

from database import init_db, get_conn
from models import StudentProfile, SchemeMatch, MatchResponse, ChatRequest, ChatResponse
from matching import match_schemes
from rag import search_scheme_text

app = FastAPI(title="ScholarGuide AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_db()

# ---------- Load Gemini ----------
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# ---------- Student Profile ----------
@app.post("/student")
def create_student(profile: StudentProfile):
    conn = get_conn()
    c = conn.cursor()
    try:
        c.execute("""
            INSERT INTO students (name, email, academic_level, percentage, annual_income,
                category, domicile_state, gender, course_stream)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            profile.name, profile.email, profile.academic_level, profile.percentage,
            profile.annual_income, profile.category, profile.domicile_state,
            profile.gender, profile.course_stream
        ))
        conn.commit()
        student_id = c.lastrowid
        return {"student_id": student_id, "message": "Profile saved"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered")
    finally:
        conn.close()

# ---------- Match ----------
@app.post("/match", response_model=MatchResponse)
def match(profile: StudentProfile):
    student_dict = profile.model_dump()
    matches = match_schemes(student_dict, top_k=10)
    return MatchResponse(
        student_email=profile.email,
        total_eligible=len(matches),
        matches=[SchemeMatch(**m) for m in matches]
    )

# ---------- List Schemes ----------
@app.get("/schemes")
def list_schemes():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM schemes WHERE is_active = 1")
    rows = [dict(row) for row in c.fetchall()]
    conn.close()
    return {"schemes": rows}

# ---------- RAG Guide (with fallback) ----------
@app.post("/guide")
def get_guide(request: ChatRequest):
    scheme_id = request.scheme_id
    student = request.student_profile or {}

    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM schemes WHERE id = ?", (scheme_id,))
    row = c.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Scheme not found")
    scheme = dict(row)

    chunks = search_scheme_text(scheme_id, request.question, top_k=5)
    context = "\n\n".join(chunks) if chunks else scheme["description"]

    prompt = f"""
You are an expert scholarship advisor. A student wants to apply for the scheme: {scheme['name']}.

Student Profile:
- Course: {student.get('course_stream', 'N/A')}
- Percentage: {student.get('percentage', 'N/A')}%
- Annual Income: ₹{student.get('annual_income', 'N/A'):,}
- Category: {student.get('category', 'N/A')}
- Domicile: {student.get('domicile_state', 'N/A')}
- Gender: {student.get('gender', 'N/A')}

Official Guideline Context:
{context}

Student Question: {request.question}

Instructions:
1. Answer ONLY using the provided context and official scheme details above.
2. Provide a personalized document checklist for this student.
3. Provide step-by-step application instructions.
4. Mention deadlines and eligibility fit briefly.
5. If information is not in the context, say "Not specified in official guidelines."
6. Keep the tone helpful and student-friendly.
7. Cite the scheme name as the source.

Answer:
"""

    # Try Gemini API with fallback model names
    ai_answer = None
    for model_name in ["gemini-pro", "gemini-1.5-flash-latest", "gemini-1.5-pro"]:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            ai_answer = response.text
            break
        except Exception:
            continue

    # Fallback: if all AI models fail, generate a helpful static response
    if ai_answer is None:
        ai_answer = f"""
## 📄 Application Guidance for {scheme['name']}

### 🎓 Student Profile Summary
- **Course:** {student.get('course_stream', 'N/A')}
- **Percentage:** {student.get('percentage', 'N/A')}%
- **Annual Income:** ₹{student.get('annual_income', 'N/A'):,}
- **Category:** {student.get('category', 'N/A')}
- **Domicile State:** {student.get('domicile_state', 'N/A')}
- **Gender:** {student.get('gender', 'N/A')}

### 📋 Document Checklist
Based on the scheme guidelines, you will typically need:
1. **Academic Documents:** Mark sheets, passing certificates, and transcripts
2. **Identity Proof:** Aadhaar card, PAN card, or voter ID
3. **Income Certificate:** Latest family income certificate issued by competent authority
4. **Caste Certificate:** Valid category certificate (if applicable)
5. **Domicile Certificate:** Proof of residence in {student.get('domicile_state', 'your state')}
6. **Bank Passbook:** First page showing account number and IFSC code
7. **Passport-size Photographs:** Recent photographs as per specifications
8. **Admission Proof:** College admission letter or fee receipt

### 📝 Step-by-Step Application Instructions
1. Visit the official portal: {scheme.get('source_url', 'NSP or relevant state portal')}
2. Register as a new user with your email and mobile number
3. Fill in your academic, personal, and financial details accurately
4. Upload all required documents in the specified format
5. Review your application carefully before submission
6. Submit before the deadline: {scheme.get('deadline', 'N/A')}
7. Save the application reference number for future tracking

### ⚠️ Note
AI-generated guidance is temporarily unavailable. The above is a standard checklist based on common scholarship requirements. Please verify specific requirements on the official scheme portal.

**Source:** {scheme['name']} — {scheme.get('source_url', 'Official Portal')}
"""

    return ChatResponse(
        answer=ai_answer,
        sources=[scheme["name"], scheme.get("source_url", "")]
    )

@app.post("/chat")
def chat(request: ChatRequest):
    return get_guide(request)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
