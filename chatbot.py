import os
import requests

MODEL = "phi3"

def load_file(path):
    try:
        with open(path, "r") as f:
            return f.read()
    except:
        return ""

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

def ask_llm(prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False
        }
    )
    return response.json().get("response", "No response")

def build_prompt(context, question):
    return f"""
Answer using ONLY syllabus.
If not found → Not mentioned in syllabus.

Context:
{context}

Question:
{question}

Answer:
"""

# -------- INPUT --------
branch = input("Branch: ")
year = input("Year: ")

if year == "year1":
    cycle = input("Cycle: ")
    path = f"syllabus/COMMON/year1/{cycle}"
else:
    sem = input("Semester: ")
    path = f"syllabus/{branch}/{year}/{sem}"

files = os.listdir(path)

for i, f in enumerate(files):
    print(f"{i+1}. {f}")

choice = int(input("Select course: ")) - 1
file_path = f"{path}/{files[choice]}"

syllabus = load_file(file_path)

# CHAT LOOP
while True:
    q = input("\nAsk: ")
    if q.lower() == "exit":
        break

    context = retrieve_chunks(syllabus, q)
    prompt = build_prompt(context, q)
    print("\nAnswer:\n", ask_llm(prompt))