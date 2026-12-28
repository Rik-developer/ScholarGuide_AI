import streamlit as st
import requests
import json

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="ScholarGuide AI", page_icon="🎓", layout="wide")

st.title("🎓 ScholarGuide AI")
st.markdown("Intelligent Scholarship & Government Scheme Discovery Assistant")

# Sidebar navigation
page = st.sidebar.radio("Navigate", [
    "1. Student Profile",
    "2. Scheme Dashboard",
    "3. Guidance & Chat",
    "4. Admin Panel"
])

# ---------- Page 1: Student Profile ----------
if page == "1. Student Profile":
    st.header("📝 Enter Your Profile")
    with st.form("profile_form"):
        name = st.text_input("Full Name")
        email = st.text_input("Email")
        academic_level = st.selectbox("Academic Level", ["UG", "PG"])
        percentage = st.number_input("Percentage / CGPA (convert to %)", 0.0, 100.0, 80.0)
        annual_income = st.number_input("Annual Family Income (₹)", 0, 10000000, 500000, step=10000)
        category = st.selectbox("Category", ["General", "OBC", "SC", "ST", "EBC", "Minority", "PwD"])
        domicile_state = st.text_input("Domicile State", "Karnataka")
        gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        course_stream = st.text_input("Course Stream", "Computer Science")

        submitted = st.form_submit_button("Save Profile & Find Schemes")
        if submitted:
            if not name or not email:
                st.error("Name and email are required.")
            else:
                profile = {
                    "name": name,
                    "email": email,
                    "academic_level": academic_level,
                    "percentage": percentage,
                    "annual_income": annual_income,
                    "category": category,
                    "domicile_state": domicile_state,
                    "gender": gender,
                    "course_stream": course_stream
                }
                try:
                    resp = requests.post(f"{API_BASE}/student", json=profile)
                    if resp.status_code == 200:
                        st.session_state["student"] = profile
                        st.session_state["student_id"] = resp.json()["student_id"]
                        st.success("Profile saved! Go to Scheme Dashboard.")
                    else:
                        st.error(resp.json().get("detail", "Error saving profile"))
                except Exception as e:
                    st.error(f"Backend not reachable: {e}")

# ---------- Page 2: Scheme Dashboard ----------
elif page == "2. Scheme Dashboard":
    st.header("📋 Matched Scholarships & Schemes")
    if "student" not in st.session_state:
        st.warning("Please enter your profile first.")
    else:
        student = st.session_state["student"]
        if st.button("Find Matching Schemes"):
            with st.spinner("Matching schemes..."):
                try:
                    resp = requests.post(f"{API_BASE}/match", json=student)
                    data = resp.json()
                    st.session_state["matches"] = data["matches"]
                    st.success(f"Found {data['total_eligible']} eligible schemes.")
                except Exception as e:
                    st.error(f"Error: {e}")

        if "matches" in st.session_state and st.session_state["matches"]:
            for i, m in enumerate(st.session_state["matches"]):
                with st.expander(f"{i+1}. {m['name']} — {m['provider']} (Score: {m['score']})"):
                    st.write(f"**Level:** {m['level']}")
                    st.write(f"**Deadline:** {m['deadline']}")
                    st.write(f"**Description:** {m['description']}")
                    st.write(f"**Fit Reasons:** {', '.join(m['fit_reasons'])}")
                    if m.get("source_url"):
                        st.markdown(f"[Official Portal]({m['source_url']})")

                    if st.button(f"Get Application Guide", key=f"guide_{m['id']}"):
                        st.session_state["selected_scheme"] = m
                        st.session_state["page_redirect"] = "3. Guidance & Chat"
                        st.rerun()

# ---------- Page 3: Guidance & Chat ----------
elif page == "3. Guidance & Chat":
    st.header("💬 Application Guidance")

    default_scheme_id = 1
    if "selected_scheme" in st.session_state:
        default_scheme_id = st.session_state["selected_scheme"]["id"]
        del st.session_state["selected_scheme"]

    scheme_id = st.number_input("Scheme ID", min_value=1, value=default_scheme_id)
    question = st.text_area(
        "Ask about this scheme (documents, steps, deadline, eligibility):",
        "What documents do I need and how do I apply?"
    )

    student = st.session_state.get("student", {})

    if st.button("Get Guidance"):
        with st.spinner("Generating personalized guidance..."):
            try:
                payload = {
                    "scheme_id": int(scheme_id),
                    "question": question,
                    "student_profile": student
                }
                resp = requests.post(f"{API_BASE}/guide", json=payload)
                data = resp.json()
                st.markdown("### 📄 Personalized Guidance")
                st.write(data["answer"])
                st.caption(f"Sources: {', '.join(data['sources'])}")
            except Exception as e:
                st.error(f"Error: {e}")

# ---------- Page 4: Admin Panel ----------
elif page == "4. Admin Panel":
    st.header("⚙️ Admin Panel")
    st.subheader("Scheme Management")
    if st.button("Re-index All Scheme PDFs into Vector Store"):
        try:
            resp = requests.post(f"{API_BASE}/admin/index")
            st.success(resp.json()["message"])
        except Exception as e:
            st.error(f"Error: {e}")

    st.subheader("All Schemes")
    try:
        resp = requests.get(f"{API_BASE}/schemes")
        schemes = resp.json()["schemes"]
        st.dataframe(schemes, use_container_width=True)
    except Exception as e:
        st.error(f"Error loading schemes: {e}")

st.sidebar.markdown("---")
st.sidebar.caption("ScholarGuide AI — AIT Mini Project BCS586")
