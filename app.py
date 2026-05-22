from flask import Flask, render_template, request
import os
from dotenv import load_dotenv
from PyPDF2 import PdfReader
import requests

load_dotenv()

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")


# Extract text from PDF
def extract_text_from_pdf(pdf_path):

    text = ""

    reader = PdfReader(pdf_path)

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text += page_text

    return text


# Check whether uploaded file is a resume
def is_resume(text):

    keywords = [
        "education",
        "skills",
        "experience",
        "projects",
        "internship",
        "certification",
        "resume"
    ]

    text = text.lower()

    matches = sum(keyword in text for keyword in keywords)

    return matches >= 3


@app.route("/", methods=["GET", "POST"])
def home():

    result = ""

    if request.method == "POST":

        file = request.files["resume"]
        job_description = request.form["job_description"]

        if file:

            if not file.filename.endswith(".pdf"):

                result = "Please upload only PDF resume files."

                return render_template("index.html", result=result)

            file_path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                file.filename
            )

            file.save(file_path)

            resume_text = extract_text_from_pdf(file_path)

            if not is_resume(resume_text):

                result = "Uploaded file is not a valid resume."

                return render_template("index.html", result=result)

            prompt = f"""
Analyze this resume and compare it with the job description.

Give output in this format:

Resume Summary:
Job Match Percentage:
Matching Skills:
Missing Skills:
Strengths:
Weaknesses:
Suggestions to Improve:
Selection Chances:
Recommended Certifications:

Resume:
{resume_text}

Job Description:
{job_description}
"""

            headers = {
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json"
            }

            data = {
                "model": "openai/gpt-3.5-turbo",
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            }

            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=data
            )

            response_json = response.json()

            result = response_json["choices"][0]["message"]["content"]

    return render_template("index.html", result=result)


if __name__ == "__main__":
    app.run(debug=True)