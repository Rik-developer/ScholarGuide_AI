"""Design tokens and global CSS for ScholarGuide AI.

Visual language: warm editorial paper, deep forest ink, emerald and saffron
accents. Display type is Instrument Serif, UI type is DM Sans and metadata
uses JetBrains Mono.
"""

PAGES = ["Home", "Matches", "Explore", "Guide", "Tracker", "Deadlines", "Admin"]

PROVIDERS = ["Central", "State", "Institutional", "Corporate"]
LEVELS = ["UG", "PG", "PhD", "School"]
CATEGORIES = ["General", "OBC", "SC", "ST", "EBC", "Minority", "PwD", "DNT", "BPL"]
GENDERS = ["Male", "Female", "Other"]
STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa",
    "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
    "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal", "Andaman & Nicobar Islands",
    "Chandigarh", "Dadra & Nagar Haveli and Daman & Diu", "Delhi", "Jammu & Kashmir",
    "Ladakh", "Lakshadweep", "Puducherry",
]
STREAMS = [
    "All", "Computer Science", "IT", "Electronics", "Engineering", "Mechanical Engineering",
    "Technology", "Medical", "Pharmacy", "Biotechnology", "Life Sciences", "Science",
    "Research", "Arts", "Humanities", "History", "Commerce", "Management", "Law",
    "Architecture", "Diploma", "Energy", "Geology", "Geophysics",
]
APP_KEYS = ["shortlisted", "preparing", "applied", "approved", "rejected"]
APP_LABELS = {
    "shortlisted": "Shortlisted",
    "preparing": "Preparing docs",
    "applied": "Applied",
    "approved": "Approved",
    "rejected": "Not selected",
}

CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  --bg: #F4F0E5;
  --bg-2: #ECE6D6;
  --surface: #FFFDF8;
  --surface-2: #FAF6EC;
  --ink: #10231D;
  --ink-2: #2C3E37;
  --muted: #68766F;
  --line: rgba(16, 35, 29, 0.12);
  --line-strong: rgba(16, 35, 29, 0.2);
  --green: #157A5B;
  --green-dark: #0E3B2E;
  --green-soft: #E3F0E9;
  --gold: #E4A637;
  --gold-soft: #FBF0D9;
  --gold-ink: #7A5209;
  --coral: #C9553D;
  --coral-soft: #FBE7E1;
  --blue: #2B4C7E;
  --blue-soft: #E7EDF7;
  --radius: 22px;
  --serif: 'Instrument Serif', Georgia, 'Times New Roman', serif;
  --sans: 'DM Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --mono: 'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, monospace;
}

html, body, [class*="css"], .stApp, button, input, textarea, select {
  font-family: var(--sans);
}
.stApp {
  background:
    radial-gradient(1100px 520px at 88% -8%, rgba(21, 122, 91, 0.10), transparent 62%),
    radial-gradient(820px 480px at -8% 18%, rgba(228, 166, 55, 0.11), transparent 58%),
    var(--bg);
  color: var(--ink);
}
#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"],
section[data-testid="stSidebar"] {
  display: none !important;
}
.block-container, div[data-testid="stMainBlockContainer"] {
  max-width: 1220px !important;
  padding: 1.1rem 2.2rem 4rem !important;
}
div[data-testid="stVerticalBlock"] { gap: 0.85rem; }

/* ---------- Typography ---------- */
/* Streamlit 1.32 wraps markdown in div.stMarkdown (and custom HTML fragments
   also land inside it). Base rules here are intentionally low-specificity so
   the .sg-* component styles further down always win for custom HTML. */
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
  font-family: var(--serif);
  font-weight: 400;
  color: var(--ink);
  letter-spacing: -0.01em;
  line-height: 1.14;
}
.stMarkdown h2 { font-size: 1.65rem; margin: 1.15rem 0 0.35rem; color: var(--green-dark); }
.stMarkdown h3 { font-size: 1.3rem; margin: 0.9rem 0 0.3rem; }
.stMarkdown p,
.stMarkdown li {
  color: var(--ink-2);
  font-size: 0.93rem;
  line-height: 1.65;
}
.stMarkdown strong { color: var(--ink); font-weight: 600; }
.stMarkdown a { color: var(--green); }
.stMarkdown ul, .stMarkdown ol { padding-left: 1.2rem; }
div[data-testid="stCaptionContainer"] p {
  color: var(--muted) !important;
  font-size: 0.8rem !important;
  line-height: 1.5;
}

