from flask import Flask, request, render_template_string
import random
import PyPDF2

app = Flask(__name__)

# ===================== MODEL ANSWER ===================== #

KEYWORDS = ["intelligence", "machines", "learn", "decision", "human"]

# ===================== AGENTS ===================== #

def extract_text_from_pdf(file):
    text = ""
    pdf = PyPDF2.PdfReader(file)
    for page in pdf.pages:
        text += page.extract_text() or ""
    return text.lower()

def data_agent(form):
    return {
        "id": form["id"],
        "name": form["name"],
        "age": int(form["age"]),
        "gender": form["gender"],
        "attendance": float(form["attendance"]),
        "study_hours": float(form["study_hours"]),
        "math": float(form["math"]),
        "science": float(form["science"]),
        "english": float(form["english"])
    }

def assignment_agent(answer):
    # -------- Understanding (FIXED MIN = 2) -------- #
    matched = sum(1 for word in KEYWORDS if word in answer)
    understanding = max(2, (matched / len(KEYWORDS)) * 10)

    # -------- Completeness (less strict) -------- #
    length_score = min(len(answer.split()) / 15, 1) * 10
    completeness = (understanding + length_score) / 2

    # -------- Presentation (less strict) -------- #
    sentences = answer.count(".")
    presentation = min((sentences + 2) * 2, 10)

    # -------- FINAL SCORE (boosted slightly) -------- #
    final_score = ((understanding + completeness + presentation) / 3) + 1
    final_score = min(final_score, 10)

    return round(understanding,2), round(completeness,2), round(presentation,2), round(final_score,2)

def analysis_agent(student, assignment_score):
    avg_marks = (student["math"] + student["science"] + student["english"]) / 3

    # -------- NORMALIZED PERFORMANCE -------- #
    performance = (
        (student["attendance"] / 100) * 20 +   # attendance out of 100
        (student["study_hours"] / 10) * 20 +   # study hours out of 10
        assignment_score * 3 +
        avg_marks * 0.5
    )

    weak = []
    if student["attendance"] < 75:
        weak.append("Low Attendance")
    if student["study_hours"] < 3:
        weak.append("Low Study Hours")
    if assignment_score < 5:
        weak.append("Weak Assignment")
    if avg_marks < 50:
        weak.append("Low Academics")

    return round(performance,2), round(avg_marks,2), weak

def simulation_agent(avg):
    return min(100, avg + random.randint(5, 15))

def recommendation_agent(score, weak):
    if score < 60:
        return "Try improving study habits and assignment quality."
    if weak:
        return "Improve: " + ", ".join(weak)
    return "Good performance. Keep improving!"

# ===================== HTML ===================== #

HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Student Performance System</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<style>
body {
    font-family: Arial;
    background: linear-gradient(to right, #667eea, #764ba2);
    color: white;
    text-align: center;
}
.container {
    width: 60%;
    margin: auto;
    background: rgba(0,0,0,0.6);
    padding: 20px;
    border-radius: 15px;
}
input, select {
    width: 90%;
    padding: 10px;
    margin: 8px;
    border-radius: 10px;
    border: none;
}
button {
    padding: 10px 20px;
    border-radius: 10px;
    background: #00c6ff;
    border: none;
    color: white;
}
.result {
    margin-top: 20px;
    background: #222;
    padding: 15px;
    border-radius: 10px;
}
</style>
</head>

<body>

<div class="container">
<h2>🎓 Student Performance System (Agentic AI)</h2>

<form method="POST" enctype="multipart/form-data">

<input name="id" placeholder="Student ID" required>
<input name="name" placeholder="Student Name" required>
<input name="age" type="number" placeholder="Age" required>

<select name="gender">
<option>Male</option>
<option>Female</option>
</select>

<input name="attendance" type="number" placeholder="Attendance (0-100%)" required>
<input name="study_hours" type="number" placeholder="Study Hours per Day (0-10)" required>

<h3>📚 Subject Marks (%)</h3>
<input name="math" type="number" placeholder="Math (0-100)" required>
<input name="science" type="number" placeholder="Science (0-100)" required>
<input name="english" type="number" placeholder="English (0-100)" required>

<h3>📄 Upload Assignment (PDF)</h3>
<input type="file" name="pdf" accept=".pdf" required>

<button type="submit">Analyze</button>

</form>

{% if result %}
<div class="result">

<h3>📊 Report</h3>

<p><b>ID:</b> {{result.id}}</p>
<p><b>Name:</b> {{result.name}}</p>

<p><b>Average Marks:</b> {{result.avg}}</p>
<p><b>Performance Score:</b> {{result.score}}</p>

<h4>📌 Assignment Evaluation (Rubric)</h4>
<p>Understanding: {{result.understanding}} / 10</p>
<p>Completeness: {{result.completeness}} / 10</p>
<p>Presentation: {{result.presentation}} / 10</p>
<p><b>Final Assignment Score:</b> {{result.assignment_score}} / 10</p>

<p><b>Weak Areas:</b> {{result.weak}}</p>
<p><b>Predicted Future Avg:</b> {{result.predicted}}</p>
<p><b>Recommendation:</b> {{result.recommendation}}</p>

<canvas id="chart"></canvas>

<script>
new Chart(document.getElementById('chart'), {
    type: 'bar',
    data: {
        labels: ['Math','Science','English','Assignment','Attendance','Study Hours'],
        datasets: [{
            label: 'Performance Data',
            data: [
                {{result.math}},
                {{result.science}},
                {{result.english}},
                {{result.assignment_score}},
                {{result.attendance}},
                {{result.study_hours}}
            ]
        }]
    }
});
</script>

</div>
{% endif %}

</div>
</body>
</html>
"""

# ===================== ROUTE ===================== #

@app.route("/", methods=["GET", "POST"])
def index():
    result = None

    if request.method == "POST":
        student = data_agent(request.form)

        pdf_file = request.files["pdf"]
        extracted_text = extract_text_from_pdf(pdf_file)

        u, c, p, assignment_score = assignment_agent(extracted_text)

        score, avg, weak = analysis_agent(student, assignment_score)
        predicted = simulation_agent(avg)
        rec = recommendation_agent(score, weak)

        result = {
            "id": student["id"],
            "name": student["name"],
            "avg": avg,
            "score": score,
            "understanding": u,
            "completeness": c,
            "presentation": p,
            "assignment_score": assignment_score,
            "weak": ", ".join(weak) if weak else "None",
            "predicted": predicted,
            "recommendation": rec,
            "math": student["math"],
            "science": student["science"],
            "english": student["english"],
            "attendance": student["attendance"],
            "study_hours": student["study_hours"]
        }

    return render_template_string(HTML, result=result)

# ===================== RUN ===================== #

if __name__ == "__main__":
    app.run(debug=True)