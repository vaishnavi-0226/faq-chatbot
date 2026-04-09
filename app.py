import streamlit as st
import os
import requests

MODEL = "phi3"

# ---------------- LOAD FILE ----------------
def load_file(path):
    try:
        with open(path, "r") as f:
            return f.read()
    except:
        return ""

# ---------------- RAG ----------------
def split_chunks(text, size=200):
    words = text.split()
    return [" ".join(words[i:i+size]) for i in range(0, len(words), size)]

def retrieve_chunks(text, question):
    chunks = split_chunks(text)
    scored = []

    for chunk in chunks:
        score = sum(word.lower() in chunk.lower() for word in question.split())
        scored.append((score, chunk))

    scored.sort(reverse=True)
    return "\n".join([c for s, c in scored[:3]])

# ---------------- BASIC QUERY HANDLER ----------------
def handle_basic_queries(branch, year, courses, question):
    q = question.lower()

    if "how many" in q and "course" in q:
        return f"There are {len(courses)} courses available."

    if "list" in q or "subjects" in q:
        return "Available courses:\n" + "\n".join(courses)

    if "branches" in q:
        return "Available branches: AIML, CSE, MECH, ENC, CIVIL"

    if "year" in q:
        return "Available years: year1, year2, year3, year4"

    if branch.lower() in q and "course" in q:
        return f"{branch} has {len(courses)} courses in this selection."

    return None

# ---------------- PROMPT ----------------
def build_prompt(context, question, history):
    return f"""
You are an intelligent academic assistant.

Instructions:
- Answer clearly and in detail
- Use ONLY the syllabus context
- If not found, say: "Not mentioned in syllabus"
- Explain in simple terms

Chat History:
{history}

Context:
{context}

Question:
{question}

Answer:
"""

# ---------------- LLM CALL ----------------
def ask_llm(prompt):
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False
            }
        )
        return response.json().get("response", "No response")
    except Exception as e:
        return f"Error: {str(e)}"

# ---------------- UI ----------------
st.set_page_config(page_title="Smart AI Chatbot", layout="wide")

st.title("🤖 Smart Syllabus Chatbot")
st.caption("RAG + Ollama (Phi-3)")

# ---------------- SESSION ----------------
if "chat" not in st.session_state:
    st.session_state.chat = []

# ---------------- SIDEBAR ----------------
st.sidebar.header("Select Course")

branch = st.sidebar.selectbox("Branch", ["AIML", "CSE", "MECH", "ENC", "CIVIL"])
year = st.sidebar.selectbox("Year", ["year1", "year2", "year3", "year4"])

if year == "year1":
    cycle = st.sidebar.selectbox("Cycle", ["physics", "chemistry"])
    base_path = f"syllabus/COMMON/year1/{cycle}"
else:
    sem = st.sidebar.selectbox("Semester", ["sem3","sem4","sem5","sem6","sem7","sem8"])
    base_path = f"syllabus/{branch}/{year}/{sem}"

courses = []
if os.path.exists(base_path):
    courses = os.listdir(base_path)

course = st.sidebar.selectbox("Course", courses)

# ---------------- LOAD SYLLABUS ----------------
syllabus = ""
if course:
    file_path = f"{base_path}/{course}"
    syllabus = load_file(file_path)

# ---------------- SHOW SYLLABUS ----------------
with st.expander(" View Syllabus"):
    st.write(syllabus if syllabus else "No syllabus loaded")

# ---------------- CHAT INPUT ----------------
user_input = st.chat_input("Ask your question...")

if user_input:
    st.session_state.chat.append(("user", user_input))

    # BASIC QUERY CHECK
    basic_answer = handle_basic_queries(branch, year, courses, user_input)

    if basic_answer:
        st.session_state.chat.append(("assistant", basic_answer))
    else:
        # Build history
        history_text = "\n".join([f"{r}: {m}" for r, m in st.session_state.chat[-5:]])

        # RAG retrieval
        context = retrieve_chunks(syllabus, user_input)

        # Prompt
        prompt = build_prompt(context, user_input, history_text)

        # LLM answer
        answer = ask_llm(prompt)

        st.session_state.chat.append(("assistant", answer))

# ---------------- DISPLAY CHAT ----------------
for role, msg in st.session_state.chat:
    with st.chat_message(role):
        st.write(msg)