/* ---------- Top brand bar ---------- */
.sg-topbar {
  display: flex; align-items: center; justify-content: space-between;
  gap: 1rem; padding: 0.35rem 0 0.95rem;
}
.sg-brand { display: inline-flex; align-items: center; gap: 0.62rem; }
.sg-brand-mark {
  width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center;
  background: var(--ink); color: #F3D28C;
  box-shadow: 0 8px 18px -10px rgba(16, 35, 29, 0.7);
}
.sg-brand-name {
  font-family: var(--serif); font-size: 1.58rem; color: var(--ink); line-height: 1;
  letter-spacing: -0.01em;
}
.sg-brand-dot { color: var(--gold); }
.sg-brand-ai {
  font-family: var(--mono); font-size: 0.62rem; letter-spacing: 0.14em;
  padding: 0.22rem 0.45rem; border-radius: 999px;
  border: 1px solid var(--line-strong); color: var(--green-dark);
  background: rgba(255, 253, 248, 0.7);
}
.sg-topmeta {
  display: inline-flex; align-items: center; gap: 0.5rem;
  font-family: var(--mono); font-size: 0.68rem; letter-spacing: 0.08em;
  text-transform: uppercase; color: var(--muted);
}
.sg-live-dot {
  width: 7px; height: 7px; border-radius: 50%; background: var(--green);
  box-shadow: 0 0 0 4px rgba(21, 122, 91, 0.14);
}

/* ---------- Navigation radio ---------- */
div[data-testid="stRadio"] { margin-bottom: 0.35rem; }
div[data-testid="stRadio"] > label { display: none; }
div[data-testid="stRadio"] div[role="radiogroup"] {
  display: flex !important; flex-wrap: wrap; gap: 0.15rem;
  width: fit-content; max-width: 100%;
  background: rgba(255, 253, 248, 0.88);
  border: 1px solid var(--line); border-radius: 999px;
  padding: 0.32rem;
  box-shadow: 0 14px 34px -26px rgba(16, 35, 29, 0.55);
  backdrop-filter: blur(10px);
}
div[data-testid="stRadio"] div[role="radiogroup"] > label {
  display: inline-flex !important; align-items: center;
  margin: 0 !important; padding: 0.42rem 0.92rem !important;
  border-radius: 999px; cursor: pointer;
  transition: background 0.18s ease, color 0.18s ease;
}
div[data-testid="stRadio"] div[role="radiogroup"] > label > div:first-child {
  display: none !important;
}
div[data-testid="stRadio"] div[role="radiogroup"] > label p {
  margin: 0 !important; font-size: 0.84rem !important; font-weight: 600 !important;
  color: var(--ink-2) !important; line-height: 1.2;
}
div[data-testid="stRadio"] div[role="radiogroup"] > label:hover {
  background: var(--green-soft);
}
div[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) {
  background: var(--ink) !important;
}
div[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) p {
  color: #FBF7EC !important;
}

/* ---------- Buttons ---------- */
div[data-testid="stButton"] > button,
div[data-testid="stDownloadButton"] > button,
div[data-testid="stFormSubmitButton"] > button {
  font-family: var(--sans) !important;
  font-weight: 600 !important;
  font-size: 0.86rem !important;
  border-radius: 999px !important;
  border: 1px solid var(--line-strong) !important;
  background: var(--surface) !important;
  color: var(--ink) !important;
  padding: 0.52rem 1.05rem !important;
  min-height: 2.5rem;
  box-shadow: none !important;
  transition: transform 0.16s ease, background 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
}
div[data-testid="stButton"] > button p,
div[data-testid="stDownloadButton"] > button p,
div[data-testid="stFormSubmitButton"] > button p {
  color: inherit !important;
  font-family: var(--sans) !important;
  font-size: inherit !important;
  font-weight: inherit !important;
  line-height: 1.2 !important;
  margin: 0 !important;
}
div[data-testid="stButton"] > button:hover,
div[data-testid="stDownloadButton"] > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover {
  border-color: var(--green) !important;
  color: var(--green-dark) !important;
  background: #FFFFFF !important;
  transform: translateY(-1px);
  box-shadow: 0 12px 22px -16px rgba(16, 35, 29, 0.55) !important;
}
div[data-testid="stButton"] > button:focus:not(:active),
div[data-testid="stDownloadButton"] > button:focus:not(:active),
div[data-testid="stFormSubmitButton"] > button:focus:not(:active) {
  border-color: var(--green) !important;
  color: var(--ink) !important;
  box-shadow: 0 0 0 3px rgba(21, 122, 91, 0.18) !important;
}
div[data-testid="stButton"] > button[kind^="primary"],
div[data-testid="stDownloadButton"] > button[kind^="primary"],
div[data-testid="stFormSubmitButton"] > button[kind^="primary"],
div[data-testid="stButton"] > button[data-testid^="stBaseButton-primary"],
div[data-testid="stFormSubmitButton"] > button[data-testid^="stBaseButton-primary"],
div[data-testid="stDownloadButton"] > button[data-testid^="stBaseButton-primary"] {
  background: var(--ink) !important;
  border-color: var(--ink) !important;
  color: #FBF7EC !important;
}
div[data-testid="stButton"] > button[kind^="primary"]:hover,
div[data-testid="stDownloadButton"] > button[kind^="primary"]:hover,
div[data-testid="stFormSubmitButton"] > button[kind^="primary"]:hover,
div[data-testid="stButton"] > button[data-testid^="stBaseButton-primary"]:hover,
div[data-testid="stFormSubmitButton"] > button[data-testid^="stBaseButton-primary"]:hover,
div[data-testid="stDownloadButton"] > button[data-testid^="stBaseButton-primary"]:hover {
  background: var(--green) !important;
  border-color: var(--green) !important;
  color: #FFFFFF !important;
}
div[data-testid="stButton"] > button:disabled,
div[data-testid="stDownloadButton"] > button:disabled {
  opacity: 0.48 !important; transform: none !important;
}

