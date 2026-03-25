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
import time
import plotly.express as px
import pandas as pd

nltk.download("stopwords")
nlp = spacy.load("en_core_web_sm")

st.set_page_config(page_title="Skill Match", layout="wide")

# ---------------- UI ----------------
st.markdown("""
<style>
.stApp {background:linear-gradient(135deg,#f8fafc,#eef2f7);}
.navbar{
position:fixed;top:20px;left:50%;transform:translateX(-50%);
background:white;padding:10px 35px;border-radius:50px;
box-shadow:0 10px 25px rgba(0,0,0,0.08);font-weight:700;z-index:1000;}
.hero{text-align:center;padding:70px 10px 30px;}
.card{background:white;padding:25px;border-radius:18px;
box-shadow:0 10px 30px rgba(0,0,0,0.06);margin-bottom:20px;}
div.stButton>button{
background:linear-gradient(135deg,#1e3a8a,#2563eb);
color:white;border:none;border-radius:25px;padding:10px 28px;font-weight:600;}
.skill-tag{
display:inline-block;padding:6px 14px;margin:4px;border-radius:20px;
background:rgba(37,99,235,0.1);font-size:14px;}
.gauge{
width:200px;height:200px;border-radius:50%;
background:conic-gradient(#2563eb var(--percent),#e6e6e6 0deg);
display:flex;align-items:center;justify-content:center;margin:auto;}
.gauge-inner{
width:150px;height:150px;background:white;border-radius:50%;
display:flex;flex-direction:column;align-items:center;justify-content:center;
font-size:24px;font-weight:bold;text-align:center;}
.remark{font-size:14px;margin-top:6px;font-weight:500;}
h1, h2, h3 {color:#1e3a8a;}
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='navbar'>Skill Match</div>", unsafe_allow_html=True)

# ---------------- DATABASE ----------------
def create_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS users (email TEXT PRIMARY KEY,password BLOB)")
    conn.commit()
    conn.close()

create_db()

def register_user(email,password):
    conn=sqlite3.connect("users.db")
    cursor=conn.cursor()
    hashed_pw=bcrypt.hashpw(password.encode(),bcrypt.gensalt())
    try:
        cursor.execute("INSERT INTO users VALUES (?,?)",(email,hashed_pw))
        conn.commit()
        return True
    except:
        return False
    finally:
        conn.close()

def login_user(email,password):
    conn=sqlite3.connect("users.db")
    cursor=conn.cursor()
    cursor.execute("SELECT password FROM users WHERE email=?",(email,))
    result=cursor.fetchone()
    conn.close()
    if result and bcrypt.checkpw(password.encode(),result[0]):
        return True
    return False

# ---------------- NLP ----------------
def preprocess(text):
    text=text.lower()
    text=re.sub(r"[^a-zA-Z0-9\s]"," ",text)
    doc=nlp(text)
    tokens=[token.lemma_ for token in doc
            if token.text not in stopwords.words("english") and token.is_alpha]
    return " ".join(tokens)

skills_list=[
"python","java","sql","excel","power bi","tableau",
"machine learning","deep learning","numpy","pandas",
"scikit-learn","tensorflow","statistics"
]

def extract_skills(text):
    return list({skill for skill in skills_list if skill in text})

def calculate_match(resume_clean,jd_clean):
    resume_skills=extract_skills(resume_clean)
    jd_skills=extract_skills(jd_clean)

    matched=list(set(resume_skills)&set(jd_skills))
    missing=list(set(jd_skills)-set(resume_skills))

    skill_score=(len(matched)/len(jd_skills))*100 if jd_skills else 0
    vectorizer=TfidfVectorizer()
    vectors=vectorizer.fit_transform([resume_clean,jd_clean])
    text_score=cosine_similarity(vectors[0:1],vectors[1:2])[0][0]*100

    final_score=round((0.6*skill_score)+(0.4*text_score),2)
    return final_score,matched,missing,resume_skills,jd_skills

# ---------------- SUGGESTIONS ----------------
def generate_suggestions(skill,resume_skills,jd_text):

    freq=jd_text.count(skill)

    if freq>=3:
        level="Advanced"
        time_est="6-8 weeks"
    elif freq==2:
        level="Intermediate"
        time_est="4-5 weeks"
    else:
        level="Basic"
        time_est="2-3 weeks"

    suggestions={
    "python":["Build automation scripts","Practice pandas","Create backend project"],
    "sql":["Practice joins","Solve SQL problems","Build database project"],
    "machine learning":["Study ML models","Build ML project","Practice evaluation"],
    "deep learning":["Learn neural networks","Build CNN project","Understand training"]
    }

    path=suggestions.get(skill,[
        "Complete an online course",
        "Build a project",
        "Practice interview questions"
    ])

    return level,time_est,path

# ---------------- SESSION ----------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in=False
if "analysis_done" not in st.session_state:
    st.session_state.analysis_done=False

# ---------------- LOGIN ----------------
if not st.session_state.logged_in:

    st.markdown("<div class='hero'><h1>Skill Match</h1><h4>Resume Match and Skill Suggestor</h4></div>",unsafe_allow_html=True)

    email=st.text_input("Email")
    password=st.text_input("Password",type="password")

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

    st.markdown("<div class='hero'><h1>Skill Match</h1><h4>Resume Match and Skill Suggestor</h4></div>",unsafe_allow_html=True)

    col1,col2=st.columns(2)

    with col1:
        st.markdown("<div class='card'>",unsafe_allow_html=True)
        uploaded_resume=st.file_uploader("Upload Resume",type=["pdf","txt"])
        resume_text=""

        if uploaded_resume:
            if uploaded_resume.type=="text/plain":
                resume_text=str(uploaded_resume.read(),"utf-8")
            else:
                reader=PdfReader(uploaded_resume)
                for page in reader.pages:
                    resume_text+=page.extract_text()

        resume_text=st.text_area("Or Paste Resume",value=resume_text,height=180)
        st.markdown("</div>",unsafe_allow_html=True)

    with col2:
        st.markdown("<div class='card'>",unsafe_allow_html=True)
        uploaded_jd=st.file_uploader("Upload Job Description",type=["pdf","txt"])
        jd_text=""

        if uploaded_jd:
            if uploaded_jd.type=="text/plain":
                jd_text=str(uploaded_jd.read(),"utf-8")
            else:
                reader=PdfReader(uploaded_jd)
                for page in reader.pages:
                    jd_text+=page.extract_text()

        jd_text=st.text_area("Or Paste Job Description",value=jd_text,height=180)
        st.markdown("</div>",unsafe_allow_html=True)

    if st.button("Analyze Match"):

        if resume_text and jd_text:

            progress = st.progress(0)
            for i in range(100):
                time.sleep(0.01)
                progress.progress(i + 1)

            clean_resume=preprocess(resume_text)
            clean_jd=preprocess(jd_text)

            score,matched,missing,resume_skills,jd_skills=calculate_match(clean_resume,clean_jd)

            st.session_state.score=score
            st.session_state.matched=matched
            st.session_state.missing=missing
            st.session_state.resume_skills=resume_skills
            st.session_state.jd_text=clean_jd
            st.session_state.analysis_done=True
            st.session_state.show_suggestions=False

    if st.session_state.analysis_done:

        score=st.session_state.score
        percent_deg=score*3.6

        if score>=75:
            remark="Excellent Match"
        elif score>=50:
            remark="Good Match"
        else:
            remark="Needs Improvement"

        st.markdown("<div class='card'>",unsafe_allow_html=True)

        colA,colB=st.columns([1,2])

        with colA:
            st.markdown(f"""
            <div class="gauge" style="--percent:{percent_deg}deg">
                <div class="gauge-inner">
                    {score}%
                    <div class="remark">{remark}</div>
                </div>
            </div>
            """,unsafe_allow_html=True)

        with colB:
            st.subheader("Matching Skills")
            for skill in st.session_state.matched:
                st.markdown(f"<span class='skill-tag'>{skill.title()}</span>",unsafe_allow_html=True)

            st.subheader("Missing Skills")
            for skill in st.session_state.missing:
                st.markdown(f"<span class='skill-tag'>{skill.title()}</span>",unsafe_allow_html=True)

        # -------- DASHBOARD VISUALS --------
        st.subheader("Skill Comparison")

        df = pd.DataFrame({
            "Category": ["Matched Skills", "Missing Skills"],
            "Count": [len(st.session_state.matched), len(st.session_state.missing)]
        })

        fig = px.bar(df, x="Category", y="Count", text="Count")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Match Distribution")

        df_pie = pd.DataFrame({
            "Type": ["Matched", "Missing"],
            "Value": [len(st.session_state.matched), len(st.session_state.missing)]
        })

        fig_pie = px.pie(df_pie, names="Type", values="Value")
        st.plotly_chart(fig_pie, use_container_width=True)

        if st.session_state.missing:
            if st.button("Skill Suggestions"):
                st.session_state.show_suggestions=True

        st.markdown("</div>",unsafe_allow_html=True)

    if st.session_state.get("show_suggestions"):

        st.markdown("<div class='card'>",unsafe_allow_html=True)
        st.subheader("Skill Development Plan")

        for skill in st.session_state.missing:

            level,time_est,path=generate_suggestions(
                skill,
                st.session_state.resume_skills,
                st.session_state.jd_text
            )

            st.markdown(f"**{skill.title()}**")
            st.markdown(f"Required Level: {level}")
            st.markdown(f"Estimated Time: {time_est}")

            for step in path:
                st.markdown(f"- {step}")

            st.markdown("---")

        st.markdown("</div>",unsafe_allow_html=True)