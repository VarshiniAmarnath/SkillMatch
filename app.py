import streamlit as st
import sqlite3
import bcrypt
import re
import spacy
import nltk
from PyPDF2 import PdfReader
from nltk.corpus import stopwords
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from datetime import datetime
import time

# ---------------- SETUP ----------------
nltk.download("stopwords")
nlp = spacy.load("en_core_web_sm")
st.set_page_config(page_title="Skill Match", layout="wide")

# ---------------- ULTRA MODERN UI ----------------
st.markdown("""
<style>

/* Background Gradient */
.stApp {
    background: linear-gradient(135deg, #eef2ff, #f8fafc);
}

/* Floating Navbar */
.navbar {
    position: fixed;
    top: 20px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(255,255,255,0.6);
    backdrop-filter: blur(12px);
    padding: 10px 30px;
    border-radius: 40px;
    box-shadow: 0 8px 30px rgba(0,0,0,0.08);
    z-index: 1000;
    font-weight: 600;
}

/* Glass Hero */
.hero {
    text-align:center;
    padding:80px 20px;
    border-radius:25px;
    background: rgba(255,255,255,0.5);
    backdrop-filter: blur(20px);
    margin-bottom:40px;
    animation: fadeIn 1s ease-in-out;
}

/* Glass Card */
.card {
    background: rgba(255,255,255,0.7);
    backdrop-filter: blur(15px);
    padding:30px;
    border-radius:20px;
    box-shadow: 0 10px 40px rgba(0,0,0,0.06);
    margin-bottom:25px;
    animation: slideUp 0.7s ease;
}

/* Animated Button */
div.stButton > button {
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
    color:white;
    border:none;
    border-radius:30px;
    padding:12px 32px;
    font-weight:600;
    transition: all 0.3s ease;
}
div.stButton > button:hover {
    transform: scale(1.05);
    box-shadow:0px 8px 25px rgba(0,0,0,0.15);
}

/* Skill Tags */
.skill-tag {
    display:inline-block;
    padding:8px 16px;
    margin:6px;
    border-radius:25px;
    background: rgba(99,102,241,0.1);
    font-size:14px;
}

/* Circular Gauge */
.gauge {
    width:200px;
    height:200px;
    border-radius:50%;
    background:conic-gradient(#6366f1 var(--percent), #e6e6e6 0deg);
    display:flex;
    align-items:center;
    justify-content:center;
    margin:auto;
}
.gauge-inner {
    width:150px;
    height:150px;
    background:white;
    border-radius:50%;
    display:flex;
    flex-direction:column;
    align-items:center;
    justify-content:center;
    font-size:26px;
    font-weight:bold;
}

/* Animations */
@keyframes fadeIn {
    from {opacity:0;}
    to {opacity:1;}
}
@keyframes slideUp {
    from {transform:translateY(25px); opacity:0;}
    to {transform:translateY(0px); opacity:1;}
}

</style>
""", unsafe_allow_html=True)

# Floating Navbar
st.markdown("<div class='navbar'>Skill Match</div>", unsafe_allow_html=True)