/* ---------- Inputs ---------- */
[data-testid="stWidgetLabel"] p {
  font-size: 0.72rem !important;
  font-weight: 600 !important;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #5A6B64 !important;
  margin-bottom: 0.15rem;
}
div[data-testid="stTextInput"] div[data-baseweb="input"],
div[data-testid="stNumberInput"] div[data-baseweb="input"],
div[data-testid="stTextArea"] div[data-baseweb="textarea"],
div[data-testid="stDateInput"] div[data-baseweb="input"],
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  background-color: #FFFEFB !important;
  border: 1px solid rgba(16, 35, 29, 0.17) !important;
  border-radius: 12px !important;
  box-shadow: none !important;
  color: var(--ink) !important;
  transition: border-color 0.16s ease, box-shadow 0.16s ease;
}
div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within,
div[data-testid="stNumberInput"] div[data-baseweb="input"]:focus-within,
div[data-testid="stTextArea"] div[data-baseweb="textarea"]:focus-within,
div[data-testid="stDateInput"] div[data-baseweb="input"]:focus-within,
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within {
  border-color: var(--green) !important;
  box-shadow: 0 0 0 3px rgba(21, 122, 91, 0.14) !important;
}
div[data-baseweb="base-input"], div[data-baseweb="base-input"] input {
  background: transparent !important; color: var(--ink) !important;
}
div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input,
div[data-testid="stTextArea"] textarea,
div[data-testid="stDateInput"] input,
div[data-testid="stSelectbox"] input {
  color: var(--ink) !important;
  font-size: 0.92rem !important;
  font-family: var(--sans) !important;
  padding: 0.5rem 0.72rem !important;
}
div[data-testid="stTextArea"] textarea { padding: 0.65rem 0.72rem !important; line-height: 1.55; }
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  min-height: 42px; padding-left: 0.35rem;
}
div[data-testid="stSelectbox"] svg { color: var(--ink-2) !important; }
div[data-testid="stNumberInput"] button {
  background: transparent !important; border-color: var(--line) !important; color: var(--ink-2) !important;
}
div[data-baseweb="popover"] div[role="listbox"],
div[data-baseweb="popover"] ul {
  background: var(--surface) !important;
  border: 1px solid var(--line) !important;
  border-radius: 14px !important;
  box-shadow: 0 24px 50px -24px rgba(16, 35, 29, 0.4) !important;
  font-family: var(--sans) !important;
}
div[data-baseweb="popover"] li { color: var(--ink) !important; font-size: 0.9rem !important; }
div[data-baseweb="popover"] li:hover { background: var(--green-soft) !important; }

/* ---------- Forms & bordered containers ---------- */
div[data-testid="stForm"] {
  background: rgba(255, 253, 248, 0.94);
  border: 1px solid var(--line);
  border-radius: 26px;
  padding: 1.5rem 1.55rem 1.25rem;
  box-shadow: 0 34px 70px -52px rgba(16, 35, 29, 0.55);
}
/* Forms rendered inside an explicit card container shouldn't double-wrap. */
div[data-testid="stVerticalBlockBorderWrapper"]:not(.st-emotion-cache-0) div[data-testid="stForm"] {
  background: transparent;
  border: 0;
  border-radius: 0;
  padding: 0;
  box-shadow: none;
}
/* Streamlit wraps every vertical block in stVerticalBlockBorderWrapper; only
   containers created with st.container(border=True) get a non-default emotion
   class (r421ms instead of 0). Scope the card styling to those explicitly
   bordered containers so the page root and plain layout blocks stay flat. */
div[data-testid="stVerticalBlockBorderWrapper"]:not(.st-emotion-cache-0) {
  background: rgba(255, 253, 248, 0.94);
  border: 1px solid var(--line) !important;
  border-radius: var(--radius) !important;
  padding: 1.05rem 1.15rem !important;
  box-shadow: 0 24px 50px -44px rgba(16, 35, 29, 0.5);
}
div[data-testid="stExpander"] {
  background: var(--surface); border: 1px solid var(--line); border-radius: 16px;
}
div[data-testid="stExpander"] summary { font-weight: 600; color: var(--ink); }
div[data-testid="stAlert"] {
  border-radius: 14px; border: 1px solid var(--line);
  background: var(--surface); color: var(--ink);
}
div[data-testid="stSpinner"] i { border-color: var(--green) !important; }

