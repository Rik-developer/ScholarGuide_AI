import streamlit as st
import requests
import time
from datetime import datetime

# ---------- Page Config ----------
st.set_page_config(
    page_title="ScholarGuide AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE = "http://localhost:8000"

# ---------- Custom CSS ----------
def load_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    .hero {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
        padding: 2rem 1rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 2rem;
    }
    .hero h1 { margin: 0; font-size: 2.5rem; font-weight: 700; }
    .hero p { margin: 0.5rem 0 0 0; font-size: 1.1rem; opacity: 0.9; }
    
    .scheme-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    .scheme-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    .card-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.75rem; }
    .card-title { font-size: 1.25rem; font-weight: 600; color: #111827; margin: 0; }
    .provider-badge { padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; }
    .provider-Central { background: #dbeafe; color: #1e40af; }
    .provider-State { background: #dcfce7; color: #166534; }
    .provider-Institutional { background: #f3e8ff; color: #6b21a8; }
    .card-meta { display: flex; gap: 1rem; margin-bottom: 0.75rem; font-size: 0.875rem; color: #6b7280; }
    .card-meta span { display: flex; align-items: center; gap: 0.25rem; }
    .card-desc { color: #4b5563; font-size: 0.95rem; margin-bottom: 1rem; line-height: 1.5; }
    .card-score { background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; padding: 0.5rem 1rem; border-radius: 8px; font-weight: 600; font-size: 0.875rem; display: inline-block; margin-top: 0.5rem; }
    .stButton > button { background: #1e3a8a; color: white; border: none; border-radius: 8px; padding: 0.5rem 1.5rem; font-weight: 600; width: 100%; }
    .stButton > button:hover { background: #1e40af; }
    .stForm { background: #f8fafc; padding: 2rem; border-radius: 12px; border: 1px solid #e2e8f0; }
    .sidebar-user { background: #f1f5f9; padding: 1rem; border-radius: 8px; margin-bottom: 1rem; }
    </style>
    """, unsafe_allow_html=True)

load_css()

# ---------- Helper Functions ----------
@st.cache_data(ttl=300)
def fetch_matches(student_data):
    try:
        resp = requests.post(f"{API_BASE}/match", json=student_data, timeout=10)
        if resp.status_code == 200:
            return resp.json()
        return None
    except Exception as e:
        st.error(f"Backend error: {e}")
        return None

@st.cache_data(ttl=300)
def fetch_schemes():
    try:
        resp = requests.get(f"{API_BASE}/schemes", timeout=10)
        if resp.status_code == 200:
            return resp.json().get("schemes", [])
        return []
    except:
        return []

def get_provider_badge_class(provider):
    mapping = {"Central": "provider-Central", "State": "provider-State", "Institutional": "provider-Institutional"}
    return mapping.get(provider, "provider-Central")

# ---------- Session State Init ----------
if "student" not in st.session_state:
    st.session_state.student = None
if "matches" not in st.session_state:
    st.session_state.matches = None
if "page" not in st.session_state:
    st.session_state.page = "1. Student Profile"

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("### 🎓 ScholarGuide AI")
    st.markdown("---")
    if st.session_state.student:
        s = st.session_state.student
        st.markdown(f"""
        <div class="sidebar-user">
            <strong>{s['name']}</strong><br>
            <small>{s['email']}</small><br>
            <small>{s['course_stream']} • {s['domicile_state']}</small>
        </div>
        """, unsafe_allow_html=True)
    st.markdown("**Navigate**")
    pages = {"1. Student Profile": "📝", "2. Scheme Dashboard": "📋", "3. Guidance & Chat": "💬", "4. Admin Panel": "⚙️"}
    for page_name, icon in pages.items():
        if st.button(f"{icon} {page_name}", key=f"nav_{page_name}", use_container_width=True):
            st.session_state.page = page_name
            st.rerun()
    st.markdown("---")
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ---------- Page 1: Student Profile ----------
if st.session_state.page == "1. Student Profile":
    st.markdown("""
    <div class="hero">
        <h1>🎓 ScholarGuide AI</h1>
        <p>Discover scholarships & government schemes tailored to your profile</p>
    </div>
    """, unsafe_allow_html=True)
    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown("### Enter Your Details")
        with st.form("profile_form"):
            name = st.text_input("Full Name", placeholder="Rik Roy")
            email = st.text_input("Email", placeholder="rik@example.com")
            c1, c2 = st.columns(2)
            with c1:
                academic_level = st.selectbox("Level", ["UG", "PG"])
                percentage = st.number_input("Percentage (%)", 0.0, 100.0, 80.0, step=0.1)
                annual_income = st.number_input("Annual Income (₹)", 0, 10000000, 500000, step=10000)
            with c2:
                category = st.selectbox("Category", ["General", "OBC", "SC", "ST", "EBC", "Minority", "PwD"])
                gender = st.selectbox("Gender", ["Male", "Female", "Other"])
                domicile_state = st.text_input("Domicile State", "Karnataka")
            course_stream = st.text_input("Course Stream", "Computer Science")
            submitted = st.form_submit_button("Save Profile & Find Schemes")
            if submitted:
                if not name or not email:
                    st.error("⚠️ Name and email are required.")
                else:
                    with st.spinner("Saving profile..."):
                        profile = {
                            "name": name, "email": email, "academic_level": academic_level,
                            "percentage": percentage, "annual_income": annual_income,
                            "category": category, "domicile_state": domicile_state,
                            "gender": gender, "course_stream": course_stream
                        }
                        try:
                            resp = requests.post(f"{API_BASE}/student", json=profile, timeout=10)
                            if resp.status_code == 200:
                                st.session_state.student = profile
                                st.session_state.student_id = resp.json()["student_id"]
                                st.success("✅ Profile saved! Go to Scheme Dashboard.")
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error(resp.json().get("detail", "Error saving profile"))
                        except Exception as e:
                            st.error(f"❌ Backend not reachable: {e}")
    with col2:
        st.markdown("### How It Works")
        st.markdown("""
        1. **Enter your profile** – academic, income, category, state  
        2. **Get matched** – rules + AI filter eligible schemes  
        3. **View guidance** – personalized document checklist & steps  
        4. **Track readiness** – monitor applications  
        """)
        st.info("💡 Make sure backend is running on port 8000.")

# ---------- Page 2: Scheme Dashboard ----------
elif st.session_state.page == "2. Scheme Dashboard":
    st.markdown("### 📋 Matched Scholarships & Schemes")
    if not st.session_state.student:
        st.warning("⚠️ Please complete your student profile first.")
    else:
        student = st.session_state.student
        col_btn, col_info = st.columns([1, 3])
        with col_btn:
            if st.button("🔍 Find Matching Schemes", type="primary", use_container_width=True):
                with st.spinner("Matching schemes using AI..."):
                    data = fetch_matches(student)
                    if data:
                        st.session_state.matches = data["matches"]
                        st.success(f"Found {data['total_eligible']} eligible schemes")
                        st.rerun()
        with col_info:
            if st.session_state.matches:
                st.metric("Eligible Schemes", len(st.session_state.matches))
        if st.session_state.matches and st.session_state.matches:
            st.markdown("---")
            for i in range(0, len(st.session_state.matches), 2):
                col_a, col_b = st.columns(2)
                for col, scheme in zip([col_a, col_b], st.session_state.matches[i:i+2]):
                    with col:
                        provider_class = get_provider_badge_class(scheme.get("provider", "Central"))
                        st.markdown(f"""
                        <div class="scheme-card">
                            <div class="card-header">
                                <h3 class="card-title">{scheme['name']}</h3>
                                <span class="provider-badge {provider_class}">{scheme.get('provider', 'Central')}</span>
                            </div>
                            <div class="card-meta">
                                <span>📚 {scheme.get('level', 'UG')}</span>
                                <span>📅 {scheme.get('deadline', 'N/A')}</span>
                            </div>
                            <div class="card-desc">{scheme.get('description', '')[:200]}...</div>
                            <div class="card-score">Match Score: {scheme.get('score', 0):.2f}</div>
                        </div>
                        """, unsafe_allow_html=True)
                        if st.button(f"Get Guide →", key=f"guide_{scheme['id']}", use_container_width=True):
                            st.session_state.selected_scheme = scheme
                            st.session_state.page = "3. Guidance & Chat"
                            st.rerun()
        elif st.session_state.matches is not None:
            st.info("No eligible schemes found for your profile.")

# ---------- Page 3: Guidance & Chat ----------
elif st.session_state.page == "3. Guidance & Chat":
    st.markdown("### 💬 Application Guidance")
    default_id = 1
    if "selected_scheme" in st.session_state:
        default_id = st.session_state.selected_scheme["id"]
        del st.session_state.selected_scheme
    col_form, col_result = st.columns([1, 1])
    with col_form:
        st.markdown("#### Ask About a Scheme")
        scheme_id = st.number_input("Scheme ID", min_value=1, value=default_id)
        question = st.text_area("Your question:", "What documents do I need and what are the step-by-step application instructions?", height=120)
        student = st.session_state.get("student", {})
        if st.button("🚀 Get AI Guidance", type="primary", use_container_width=True):
            with st.spinner("Generating personalized guidance from official guidelines..."):
                try:
                    payload = {"scheme_id": int(scheme_id), "question": question, "student_profile": student}
                    resp = requests.post(f"{API_BASE}/guide", json=payload, timeout=30)
                    if resp.status_code == 200:
                        st.session_state.last_guidance = resp.json()
                        st.rerun()
                    else:
                        st.error(f"Error: {resp.json().get('detail', 'Unknown error')}")
                except Exception as e:
                    st.error(f"❌ {e}")
    with col_result:
        if "last_guidance" in st.session_state:
            data = st.session_state.last_guidance
            st.markdown("#### 📄 Personalized Guidance")
            st.markdown(data["answer"])
            st.caption(f"📚 Sources: {', '.join(data.get('sources', []))}")
            if st.button("🗑️ Clear Guidance"):
                del st.session_state.last_guidance
                st.rerun()
        else:
            st.info("Click 'Get AI Guidance' to see results here.")

# ---------- Page 4: Admin Panel ----------
elif st.session_state.page == "4. Admin Panel":
    st.markdown("### ⚙️ Admin Panel")
    col_admin1, col_admin2 = st.columns(2)
    with col_admin1:
        if st.button("🔄 Re-index All Schemes", use_container_width=True):
            with st.spinner("Indexing schemes..."):
                try:
                    resp = requests.post(f"{API_BASE}/admin/index", timeout=30)
                    if resp.status_code == 200:
                        st.success(resp.json()["message"])
                    else:
                        st.error("Indexing failed")
                except Exception as e:
                    st.error(f"❌ {e}")
    with col_admin2:
        schemes = fetch_schemes()
        st.metric("Total Schemes", len(schemes))
    st.markdown("---")
    st.markdown("#### 📊 All Registered Schemes")
    if schemes:
        import pandas as pd
        df = pd.DataFrame(schemes)
        display_cols = ["name", "provider", "level", "min_percentage", "max_income", "deadline"]
        available_cols = [c for c in display_cols if c in df.columns]
        scheme_list = df[available_cols].to_dict('records')
        for i, scheme in enumerate(scheme_list):
            with st.expander(f"{i+1}. {scheme.get('name', 'N/A')}"):
                for col in available_cols:
                    st.write(f"**{col}:** {scheme.get(col, 'N/A')}")
    else:
        st.info("No schemes found.")

st.sidebar.markdown("---")
st.sidebar.caption("ScholarGuide AI • AIT Mini Project BCS586")
