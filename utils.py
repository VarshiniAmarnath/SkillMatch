import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

skills_list = [
    "python","java","sql","excel","power bi","machine learning",
    "data analysis","numpy","pandas","tableau",
    "mysql","postgresql","tensorflow","scikit-learn",
    "communication","problem solving"
]

def preprocess(text):
    text = text.lower()
    text = re.sub(r'[^a-zA-Z0-9 ]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def extract_skills(text):
    found_skills = []
    for skill in skills_list:
        if skill in text:
            found_skills.append(skill)
    return list(set(found_skills))

def calculate_similarity(resume_text, jd_text):
    vectorizer = TfidfVectorizer()
    vectors = vectorizer.fit_transform([resume_text, jd_text])
    similarity = cosine_similarity(vectors[0], vectors[1])[0][0]
    return round(similarity * 100, 2)

def suggest_skills(missing_skills):
    suggestions_map = {
        "python": ["numpy", "pandas", "scikit-learn"],
        "sql": ["mysql", "postgresql"],
        "machine learning": ["tensorflow", "scikit-learn"],
        "data analysis": ["excel", "tableau"],
        "power bi": ["tableau"],
        "excel": ["power bi"]
    }

    suggestions = []
    for skill in missing_skills:
        if skill in suggestions_map:
            suggestions.extend(suggestions_map[skill])

    return list(set(suggestions))