/* ---------- Tabs ---------- */
div[data-testid="stTabs"] [data-baseweb="tab-list"] {
  gap: 0.3rem; border-bottom: 1px solid var(--line); margin-bottom: 0.6rem;
}
div[data-testid="stTabs"] [data-baseweb="tab"] {
  height: auto; padding: 0.6rem 0.95rem; border-radius: 12px 12px 0 0;
  font-weight: 600; font-size: 0.88rem; color: var(--muted);
}
div[data-testid="stTabs"] [data-baseweb="tab"] p { font-size: 0.88rem !important; font-weight: 600 !important; }
div[data-testid="stTabs"] [aria-selected="true"] { color: var(--ink) !important; background: rgba(255, 253, 248, 0.6); }
div[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: var(--green); height: 2px; }

/* ---------- Hero ---------- */
.sg-hero {
  position: relative; overflow: hidden;
  border-radius: 30px; padding: 3rem 3rem 2.7rem;
  color: #F4F0E5; margin-bottom: 1.3rem;
  background:
    radial-gradient(560px 320px at 86% 12%, rgba(21, 122, 91, 0.62), transparent 64%),
    radial-gradient(380px 240px at 4% 100%, rgba(228, 166, 55, 0.28), transparent 60%),
    linear-gradient(135deg, #0E2A23 0%, #10231D 54%, #0A1915 100%);
  border: 1px solid rgba(255, 255, 255, 0.07);
  box-shadow: 0 44px 90px -58px rgba(16, 35, 29, 0.85);
}
.sg-hero-grid {
  display: grid; grid-template-columns: 1.32fr 0.88fr; gap: 2.2rem; align-items: center;
}
.sg-hero-compact { padding: 2.3rem 2.6rem 2.2rem; }
.sg-eyebrow {
  display: inline-flex; align-items: center; gap: 0.55rem;
  font-family: var(--mono); font-size: 0.68rem; font-weight: 500;
  letter-spacing: 0.16em; text-transform: uppercase; color: #A9C7B8;
}
.sg-eyebrow::before {
  content: ''; width: 22px; height: 1px; background: var(--gold);
}
.sg-hero h1 {
  font-family: var(--serif); font-weight: 400; font-size: 3.7rem;
  line-height: 0.99; letter-spacing: -0.02em; margin: 1rem 0 0.95rem; color: #F7F3E8;
}
.sg-hero h1 em { font-style: italic; color: #F0CE8B; }
.sg-hero-compact h1 { font-size: 3rem; }
.sg-hero p.lede {
  color: rgba(244, 240, 229, 0.78); font-size: 1rem; line-height: 1.65;
  max-width: 35rem; margin: 0;
}
.sg-chips { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 1.45rem; }
.sg-chip {
  display: inline-flex; align-items: center; gap: 0.4rem;
  padding: 0.38rem 0.78rem; border-radius: 999px;
  background: rgba(255, 255, 255, 0.07); border: 1px solid rgba(255, 255, 255, 0.13);
  color: #E7EFEA; font-size: 0.77rem; font-weight: 500;
}
.sg-chip b { color: #F3D28C; font-weight: 600; }

/* floating mock match card in hero */
.sg-float-card {
  position: relative; background: rgba(255, 253, 248, 0.97); color: var(--ink);
  border-radius: 20px; padding: 1.15rem 1.2rem 1.2rem;
  box-shadow: 0 30px 60px -24px rgba(0, 0, 0, 0.55);
  transform: rotate(1.1deg);
}
.sg-float-card::before {
  content: ''; position: absolute; inset: 14px -12px -12px 12px;
  border-radius: 20px; border: 1px solid rgba(243, 210, 140, 0.35); z-index: -1;
}
.sg-float-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.65rem; }
.sg-float-score {
  font-family: var(--mono); font-size: 0.66rem; font-weight: 600; letter-spacing: 0.08em;
  background: var(--green-soft); color: var(--green-dark); padding: 0.28rem 0.55rem; border-radius: 999px;
}
.sg-float-card h4 {
  font-family: var(--serif); font-size: 1.38rem; font-weight: 400; margin: 0 0 0.3rem; line-height: 1.1;
}
.sg-float-card .sub { font-size: 0.76rem; color: var(--muted); margin-bottom: 0.75rem; }
.sg-float-bar { height: 6px; border-radius: 999px; background: #EAE3D3; overflow: hidden; margin-bottom: 0.75rem; }
.sg-float-bar span { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--green), #3FA37F); }
.sg-float-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.34rem; }
.sg-float-list li { font-size: 0.76rem; color: var(--ink-2); display: flex; gap: 0.4rem; align-items: flex-start; }
.sg-float-list li::before { content: '✓'; color: var(--green); font-weight: 700; }

/* ---------- Section heads ---------- */
.sg-section-head { margin: 2.1rem 0 0.95rem; }
.sg-section-head h2 {
  font-family: var(--serif); font-weight: 400; font-size: 2.25rem; line-height: 1.05;
  letter-spacing: -0.015em; margin: 0.28rem 0 0.35rem; color: var(--ink);
}
.sg-section-head h2 em { font-style: italic; color: var(--green); }
.sg-section-head p { color: var(--muted); font-size: 0.92rem; max-width: 44rem; margin: 0; line-height: 1.6; }
.sg-kicker {
  font-family: var(--mono); font-size: 0.68rem; font-weight: 600;
  letter-spacing: 0.16em; text-transform: uppercase; color: var(--green);
}
.sg-pagehead {
  display: flex; justify-content: space-between; align-items: flex-end; gap: 1rem;
  padding: 0.55rem 0 0.35rem;
}
.sg-pagehead h1 {
  font-family: var(--serif); font-weight: 400; font-size: 2.75rem; line-height: 1.02;
  letter-spacing: -0.02em; margin: 0.35rem 0 0.4rem; color: var(--ink);
}
.sg-pagehead h1 em { font-style: italic; color: var(--green); }
.sg-pagehead p { color: var(--muted); font-size: 0.93rem; margin: 0; max-width: 46rem; line-height: 1.55; }

/* ---------- Grids & feature cards ---------- */
.sg-grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.9rem; margin-top: 0.7rem; }
.sg-grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.8rem; margin: 0.85rem 0 0.4rem; }
.sg-grid-5 { display: grid; grid-template-columns: repeat(5, 1fr); gap: 0.75rem; margin: 0.85rem 0 0.4rem; }
.sg-feature {
  background: rgba(255, 253, 248, 0.86); border: 1px solid var(--line);
  border-radius: 20px; padding: 1.3rem 1.3rem 1.25rem;
}
.sg-feature-icon {
  width: 38px; height: 38px; border-radius: 11px; display: grid; place-items: center;
  background: var(--green-soft); color: var(--green-dark);
}
.sg-feature-icon.gold { background: var(--gold-soft); color: var(--gold-ink); }
.sg-feature-icon.coral { background: var(--coral-soft); color: var(--coral); }
.sg-feature h3 {
  font-family: var(--serif); font-weight: 400; font-size: 1.42rem;
  margin: 0.8rem 0 0.35rem; color: var(--ink);
}
.sg-feature p { color: var(--muted); font-size: 0.87rem; line-height: 1.6; margin: 0; }
.sg-num {
  font-family: var(--mono); font-size: 0.66rem; letter-spacing: 0.12em; color: var(--muted);
  float: right; margin-top: 0.25rem;
}

