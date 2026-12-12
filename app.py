from flask import Flask, request, jsonify, render_template
from client.proctoring_engine import start_proctoring, stop_proctoring
from flask_cors import CORS
import csv
from datetime import datetime
import os

exam_paused = False
app = Flask(__name__)
CORS(app)

# ==============================
# FILES
# ==============================

LOG_FILE = "violation_log.csv"
RESULTS_FILE = "results.csv"

# ==============================
# CREATE FILES IF NOT EXIST
# ==============================

if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["student_id", "type", "reason", "timestamp"])

if not os.path.exists(RESULTS_FILE):
    with open(RESULTS_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
        "name",
        "roll_no",
        "score_percentage",
        "correct",
        "wrong",
        "skipped",
        "time_taken_seconds",
        "login_time",
        "admin_result"
])

# ==============================
# ROUTES
# ==============================

@app.route("/")
def home():
    return render_template("index.html")

# ==============================
# START EXAM
# ==============================

@app.route("/start_exam", methods=["POST"])
def start_exam():
    data = request.json
    student_id = data.get("student_id")

    start_proctoring(student_id)

    return jsonify({"status": "exam_started"})

# ==============================
# STOP EXAM
# ==============================

@app.route("/stop_exam", methods=["POST"])
def stop_exam():
    stop_proctoring()
    return jsonify({"status": "exam_stopped"})
@app.route("/pause_exam", methods=["POST"])
def pause_exam():
    global exam_paused

    exam_paused = True
    stop_proctoring()

    return jsonify({"status": "exam_paused"})
@app.route("/resume_exam", methods=["POST"])
def resume_exam():
    global exam_paused

    exam_paused = False

    return jsonify({"status": "exam_resumed"})
# ==============================
# LOG VIOLATION
# ==============================

@app.route("/log_violation", methods=["POST"])
def log_violation():
    data = request.json

    student_id = data.get("student_id")
    vtype = data.get("type")
    reason = data.get("reason")
    timestamp = datetime.now().strftime("%H:%M:%S")

    with open(LOG_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([student_id, vtype, reason, timestamp])

    return jsonify({"status": "logged"})

# ==============================
# GET LATEST VIOLATION
# ==============================

@app.route("/latest_violation")
def latest_violation():
    try:
        with open(LOG_FILE, "r") as f:
            rows = list(csv.reader(f))

            if len(rows) <= 1:
                return jsonify({"exists": False})

            last = rows[-1]

            return jsonify({
                "exists": True,
                "student_id": last[0],
                "type": last[1],
                "reason": last[2],
                "timestamp": last[3]
            })
    except:
        return jsonify({"exists": False})

# ==============================
# SUBMIT EXAM RESULT
# ==============================

@app.route("/submit_exam", methods=["POST"])
def submit_exam():
    data = request.json

    name = data.get("name")
    roll_no = data.get("roll_no")
    percentage = data.get("percentage")
    correct = data.get("correct")
    wrong = data.get("wrong")
    skipped = data.get("skipped")
    time_taken = data.get("time_taken")

    login_time = datetime.now().strftime("%H:%M:%S")

    with open(RESULTS_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
        name,
        roll_no,
        percentage,
        correct,
        wrong,
        skipped,
        time_taken,
        login_time,
        "PENDING"
])

    return jsonify({"status": "result_saved"})
# ==============================
# ADMIN: GET ALL STUDENTS
# ==============================