# ---------------- DATABASE ----------------
def create_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            password BLOB
        )
    """)
    conn.commit()
    conn.close()

create_db()

# ---------------- AUTH ----------------
def register_user(email, password):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    hashed_pw = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    try:
        cursor.execute("INSERT INTO users VALUES (?, ?)", (email, hashed_pw))
        conn.commit()
        return True
    except:
        return False
    finally:
        conn.close()

def login_user(email, password):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT password FROM users WHERE email=?", (email,))
    result = cursor.fetchone()
    conn.close()
    if result and bcrypt.checkpw(password.encode(), result[0]):
        return True
    return False

# ---------------- NLP ----------------
def preprocess(text):
    text = text.lower()
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    doc = nlp(text)
    tokens = [
        token.lemma_
        for token in doc
        if token.text not in stopwords.words("english") and token.is_alpha
    ]
    return " ".join(tokens)

skills_list = [
    "python","java","sql","excel","power bi","tableau",
    "machine learning","deep learning","numpy","pandas",
    "scikit-learn","tensorflow","statistics"
]

def extract_skills(text):
    return list({skill for skill in skills_list if skill in text})

def calculate_match(resume_clean, jd_clean):
    resume_skills = extract_skills(resume_clean)
    jd_skills = extract_skills(jd_clean)
    matched = list(set(resume_skills) & set(jd_skills))
    missing = list(set(jd_skills) - set(resume_skills))

    skill_score = (len(matched) / len(jd_skills)) * 100 if jd_skills else 0
    vectorizer = TfidfVectorizer()
    vectors = vectorizer.fit_transform([resume_clean, jd_clean])
    text_score = cosine_similarity(vectors[0:1], vectors[1:2])[0][0] * 100
    final_score = round((0.6 * skill_score) + (0.4 * text_score), 2)

    return final_score, matched, missing

# ---------------- SESSION ----------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "resume_text" not in st.session_state:
    st.session_state.resume_text = ""
if "jd_text" not in st.session_state:
    st.session_state.jd_text = ""

# ---------------- LOGIN ----------------
if not st.session_state.logged_in:

    st.markdown("<div class='hero'><h1>Resume Match and Skill Suggestor</h1></div>", unsafe_allow_html=True)

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    col1,col2=st.columns(2)

    with col1:
        if st.button("Login"):
            if login_user(email,password):
                st.session_state.logged_in=True
                st.rerun()
            else:
                st.error("Invalid credentials")

    with col2:
        if st.button("Register"):
            if register_user(email,password):
                st.success("Account created")

# ---------------- MAIN ----------------
else:

    st.markdown("<div class='hero'><h2>Resume Match and Skill Suggestor</h2></div>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        uploaded_resume = st.file_uploader("Upload Resume", type=["pdf","txt"])
        if uploaded_resume:
            text=""
            if uploaded_resume.type=="text/plain":
                text=str(uploaded_resume.read(),"utf-8")
            else:
                reader=PdfReader(uploaded_resume)
                for p in reader.pages:
                    text+=p.extract_text()
            st.session_state.resume_text=text
        st.session_state.resume_text=st.text_area("Or Paste Resume",value=st.session_state.resume_text,height=200)
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        uploaded_jd = st.file_uploader("Upload Job Description", type=["pdf","txt"])
        if uploaded_jd:
            text=""
            if uploaded_jd.type=="text/plain":
                text=str(uploaded_jd.read(),"utf-8")
            else:
                reader=PdfReader(uploaded_jd)
                for p in reader.pages:
                    text+=p.extract_text()
            st.session_state.jd_text=text
        st.session_state.jd_text=st.text_area("Or Paste JD",value=st.session_state.jd_text,height=200)
        st.markdown("</div>", unsafe_allow_html=True)

    if st.button("Analyze Match"):

        if st.session_state.resume_text and st.session_state.jd_text:

            with st.spinner("Analyzing..."):
                time.sleep(1.5)

            clean_resume=preprocess(st.session_state.resume_text)
            clean_jd=preprocess(st.session_state.jd_text)
            score,matched,missing=calculate_match(clean_resume,clean_jd)

            interpretation = "Excellent Match 🚀" if score>=75 else "Good Match 👍" if score>=50 else "Needs Improvement 📈"

            st.markdown("<div class='card' id='results'>", unsafe_allow_html=True)
            st.subheader("Your Match Score")

            percent_deg = score * 3.6
            st.markdown(f"""
            <div class="gauge" style="--percent:{percent_deg}deg">
                <div class="gauge-inner">
                    {score}%<br>
                    <span style='font-size:14px; font-weight:normal;'>{interpretation}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("### Matching Skills")
            for skill in matched:
                st.markdown(f"<span class='skill-tag'>{skill.title()}</span>", unsafe_allow_html=True)

            st.markdown("### Missing Skills")
            for skill in missing:
                st.markdown(f"<span class='skill-tag'>{skill.title()}</span>", unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)

            # Auto Scroll
            st.markdown("""
                <script>
                    document.getElementById('results').scrollIntoView({behavior: "smooth"});
                </script>
            """, unsafe_allow_html=True)

        else:
            st.warning("Please upload both Resume and Job Description.")