/* KPI cards */
.sg-kpi {
  background: rgba(255, 253, 248, 0.94); border: 1px solid var(--line);
  border-radius: 18px; padding: 1rem 1.1rem 0.95rem; position: relative; overflow: hidden;
}
.sg-kpi::after {
  content: ''; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
  background: var(--green); opacity: 0.85;
}
.sg-kpi.gold::after { background: var(--gold); }
.sg-kpi.coral::after { background: var(--coral); }
.sg-kpi.blue::after { background: var(--blue); }
.sg-kpi-label {
  font-family: var(--mono); font-size: 0.64rem; font-weight: 500;
  letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted);
  min-height: 1.6rem; line-height: 1.25;
}
.sg-kpi-val {
  font-family: var(--serif); font-size: 2.3rem; line-height: 1; color: var(--ink);
  margin: 0.42rem 0 0.18rem; letter-spacing: -0.02em;
}
.sg-kpi.gold .sg-kpi-val { color: var(--gold-ink); }
.sg-kpi.coral .sg-kpi-val { color: var(--coral); }
.sg-kpi.blue .sg-kpi-val { color: var(--blue); }
.sg-kpi:not(.gold):not(.coral):not(.blue) .sg-kpi-val { color: var(--green-dark); }
.sg-kpi-hint { color: var(--muted); font-size: 0.76rem; line-height: 1.4; }