@app.route("/api/admin/students")
def get_students():
    students = []

    # Read all violations first
    violation_map = {}

    try:
        with open("violation_log.csv", "r") as vf:
            reader = csv.DictReader(vf)
            for row in reader:
                sid = row["student_id"]
                violation_map[sid] = violation_map.get(sid, 0) + 1
    except:
        pass

    try:
        with open(RESULTS_FILE, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sid = row["name"]
                total_violations = violation_map.get(sid, 0)

                cheating_percentage = min(total_violations * 5, 100)

                students.append({
                    "student_id": sid,
                    "score": row["score_percentage"],
                    "violations": total_violations,
                    "percentage": cheating_percentage
                })
    except:
        pass

    return jsonify(students)


# ==============================
# ADMIN: GET SINGLE STUDENT REPORT
# ==============================

@app.route("/api/admin/student/<student_id>")
def get_student_report(student_id):

    import csv

    result_data = None
    total_violations = 0
    tab_switch = 0
    face = 0
    gaze = 0
    audio = 0
    # READ RESULTS FILE
    with open("results.csv", "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["name"] == student_id:
                result_data = row
                break

    # READ VIOLATION FILE
    with open("violation_log.csv", "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["student_id"] == student_id:
                total_violations += 1

                if row["type"] == "tab_switch":
                    tab_switch += 1

                elif row["type"] == "face":
                    face += 1

                elif row["type"] == "gaze":
                    gaze += 1
                elif row["type"] == "audio":
                    audio += 1
    # CHEATING CALCULATION
    percentage = min(total_violations * 5, 100)

    if percentage > 60:
        risk = "HIGH"
    elif percentage > 30:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    return jsonify({
        "student_id": student_id,
        "score": result_data["score_percentage"] if result_data else 0,
        "correct": result_data["correct"] if result_data else 0,
        "wrong": result_data["wrong"] if result_data else 0,
        "skipped": result_data["skipped"] if result_data else 0,
        "time": result_data["time_taken_seconds"] if result_data else 0,
        "violations": total_violations,
        "percentage": percentage,
        "risk": risk,
        "tab_switch": tab_switch,
        "face": face,
        "gaze": gaze,
        "audio": audio
    })
@app.route("/admin")
def admin_page():
    return render_template("admin.html")
@app.route("/result")
def result_page():
    return render_template("result.html")
@app.route("/api/student/result/<name>/<roll>")
def get_student_result(name, roll):

    import csv

    result_data = None
    total_violations = 0

    tab_switch = 0
    face = 0
    gaze = 0
    audio = 0

    # READ RESULTS FILE
    with open("results.csv","r") as f:
        reader = csv.DictReader(f)

        for row in reader:
            if row["name"] == name and row["roll_no"] == roll:
                result_data = row
                break

    if not result_data:
        return jsonify({"status":"NOT_FOUND"})

    # READ VIOLATIONS
    with open("violation_log.csv","r") as f:
        reader = csv.DictReader(f)

        for row in reader:

            if row["student_id"] == name:

                total_violations += 1

                if row["type"] == "tab_switch":
                    tab_switch += 1

                elif row["type"] == "face":
                    face += 1

                elif row["type"] == "gaze":
                    gaze += 1

                elif row["type"] == "audio":
                    audio += 1


    cheating_percentage = min(total_violations * 5, 100)

    if cheating_percentage > 60:
        risk = "HIGH"
    elif cheating_percentage > 30:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    return jsonify({

        "status":"FOUND",

        "score": result_data["score_percentage"],
        "correct": result_data["correct"],
        "wrong": result_data["wrong"],
        "skipped": result_data["skipped"],

        "violations": total_violations,
        "cheating": cheating_percentage,
        "risk": risk,

        "result": result_data["admin_result"]

    })
@app.route("/api/admin/set_result", methods=["POST"])
def set_result():

    data = request.json
    student = data.get("student")
    result = data.get("result")

    rows=[]

    with open("results.csv","r") as f:
        reader = csv.DictReader(f)

        for row in reader:

            if row["name"] == student:
                row["admin_result"] = result

            rows.append(row)

    with open("results.csv","w",newline="") as f:

        fieldnames = [
        "name",
        "roll_no",
        "score_percentage",
        "correct",
        "wrong",
        "skipped",
        "time_taken_seconds",
        "login_time",
        "admin_result"
        ]

        writer = csv.DictWriter(f,fieldnames=fieldnames)

        writer.writeheader()
        writer.writerows(rows)

    return jsonify({"status":"updated"})
# ==============================
# RUN
# ==============================
if __name__ == "__main__":
    app.run(debug=True)