/* ---------- Badges ---------- */
.sg-badge {
  display: inline-flex; align-items: center; gap: 0.3rem;
  padding: 0.26rem 0.6rem; border-radius: 999px;
  font-family: var(--mono); font-size: 0.62rem; font-weight: 600;
  letter-spacing: 0.08em; text-transform: uppercase; white-space: nowrap;
}
.b-central { background: var(--ink); color: #F4F0E5; }
.b-state { background: var(--green); color: #FFFFFF; }
.b-inst { background: var(--blue); color: #FFFFFF; }
.b-corp { background: var(--gold); color: var(--ink); }
.b-level { background: transparent; color: var(--ink-2); border: 1px solid var(--line-strong); }
.b-urgent { background: var(--coral); color: #FFFFFF; }
.b-soon { background: var(--gold-soft); color: var(--gold-ink); border: 1px solid rgba(228, 166, 55, 0.35); }
.b-open { background: var(--green-soft); color: var(--green-dark); }
.b-expired, .b-muted { background: #EEE8DA; color: #7C7668; }
.b-ai { background: var(--green-soft); color: var(--green-dark); border: 1px solid rgba(21, 122, 91, 0.2); }

/* ---------- Match cards ---------- */
.sg-match-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: 20px;
  padding: 1.3rem 1.4rem 1.2rem; display: grid; grid-template-columns: 1fr auto;
  gap: 1.1rem; margin-bottom: 0.35rem; position: relative; overflow: hidden;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}
.sg-match-card:hover {
  transform: translateY(-2px); border-color: rgba(21, 122, 91, 0.32);
  box-shadow: 0 26px 48px -34px rgba(16, 35, 29, 0.45);
}
.sg-card-top { display: flex; flex-wrap: wrap; align-items: center; gap: 0.42rem; margin-bottom: 0.6rem; }
.sg-match-title {
  font-family: var(--serif); font-weight: 400; font-size: 1.72rem;
  line-height: 1.08; letter-spacing: -0.01em; margin: 0 0 0.45rem; color: var(--ink);
}
.sg-meta {
  display: flex; flex-wrap: wrap; gap: 0.25rem 1.05rem;
  font-size: 0.79rem; color: var(--muted); margin-bottom: 0.6rem;
}
.sg-meta b { color: var(--ink-2); font-weight: 600; }
.sg-desc {
  color: #4B5C55; font-size: 0.9rem; line-height: 1.58; margin: 0 0 0.72rem; max-width: 64ch;
}
.sg-reasons { display: flex; flex-wrap: wrap; gap: 0.38rem; }
.sg-reason {
  display: inline-flex; align-items: center; gap: 0.32rem;
  font-size: 0.74rem; color: #24473A; background: #EFF5F1;
  border: 1px solid rgba(21, 122, 91, 0.14); border-radius: 999px; padding: 0.24rem 0.58rem;
}
.sg-reason .tick { color: var(--green); font-weight: 700; }
.sg-score { display: flex; flex-direction: column; align-items: center; gap: 0.35rem; min-width: 96px; }
.sg-ring {
  --p: 70; --ring: #157A5B;
  width: 90px; height: 90px; border-radius: 50%; position: relative;
  background: conic-gradient(var(--ring) calc(var(--p) * 1%), #EAE3D3 0);
  display: grid; place-items: center;
}
.sg-ring::before { content: ''; position: absolute; inset: 7px; border-radius: 50%; background: var(--surface); }
.sg-ring span {
  position: relative; font-family: var(--serif); font-size: 1.62rem; color: var(--ink); line-height: 1;
}
.sg-ring span small { font-family: var(--mono); font-size: 0.6rem; color: var(--muted); }
.sg-score-label {
  font-family: var(--mono); font-size: 0.58rem; letter-spacing: 0.13em;
  text-transform: uppercase; color: var(--muted); text-align: center;
}
.sg-checks { margin-top: 0.72rem; }
.sg-checks summary {
  cursor: pointer; font-size: 0.78rem; font-weight: 600; color: var(--green-dark);
  list-style: none;
}
.sg-checks summary::-webkit-details-marker { display: none; }
.sg-checks summary::before { content: '+ '; font-family: var(--mono); }
.sg-checks[open] summary::before { content: '– '; }
.sg-checks-list { list-style: none; padding: 0; margin: 0.45rem 0 0; }
.sg-check {
  display: flex; gap: 0.5rem; align-items: flex-start;
  padding: 0.32rem 0; border-top: 1px dashed rgba(16, 35, 29, 0.09);
  font-size: 0.79rem; color: var(--ink-2);
}
.sg-check .mark { width: 15px; flex: none; font-weight: 700; font-family: var(--mono); font-size: 0.72rem; }
.sg-check.ok .mark { color: var(--green); }
.sg-check.no .mark { color: var(--coral); }
.sg-check b { font-weight: 600; color: var(--ink); margin-right: 0.3rem; }

/* ---------- Compact scheme cards / detail panels ---------- */
.sg-scheme-card .sg-badges { display: flex; flex-wrap: wrap; gap: 0.35rem; margin-bottom: 0.55rem; }
.sg-scheme-card .sg-card-top { margin-bottom: 0.4rem; }
.sg-mini-title {
  font-family: var(--serif); font-weight: 400; font-size: 1.32rem;
  line-height: 1.12; margin: 0 0 0.35rem; color: var(--ink);
}
.sg-mini-desc { font-size: 0.83rem; color: var(--muted); line-height: 1.55; margin: 0 0 0.55rem; }
.sg-detail-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: 22px;
  padding: 1.35rem 1.4rem; margin-bottom: 0.85rem;
}
.sg-detail-card h2 {
  font-family: var(--serif); font-weight: 400; font-size: 1.8rem;
  line-height: 1.1; margin: 0.55rem 0 0.5rem; color: var(--ink);
}
.sg-detail-grid {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.55rem; margin-top: 0.85rem;
}
.sg-detail-cell {
  background: var(--surface-2); border: 1px solid var(--line);
  border-radius: 12px; padding: 0.55rem 0.65rem;
}
.sg-detail-cell .k {
  font-family: var(--mono); font-size: 0.58rem; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--muted); display: block; margin-bottom: 0.18rem;
}
.sg-detail-cell .v { font-size: 0.82rem; font-weight: 600; color: var(--ink); line-height: 1.35; }
.sg-link {
  display: inline-flex; align-items: center; gap: 0.35rem; margin-top: 0.85rem;
  color: var(--green-dark) !important; font-weight: 600; font-size: 0.84rem;
  text-decoration: none !important; border-bottom: 1px solid rgba(21, 122, 91, 0.35);
}
.sg-elig {
  background: var(--surface); border: 1px solid var(--line); border-radius: 20px;
  padding: 1.15rem 1.25rem;
}
.sg-elig-head { display: flex; justify-content: space-between; align-items: center; gap: 0.7rem; margin-bottom: 0.6rem; }
.sg-elig-head h3 { font-family: var(--serif); font-weight: 400; font-size: 1.45rem; margin: 0; }
.sg-elig-pass { background: var(--green-soft); color: var(--green-dark); }
.sg-elig-fail { background: var(--coral-soft); color: var(--coral); }

/* ---------- Notes / empty states ---------- */
.sg-note {
  background: var(--gold-soft); border: 1px solid rgba(228, 166, 55, 0.32);
  border-radius: 14px; padding: 0.75rem 0.95rem; color: #6B4A0F;
  font-size: 0.84rem; line-height: 1.55; margin: 0.4rem 0;
}
.sg-note.err { background: var(--coral-soft); border-color: rgba(201, 85, 61, 0.28); color: #8A3322; }
.sg-note.ok { background: var(--green-soft); border-color: rgba(21, 122, 91, 0.25); color: var(--green-dark); }
.sg-empty {
  text-align: center; padding: 2.6rem 1.2rem 2.4rem;
  background: rgba(255, 253, 248, 0.78); border: 1px dashed var(--line-strong);
  border-radius: 24px; margin: 0.6rem 0;
}
.sg-empty-icon {
  width: 52px; height: 52px; border-radius: 16px; margin: 0 auto 0.9rem;
  display: grid; place-items: center; background: var(--green-soft); color: var(--green-dark);
  font-family: var(--serif); font-size: 1.6rem;
}
.sg-empty h3 { font-family: var(--serif); font-weight: 400; font-size: 1.65rem; margin: 0 0 0.35rem; color: var(--ink); }
.sg-empty p { color: var(--muted); font-size: 0.9rem; line-height: 1.6; max-width: 34rem; margin: 0 auto; }

/* ---------- Timeline ---------- */
.sg-timeline { margin: 0.8rem 0 0.4rem; padding-left: 1.25rem; border-left: 2px solid var(--line); }
.sg-tl-month {
  position: relative; font-family: var(--mono); font-size: 0.68rem; font-weight: 600;
  letter-spacing: 0.14em; text-transform: uppercase; color: var(--green);
  margin: 1.35rem 0 0.55rem;
}
.sg-tl-month:first-child { margin-top: 0.2rem; }
.sg-tl-month::before {
  content: ''; position: absolute; left: -1.58rem; top: 0.18rem;
  width: 9px; height: 9px; border-radius: 50%; background: var(--green);
  box-shadow: 0 0 0 4px var(--bg);
}
.sg-tl-item {
  position: relative; background: var(--surface); border: 1px solid var(--line);
  border-radius: 16px; padding: 0.8rem 0.95rem; margin-bottom: 0.55rem;
  display: flex; justify-content: space-between; gap: 1rem; align-items: center;
}
.sg-tl-item::before {
  content: ''; position: absolute; left: -1.565rem; top: 1.05rem;
  width: 7px; height: 7px; border-radius: 50%; background: var(--surface);
  border: 2px solid var(--line-strong);
}
.sg-tl-name { font-family: var(--serif); font-size: 1.22rem; line-height: 1.15; color: var(--ink); margin-bottom: 0.22rem; }
.sg-tl-meta { font-size: 0.76rem; color: var(--muted); display: flex; flex-wrap: wrap; gap: 0.3rem 0.75rem; align-items: center; }
.sg-tl-right { text-align: right; white-space: nowrap; display: flex; flex-direction: column; align-items: flex-end; gap: 0.3rem; }
.sg-tl-date { font-family: var(--mono); font-size: 0.72rem; color: var(--ink-2); }

/* ---------- Tracker / admin ---------- */
.sg-app-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.8rem; flex-wrap: wrap; margin-bottom: 0.35rem; }
.sg-app-title { font-family: var(--serif); font-weight: 400; font-size: 1.48rem; line-height: 1.12; margin: 0.35rem 0 0.25rem; color: var(--ink); }
.st-shortlisted { background: var(--gold-soft); color: var(--gold-ink); }
.st-preparing { background: var(--blue-soft); color: var(--blue); }
.st-applied { background: var(--green-soft); color: var(--green-dark); }
.st-approved { background: var(--green); color: #FFFFFF; }
.st-rejected { background: var(--coral-soft); color: var(--coral); }
.sg-bar-row { display: flex; align-items: center; gap: 0.7rem; margin: 0.5rem 0; }
.sg-bar-label { width: 112px; font-size: 0.8rem; font-weight: 600; color: var(--ink-2); flex: none; }
.sg-bar-track { flex: 1; height: 9px; background: #EAE3D3; border-radius: 999px; overflow: hidden; }
.sg-bar-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--green), #48A885); }
.sg-bar-fill.gold { background: linear-gradient(90deg, #C98A22, var(--gold)); }
.sg-bar-val { width: 36px; text-align: right; font-family: var(--mono); font-size: 0.74rem; color: var(--muted); flex: none; }
.sg-audit-item {
  display: flex; justify-content: space-between; gap: 0.8rem; align-items: baseline;
  padding: 0.6rem 0; border-bottom: 1px dashed rgba(16, 35, 29, 0.1);
  font-size: 0.82rem; color: var(--ink-2);
}
.sg-audit-item:last-child { border-bottom: none; }
.sg-audit-meta { font-family: var(--mono); font-size: 0.68rem; color: var(--muted); white-space: nowrap; }

/* Guide answer typography */
.sg-guide-wrap h2 {
  font-family: var(--serif); font-weight: 400; font-size: 1.5rem;
  margin: 1.1rem 0 0.35rem; color: var(--green-dark);
}
.sg-guide-wrap h2:first-child { margin-top: 0.2rem; }
.sg-guide-wrap p, .sg-guide-wrap li { font-size: 0.92rem; line-height: 1.65; color: var(--ink-2); }
.sg-guide-wrap ul, .sg-guide-wrap ol { padding-left: 1.2rem; }
.sg-guide-head {
  display: flex; justify-content: space-between; align-items: center; gap: 0.7rem;
  flex-wrap: wrap; padding-bottom: 0.65rem; margin-bottom: 0.3rem;
  border-bottom: 1px solid var(--line);
}
.sg-guide-head h3 { font-family: var(--serif); font-weight: 400; font-size: 1.6rem; margin: 0; }
.sg-guide-source {
  display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center;
  margin-top: 1rem; padding-top: 0.75rem; border-top: 1px solid var(--line);
  font-size: 0.76rem; color: var(--muted);
}

/* ---------- Responsive ---------- */
@media (max-width: 980px) {
  .block-container, div[data-testid="stMainBlockContainer"] { padding: 0.9rem 1.1rem 3rem !important; }
  .sg-hero { padding: 2.1rem 1.6rem 1.9rem; }
  .sg-hero-grid { grid-template-columns: 1fr; gap: 1.6rem; }
  .sg-hero h1 { font-size: 2.75rem; }
  .sg-hero-compact h1 { font-size: 2.4rem; }
  .sg-float-card { transform: none; max-width: 380px; }
  .sg-grid-3 { grid-template-columns: 1fr; }
  .sg-grid-4 { grid-template-columns: repeat(2, 1fr); }
  .sg-grid-5 { grid-template-columns: repeat(2, 1fr); }
  .sg-topmeta { display: none; }
  .sg-pagehead { flex-direction: column; align-items: flex-start; }
  .sg-pagehead h1 { font-size: 2.25rem; }
}
@media (max-width: 640px) {
  .sg-hero h1 { font-size: 2.25rem; }
  .sg-match-card { grid-template-columns: 1fr; }
  .sg-score { flex-direction: row; justify-content: flex-start; gap: 0.7rem; }
  .sg-ring { width: 64px; height: 64px; }
  .sg-ring span { font-size: 1.2rem; }
  .sg-detail-grid { grid-template-columns: repeat(2, 1fr); }
  .sg-tl-item { flex-direction: column; align-items: flex-start; }
  .sg-tl-right { align-items: flex-start; text-align: left; flex-direction: row; }
  .sg.radio { border-radius: 18px; }
}
"""
