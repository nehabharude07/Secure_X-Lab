"""
SecureX Lab - Cyber Defence Learning Playground
Main Flask application.

Run:
    python seed.py     # first time only (creates + fills the database)
    python app.py       # start the dev server -> http://127.0.0.1:5000
"""
import os
import random
import string
import re
from functools import wraps
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

import db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")


# ---------------------------------------------------------------------------
# Jinja filter: turns any http(s) URL typed inside plain text (e.g. a course's
# "notes" field) into a clickable link. This is what powers the "notes link"
# feature - just paste a URL anywhere inside the notes text in seed.py and it
# will automatically render as a clickable link on the course page.
# ---------------------------------------------------------------------------
URL_PATTERN = re.compile(r'(https?://[^\s<]+)')


def linkify(text):
    if not text:
        return text
    return URL_PATTERN.sub(r'<a href="\1" target="_blank" rel="noopener noreferrer">\1</a>', text)


app.jinja_env.filters["linkify"] = linkify


# ---------------------------------------------------------------------------
# Helpers / decorators
# ---------------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                flash("You do not have permission to view that page.", "danger")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)
        return wrapped
    return decorator


def current_user():
    if "user_id" not in session:
        return None
    return db.query("SELECT * FROM users WHERE id = ?", (session["user_id"],), one=True)


@app.context_processor
def inject_user():
    return {"current_user": current_user()}


# ---------------------------------------------------------------------------
# 1. Landing page
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    paths = db.query("SELECT * FROM learning_paths")
    return render_template("index.html", paths=paths)


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        flash("Thanks for reaching out! Our team will get back to you soon.", "success")
        return redirect(url_for("contact"))
    return render_template("contact.html")


# ---------------------------------------------------------------------------
# 2. Authentication
# ---------------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        role = request.form.get("role", "student")
        if role not in ("student", "instructor"):
            role = "student"

        existing = db.query("SELECT id FROM users WHERE email = ?", (email,), one=True)
        if existing:
            flash("An account with that email already exists.", "danger")
            return redirect(url_for("register"))

        db.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name, email, generate_password_hash(password), role),
        )
        flash("Account created! You can now log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        user = db.query("SELECT * FROM users WHERE email = ?", (email,), one=True)
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['name']}!", "success")
            if user["role"] == "admin":
                return redirect(url_for("admin_panel"))
            if user["role"] == "instructor":
                return redirect(url_for("instructor_panel"))
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        flash("If that email exists in our system, a reset link has been sent.", "info")
        return redirect(url_for("login"))
    return render_template("forgot_password.html")


# ---------------------------------------------------------------------------
# 3. Student dashboard
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    uid = session["user_id"]
    enrollments = db.query(
        """SELECT e.*, c.title, c.description FROM enrollments e
           JOIN courses c ON c.id = e.course_id WHERE e.user_id = ?""",
        (uid,),
    )
    completed = [e for e in enrollments if e["completed"]]
    badges = db.query("SELECT * FROM badges WHERE user_id = ?", (uid,))
    certificates = db.query(
        """SELECT cert.*, c.title FROM certificates cert
           JOIN courses c ON c.id = cert.course_id WHERE cert.user_id = ?""",
        (uid,),
    )
    quiz_attempts = db.query(
        """SELECT qa.*, q.title FROM quiz_attempts qa
           JOIN quizzes q ON q.id = qa.quiz_id WHERE qa.user_id = ? ORDER BY qa.taken_at DESC LIMIT 5""",
        (uid,),
    )
    avg_progress = int(sum(e["progress"] for e in enrollments) / len(enrollments)) if enrollments else 0
    return render_template(
        "dashboard.html",
        enrollments=enrollments,
        completed=completed,
        badges=badges,
        certificates=certificates,
        quiz_attempts=quiz_attempts,
        avg_progress=avg_progress,
    )


# ---------------------------------------------------------------------------
# 4. Learning paths & 5. Course module
# ---------------------------------------------------------------------------
@app.route("/learning-paths")
def learning_paths():
    paths = db.query("SELECT * FROM learning_paths")
    grouped = {"Beginner": [], "Intermediate": [], "Advanced": []}
    for p in paths:
        courses = db.query("SELECT * FROM courses WHERE path_id = ?", (p["id"],))
        grouped.setdefault(p["level"], []).append((p, courses))
    return render_template("learning_paths.html", grouped=grouped)


@app.route("/course/<int:course_id>")
def course_detail(course_id):
    course = db.query("SELECT * FROM courses WHERE id = ?", (course_id,), one=True)
    if not course:
        flash("Course not found.", "danger")
        return redirect(url_for("learning_paths"))
    labs = db.query("SELECT * FROM labs WHERE course_id = ?", (course_id,))
    quiz = db.query("SELECT * FROM quizzes WHERE course_id = ?", (course_id,), one=True)
    enrollment = None
    if "user_id" in session:
        enrollment = db.query(
            "SELECT * FROM enrollments WHERE user_id = ? AND course_id = ?",
            (session["user_id"], course_id),
            one=True,
        )
    return render_template("course.html", course=course, labs=labs, quiz=quiz, enrollment=enrollment)


@app.route("/course/<int:course_id>/enroll", methods=["POST"])
@login_required
def enroll(course_id):
    uid = session["user_id"]
    existing = db.query("SELECT id FROM enrollments WHERE user_id = ? AND course_id = ?", (uid, course_id), one=True)
    if not existing:
        db.execute("INSERT INTO enrollments (user_id, course_id, progress) VALUES (?, ?, 0)", (uid, course_id))
        flash("You are now enrolled in this course!", "success")
    return redirect(url_for("course_detail", course_id=course_id))


@app.route("/course/<int:course_id>/complete", methods=["POST"])
@login_required
def complete_course(course_id):
    uid = session["user_id"]
    db.execute(
        "UPDATE enrollments SET progress = 100, completed = 1 WHERE user_id = ? AND course_id = ?",
        (uid, course_id),
    )
    cert_id = "SXL-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    existing_cert = db.query("SELECT id FROM certificates WHERE user_id=? AND course_id=?", (uid, course_id), one=True)
    if not existing_cert:
        db.execute("INSERT INTO certificates (user_id, course_id, cert_id) VALUES (?, ?, ?)", (uid, course_id, cert_id))
    db.execute("UPDATE users SET points = points + 50, xp = xp + 100 WHERE id = ?", (uid,))
    flash("Course completed! Certificate generated.", "success")
    return redirect(url_for("dashboard"))


# ---------------------------------------------------------------------------
# 6. Interactive Cyber Defence Labs
# ---------------------------------------------------------------------------
def analyze_password(pwd):
    score = 0
    feedback = []
    if len(pwd) >= 12:
        score += 2
    elif len(pwd) >= 8:
        score += 1
    else:
        feedback.append("Use at least 8 characters (12+ recommended).")

    if any(c.islower() for c in pwd) and any(c.isupper() for c in pwd):
        score += 1
    else:
        feedback.append("Mix uppercase and lowercase letters.")

    if any(c.isdigit() for c in pwd):
        score += 1
    else:
        feedback.append("Add at least one number.")

    if any(c in string.punctuation for c in pwd):
        score += 1
    else:
        feedback.append("Add at least one special character (!@#$...).")

    common = {"password", "123456", "qwerty", "letmein", "admin", "welcome", "iloveyou"}
    if pwd.lower() in common:
        score = 0
        feedback = ["This is one of the most common passwords in the world - avoid it entirely."]

    if score <= 2:
        strength = "Weak"
    elif score <= 4:
        strength = "Medium"
    else:
        strength = "Strong"
    return strength, score, feedback


@app.route("/lab/password-analyzer", methods=["GET", "POST"])
@login_required
def lab_password_analyzer():
    result = None
    if request.method == "POST":
        pwd = request.form.get("password", "")
        strength, score, feedback = analyze_password(pwd)
        result = {"strength": strength, "score": score, "feedback": feedback}
    return render_template("labs/password_analyzer.html", result=result)


@app.route("/api/password-strength", methods=["POST"])
def api_password_strength():
    pwd = request.json.get("password", "") if request.is_json else ""
    strength, score, feedback = analyze_password(pwd)
    return jsonify({"strength": strength, "score": score, "feedback": feedback})


@app.route("/lab/phishing", methods=["GET", "POST"])
@login_required
def lab_phishing():
    samples = db.query("SELECT * FROM phishing_samples")
    result = None
    if request.method == "POST":
        correct = 0
        details = []
        for s in samples:
            picked = request.form.get(f"email_{s['id']}")
            is_correct = (picked == "phishing") == bool(s["is_phishing"])
            if is_correct:
                correct += 1
            details.append({
                "subject": s["subject"],
                "correct": is_correct,
                "answer": "Phishing" if s["is_phishing"] else "Legitimate",
                "red_flags": s["red_flags"],
            })
        score_pct = int((correct / len(samples)) * 100) if samples else 0
        result = {"correct": correct, "total": len(samples), "pct": score_pct, "details": details}
        lab = db.query("SELECT id FROM labs WHERE type='phishing'", one=True)
        if lab:
            db.execute("INSERT INTO lab_attempts (user_id, lab_id, score) VALUES (?, ?, ?)", (session["user_id"], lab["id"], score_pct))
    return render_template("labs/phishing.html", samples=samples, result=result)


FIREWALL_TRAFFIC = [
    {"src": "203.0.113.55", "dst_port": 4444, "protocol": "TCP", "label": "Unknown reverse shell traffic"},
    {"src": "192.168.1.20", "dst_port": 443, "protocol": "TCP", "label": "Internal HTTPS traffic"},
    {"src": "45.133.1.22", "dst_port": 3389, "protocol": "TCP", "label": "External RDP connection attempt"},
    {"src": "192.168.1.30", "dst_port": 80, "protocol": "TCP", "label": "Internal HTTP request"},
    {"src": "198.51.100.23", "dst_port": 23, "protocol": "TCP", "label": "External Telnet connection"},
]


@app.route("/lab/firewall", methods=["GET", "POST"])
@login_required
def lab_firewall():
    result = None
    if request.method == "POST":
        allowed_ports = set(int(p.strip()) for p in request.form.get("allowed_ports", "").split(",") if p.strip().isdigit())
        block_external = request.form.get("block_external") == "on"
        outcomes = []
        blocked_bad = 0
        allowed_good = 0
        total_bad = 0
        total_good = 0
        for t in FIREWALL_TRAFFIC:
            is_malicious = t["dst_port"] in (4444, 3389, 23) or (block_external and t["src"].startswith(("45.", "203.", "198.")))
            is_external = not t["src"].startswith("192.168.")
            would_block = (t["dst_port"] not in allowed_ports) or (block_external and is_external and t["dst_port"] not in (80, 443))
            blocked = would_block
            correct_action = "Block" if is_malicious else "Allow"
            taken_action = "Block" if blocked else "Allow"
            if is_malicious:
                total_bad += 1
                if blocked:
                    blocked_bad += 1
            else:
                total_good += 1
                if not blocked:
                    allowed_good += 1
            outcomes.append({**t, "correct_action": correct_action, "taken_action": taken_action, "match": correct_action == taken_action})
        score = int(((blocked_bad + allowed_good) / len(FIREWALL_TRAFFIC)) * 100)
        result = {"outcomes": outcomes, "score": score}
        lab = db.query("SELECT id FROM labs WHERE type='firewall'", one=True)
        if lab:
            db.execute("INSERT INTO lab_attempts (user_id, lab_id, score) VALUES (?, ?, ?)", (session["user_id"], lab["id"], score))
    return render_template("labs/firewall.html", traffic=FIREWALL_TRAFFIC, result=result)


@app.route("/lab/network-traffic", methods=["GET", "POST"])
@login_required
def lab_network_traffic():
    logs = db.query("SELECT * FROM network_logs")
    result = None
    if request.method == "POST":
        correct = 0
        for log in logs:
            flagged = request.form.get(f"log_{log['id']}") == "suspicious"
            if flagged == bool(log["is_suspicious"]):
                correct += 1
        score = int((correct / len(logs)) * 100) if logs else 0
        result = {"correct": correct, "total": len(logs), "score": score}
        lab = db.query("SELECT id FROM labs WHERE type='network_traffic'", one=True)
        if lab:
            db.execute("INSERT INTO lab_attempts (user_id, lab_id, score) VALUES (?, ?, ?)", (session["user_id"], lab["id"], score))
    return render_template("labs/network_traffic.html", logs=logs, result=result)


MALWARE_SAMPLES = [
    {"id": 1, "name": "invoice_march.pdf.exe", "size_kb": 812, "signed": False, "malicious": True, "reason": "Double extension disguises an executable as a PDF; unsigned."},
    {"id": 2, "name": "quarterly_report.docx", "size_kb": 240, "signed": True, "malicious": False, "reason": "Normal document type with a valid publisher signature."},
    {"id": 3, "name": "svchost32.tmp", "size_kb": 15, "signed": False, "malicious": True, "reason": "Mimics a system process name but runs from a temp folder, unsigned."},
    {"id": 4, "name": "vacation_photos.zip", "size_kb": 5400, "signed": False, "malicious": False, "reason": "Compressed media archive, expected size, no suspicious naming."},
    {"id": 5, "name": "setup_update_2026.scr", "size_kb": 980, "signed": False, "malicious": True, "reason": ".scr (screensaver) files are a classic malware disguise; unsigned."},
]


@app.route("/lab/malware", methods=["GET", "POST"])
@login_required
def lab_malware():
    result = None
    if request.method == "POST":
        correct = 0
        for s in MALWARE_SAMPLES:
            flagged = request.form.get(f"file_{s['id']}") == "malicious"
            if flagged == s["malicious"]:
                correct += 1
        score = int((correct / len(MALWARE_SAMPLES)) * 100)
        result = {"correct": correct, "total": len(MALWARE_SAMPLES), "score": score}
        lab = db.query("SELECT id FROM labs WHERE type='malware'", one=True)
        if lab:
            db.execute("INSERT INTO lab_attempts (user_id, lab_id, score) VALUES (?, ?, ?)", (session["user_id"], lab["id"], score))
    return render_template("labs/malware.html", samples=MALWARE_SAMPLES, result=result)


IR_CORRECT_ORDER = ["identify", "contain", "eradicate", "recover", "lessons_learned"]
IR_STEPS = {
    "identify": "Identify: Confirm the server is actually compromised (check logs/alerts).",
    "contain": "Contain: Isolate the server from the network to stop the spread.",
    "eradicate": "Eradicate: Remove the malware / attacker access from the system.",
    "recover": "Recover: Restore the server from a clean backup and bring it back online.",
    "lessons_learned": "Lessons Learned: Document the incident and improve defences.",
}


@app.route("/lab/incident-response", methods=["GET", "POST"])
@login_required
def lab_incident_response():
    result = None
    if request.method == "POST":
        order = request.form.getlist("step")
        correct_positions = sum(1 for i, s in enumerate(order) if i < len(IR_CORRECT_ORDER) and s == IR_CORRECT_ORDER[i])
        score = int((correct_positions / len(IR_CORRECT_ORDER)) * 100)
        result = {"order": order, "score": score, "correct_order": IR_CORRECT_ORDER}
        lab = db.query("SELECT id FROM labs WHERE type='incident_response'", one=True)
        if lab:
            db.execute("INSERT INTO lab_attempts (user_id, lab_id, score) VALUES (?, ?, ?)", (session["user_id"], lab["id"], score))
    return render_template("labs/incident_response.html", steps=IR_STEPS, result=result)


AUTH_LOGS = [
    {"id": 1, "user": "jsmith", "ip": "192.168.1.44", "time": "09:01", "status": "Success", "suspicious": False},
    {"id": 2, "user": "admin", "ip": "185.220.101.5", "time": "09:02", "status": "Failed", "suspicious": True},
    {"id": 3, "user": "admin", "ip": "185.220.101.5", "time": "09:02", "status": "Failed", "suspicious": True},
    {"id": 4, "user": "admin", "ip": "185.220.101.5", "time": "09:03", "status": "Failed", "suspicious": True},
    {"id": 5, "user": "admin", "ip": "185.220.101.5", "time": "09:03", "status": "Success", "suspicious": True},
    {"id": 6, "user": "rverma", "ip": "192.168.1.50", "time": "09:10", "status": "Success", "suspicious": False},
    {"id": 7, "user": "asharma", "ip": "192.168.1.51", "time": "09:15", "status": "Success", "suspicious": False},
]


@app.route("/lab/log-analysis", methods=["GET", "POST"])
@login_required
def lab_log_analysis():
    result = None
    if request.method == "POST":
        correct = 0
        for log in AUTH_LOGS:
            flagged = request.form.get(f"row_{log['id']}") == "suspicious"
            if flagged == log["suspicious"]:
                correct += 1
        score = int((correct / len(AUTH_LOGS)) * 100)
        result = {"correct": correct, "total": len(AUTH_LOGS), "score": score}
        lab = db.query("SELECT id FROM labs WHERE type='log_analysis'", one=True)
        if lab:
            db.execute("INSERT INTO lab_attempts (user_id, lab_id, score) VALUES (?, ?, ?)", (session["user_id"], lab["id"], score))
    return render_template("labs/log_analysis.html", logs=AUTH_LOGS, result=result)


CODE_SNIPPETS = [
    {"id": 1, "code": 'query = "SELECT * FROM users WHERE email = \'" + email + "\'"', "vulnerable": True, "issue": "SQL Injection - use parameterized queries instead of string concatenation."},
    {"id": 2, "code": 'cursor.execute("SELECT * FROM users WHERE email = %s", (email,))', "vulnerable": False, "issue": "Safe - uses parameterized query."},
    {"id": 3, "code": "API_KEY = 'sk-live-51Hj29...'  # hardcoded in source", "vulnerable": True, "issue": "Hard-coded secret - use environment variables / secret managers."},
    {"id": 4, "code": "render_template('profile.html', bio=escape(user_bio))", "vulnerable": False, "issue": "Safe - user input is escaped before rendering (prevents XSS)."},
    {"id": 5, "code": "os.system('rm -rf ' + user_supplied_path)", "vulnerable": True, "issue": "Command Injection - never pass raw user input to a shell command."},
]


@app.route("/lab/secure-coding", methods=["GET", "POST"])
@login_required
def lab_secure_coding():
    result = None
    if request.method == "POST":
        correct = 0
        for c in CODE_SNIPPETS:
            flagged = request.form.get(f"code_{c['id']}") == "vulnerable"
            if flagged == c["vulnerable"]:
                correct += 1
        score = int((correct / len(CODE_SNIPPETS)) * 100)
        result = {"correct": correct, "total": len(CODE_SNIPPETS), "score": score}
        lab = db.query("SELECT id FROM labs WHERE type='secure_coding'", one=True)
        if lab:
            db.execute("INSERT INTO lab_attempts (user_id, lab_id, score) VALUES (?, ?, ?)", (session["user_id"], lab["id"], score))
    return render_template("labs/secure_coding.html", snippets=CODE_SNIPPETS, result=result)


# ---------------------------------------------------------------------------
# 7. Quiz module
# ---------------------------------------------------------------------------
@app.route("/quiz/<int:quiz_id>", methods=["GET", "POST"])
@login_required
def quiz(quiz_id):
    quiz_row = db.query("SELECT * FROM quizzes WHERE id = ?", (quiz_id,), one=True)
    result = None

    if request.method == "POST":
        # Only re-grade the exact questions that were shown on this attempt
        qids = [int(x) for x in request.form.getlist("qids")]
        placeholders = ",".join("?" for _ in qids)
        questions = db.query(f"SELECT * FROM questions WHERE id IN ({placeholders})", tuple(qids)) if qids else []
        score = 0
        review = []
        for q in questions:
            picked = request.form.get(f"q_{q['id']}")
            is_correct = picked == q["correct_option"]
            if is_correct:
                score += 1
            review.append({"question": q["question"], "picked": picked, "correct": q["correct_option"], "is_correct": is_correct, "explanation": q["explanation"]})
        db.execute(
            "INSERT INTO quiz_attempts (user_id, quiz_id, score, total) VALUES (?, ?, ?, ?)",
            (session["user_id"], quiz_id, score, len(questions)),
        )
        db.execute("UPDATE users SET points = points + ? , xp = xp + ? WHERE id = ?", (score * 5, score * 10, session["user_id"]))
        result = {"score": score, "total": len(questions), "review": review}
        return render_template("quiz.html", quiz=quiz_row, questions=[], result=result)

    # GET: pull a random subset of QUIZ_LENGTH questions from the full bank,
    # so the quiz feels different (and is harder to memorise) each attempt.
    QUIZ_LENGTH = 10
    all_questions = db.query("SELECT * FROM questions WHERE quiz_id = ?", (quiz_id,))
    pool_size = len(all_questions)
    questions = random.sample(all_questions, k=min(QUIZ_LENGTH, pool_size)) if all_questions else []
    return render_template("quiz.html", quiz=quiz_row, questions=questions, result=result, pool_size=pool_size)


# ---------------------------------------------------------------------------
# 8. Progress tracking / 9. Certificates
# ---------------------------------------------------------------------------
@app.route("/progress")
@login_required
def progress():
    uid = session["user_id"]
    user = current_user()
    enrollments = db.query(
        """SELECT e.*, c.title FROM enrollments e JOIN courses c ON c.id = e.course_id WHERE e.user_id = ?""",
        (uid,),
    )
    lab_attempts = db.query(
        """SELECT la.*, l.title FROM lab_attempts la JOIN labs l ON l.id = la.lab_id
           WHERE la.user_id = ? ORDER BY la.completed_at DESC""",
        (uid,),
    )
    quiz_attempts = db.query(
        """SELECT qa.*, q.title FROM quiz_attempts qa JOIN quizzes q ON q.id = qa.quiz_id
           WHERE qa.user_id = ? ORDER BY qa.taken_at DESC""",
        (uid,),
    )
    badges = db.query("SELECT * FROM badges WHERE user_id = ?", (uid,))
    return render_template("progress.html", user=user, enrollments=enrollments, lab_attempts=lab_attempts, quiz_attempts=quiz_attempts, badges=badges)


@app.route("/certificate/<cert_id>")
@login_required
def certificate(cert_id):
    cert = db.query(
        """SELECT cert.*, c.title as course_title, u.name as student_name FROM certificates cert
           JOIN courses c ON c.id = cert.course_id JOIN users u ON u.id = cert.user_id WHERE cert.cert_id = ?""",
        (cert_id,),
        one=True,
    )
    if not cert:
        flash("Certificate not found.", "danger")
        return redirect(url_for("dashboard"))
    return render_template("certificate.html", cert=cert)


# ---------------------------------------------------------------------------
# 10. Instructor panel
# ---------------------------------------------------------------------------
@app.route("/instructor")
@role_required("instructor", "admin")
def instructor_panel():
    courses = db.query("SELECT * FROM courses")
    students = db.query("SELECT * FROM users WHERE role = 'student'")
    return render_template("instructor.html", courses=courses, students=students)


@app.route("/instructor/course/new", methods=["GET", "POST"])
@role_required("instructor", "admin")
def new_course():
    paths = db.query("SELECT * FROM learning_paths")
    if request.method == "POST":
        db.execute(
            "INSERT INTO courses (path_id, title, description, video_url, notes, notes_url) VALUES (?, ?, ?, ?, ?, ?)",
            (
                request.form["path_id"],
                request.form["title"],
                request.form["description"],
                request.form.get("video_url", ""),
                request.form.get("notes", ""),
                request.form.get("notes_url", ""),
            ),
        )
        flash("Course created successfully.", "success")
        return redirect(url_for("instructor_panel"))
    return render_template("new_course.html", paths=paths)


@app.route("/instructor/course/<int:course_id>/edit", methods=["GET", "POST"])
@role_required("instructor", "admin")
def edit_course(course_id):
    course = db.query("SELECT * FROM courses WHERE id = ?", (course_id,), one=True)
    if not course:
        flash("Course not found.", "danger")
        return redirect(url_for("instructor_panel"))
    paths = db.query("SELECT * FROM learning_paths")
    if request.method == "POST":
        db.execute(
            "UPDATE courses SET path_id=?, title=?, description=?, video_url=?, notes=?, notes_url=? WHERE id=?",
            (
                request.form["path_id"],
                request.form["title"],
                request.form["description"],
                request.form.get("video_url", ""),
                request.form.get("notes", ""),
                request.form.get("notes_url", ""),
                course_id,
            ),
        )
        flash("Course updated successfully.", "success")
        return redirect(url_for("instructor_panel"))
    return render_template("edit_course.html", course=course, paths=paths)


# ---------------------------------------------------------------------------
# 11. Admin panel
# ---------------------------------------------------------------------------
@app.route("/admin")
@role_required("admin")
def admin_panel():
    users = db.query("SELECT * FROM users")
    courses = db.query("SELECT * FROM courses")
    paths = db.query("SELECT * FROM learning_paths")
    stats = {
        "total_users": len(users),
        "total_students": len([u for u in users if u["role"] == "student"]),
        "total_instructors": len([u for u in users if u["role"] == "instructor"]),
        "total_courses": len(courses),
        "total_paths": len(paths),
    }
    return render_template("admin.html", users=users, courses=courses, stats=stats)


@app.route("/admin/user/<int:user_id>/role", methods=["POST"])
@role_required("admin")
def change_role(user_id):
    new_role = request.form.get("role")
    if new_role in ("student", "instructor", "admin"):
        db.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
        flash("User role updated.", "success")
    return redirect(url_for("admin_panel"))


# ---------------------------------------------------------------------------
# 12. Leaderboard
# ---------------------------------------------------------------------------
@app.route("/leaderboard")
def leaderboard():
    top_users = db.query("SELECT name, points, xp FROM users WHERE role='student' ORDER BY points DESC LIMIT 20")
    return render_template("leaderboard.html", top_users=top_users)


# ---------------------------------------------------------------------------
# 13. Discussion forum
# ---------------------------------------------------------------------------
@app.route("/forum")
def forum():
    posts = db.query(
        """SELECT p.*, u.name as author FROM forum_posts p JOIN users u ON u.id = p.user_id
           ORDER BY p.created_at DESC""",
    )
    return render_template("forum.html", posts=posts)


@app.route("/forum/new", methods=["GET", "POST"])
@login_required
def forum_new():
    if request.method == "POST":
        db.execute(
            "INSERT INTO forum_posts (user_id, title, content) VALUES (?, ?, ?)",
            (session["user_id"], request.form["title"], request.form["content"]),
        )
        flash("Your question has been posted.", "success")
        return redirect(url_for("forum"))
    return render_template("forum_new.html")


@app.route("/forum/<int:post_id>", methods=["GET", "POST"])
def forum_post(post_id):
    post = db.query(
        """SELECT p.*, u.name as author FROM forum_posts p JOIN users u ON u.id = p.user_id WHERE p.id = ?""",
        (post_id,),
        one=True,
    )
    replies = db.query(
        """SELECT r.*, u.name as author FROM forum_replies r JOIN users u ON u.id = r.user_id
           WHERE r.post_id = ? ORDER BY r.created_at""",
        (post_id,),
    )
    if request.method == "POST":
        if "user_id" not in session:
            flash("Please log in to reply.", "warning")
            return redirect(url_for("login"))
        db.execute(
            "INSERT INTO forum_replies (post_id, user_id, content) VALUES (?, ?, ?)",
            (post_id, session["user_id"], request.form["content"]),
        )
        return redirect(url_for("forum_post", post_id=post_id))
    return render_template("forum_post.html", post=post, replies=replies)


# ---------------------------------------------------------------------------
# 14. AI Assistant (rule-based chatbot widget - offline, no external API)
# ---------------------------------------------------------------------------
GREETINGS = ("hi", "hello", "hey", "yo", "sup", "namaste")
THANKS = ("thanks", "thank you", "thx", "shukriya")

# Each entry: (list of trigger keywords/phrases, reply). Checked in order,
# first match wins - so put more specific phrases before generic ones.
AI_RESPONSES = [
    (["what is cyber security", "what is cybersecurity", "define cybersecurity", "cybersecurity meaning"],
     "Cybersecurity is the practice of protecting systems, networks, and data from digital attacks - covering confidentiality, integrity, and availability (the 'CIA triad'). It blends prevention (firewalls, secure coding), detection (monitoring, log analysis), and response (incident handling)."),
    (["roadmap", "learning path", "where do i start", "how to start", "getting started", "flow", "career path"],
     "A good roadmap: 1) Cybersecurity Basics + Linux Basics + Networking Fundamentals -> 2) Password Security + Email Security + Firewall Basics -> 3) Web Security + Network Security -> 4) Incident Response, Malware Analysis, Digital Forensics, Threat Hunting. Check the Learning Paths page - it's laid out in that exact Beginner -> Intermediate -> Advanced order!"),
    (["cia triad", "confidentiality integrity availability"],
     "The CIA triad is the foundation of security: Confidentiality (keep data private), Integrity (keep data accurate/unaltered), and Availability (keep systems accessible when needed)."),
    (["phishing", "phish"],
     "Phishing emails often use urgency, spoofed/misspelled domains, and requests for sensitive data. Try the Phishing Detection lab under Email Security!"),
    (["password", "passphrase"],
     "A strong password is 12+ characters, mixes upper/lowercase, numbers and symbols, and is unique per account - a password manager makes this easy. Try the Password Strength Analyzer lab!"),
    (["firewall"],
     "A firewall filters traffic using allow/deny rules, usually with a 'default deny' policy so only explicitly approved traffic gets through. Practice in the Firewall Rule Builder lab."),
    (["malware", "virus", "ransomware", "trojan"],
     "Malware often disguises itself with double extensions, fake system names, or runs unsigned from temp folders. Try the Malware Detection lab under Malware Analysis."),
    (["incident response", "incident", "breach"],
     "The standard incident response order is: Identify -> Contain -> Eradicate -> Recover -> Lessons Learned. Try the Incident Response Simulation lab!"),
    (["network", "networking", "tcp", "ip address", "dns"],
     "Networking is about how devices communicate: IP addresses identify devices, DNS translates names to IPs, and TCP/UDP carry the actual data. Check out 'How Networks Communicate' under Networking Fundamentals."),
    (["linux", "terminal", "command line"],
     "Linux is the operating system behind most servers, so knowing the command line (ls, cd, grep, chmod, sudo) is a core security skill. Try the Linux Command Line Essentials course!"),
    (["forensic", "evidence", "chain of custody"],
     "Digital forensics is about preserving and analyzing evidence after an incident - chain of custody and hashing are key so findings hold up to scrutiny. Check out Introduction to Digital Forensics."),
    (["threat hunt", "hunting"],
     "Threat hunting means proactively searching for attackers that may have evaded your automated defenses, instead of waiting for an alert. Check out Proactive Threat Hunting Basics."),
    (["encrypt", "encryption", "cryptography"],
     "Encryption scrambles data so only someone with the correct key can read it - it protects data both in transit (HTTPS) and at rest (disk/database encryption)."),
    (["vpn"],
     "A VPN creates an encrypted tunnel for your traffic, which is especially useful for protecting data on untrusted networks like public Wi-Fi."),
    (["xss", "cross site scripting"],
     "Cross-Site Scripting (XSS) lets attackers inject malicious scripts into pages viewed by others. The fix: always escape/encode output before rendering it in HTML. See Secure Coding Fundamentals."),
    (["sql injection", "sqli"],
     "SQL Injection happens when user input is concatenated directly into a query. Parameterized queries fix it by separating code from data. Try the Secure Coding Challenge lab!"),
    (["certificate", "cert"],
     "You earn a certificate automatically when you mark a course as complete on its course page - check your Dashboard afterwards!"),
    (["quiz"],
     "Each course quiz draws 10 random questions from a pool of 20, so it's a little different every time you take it. Explanations are shown after you submit."),
    (["lab"],
     "Labs are the hands-on core of SecureX Lab - password analysis, phishing detection, firewall rules, network traffic, malware, incident response, log analysis, and secure coding. Pick any course and look for 'Perform lab(s)'."),
    (["course", "enroll"],
     "Browse all courses under Learning Paths, open one, then click 'Enroll in this course'. Work through the video, notes, lab, and quiz, then mark it complete to earn a certificate!"),
    (["hint"],
     "Take it one clue at a time - look for anything that seems unusual, urgent, or inconsistent with normal behaviour. That's usually the red flag the lab wants you to spot."),
]


def ai_assistant_reply(message: str) -> str:
    message = message.lower().strip()
    if not message:
        return "Ask me anything about cybersecurity - try 'what is cybersecurity' or 'roadmap' to get started!"
    if any(g in message for g in GREETINGS) and len(message) < 20:
        return "Hey! I'm the SecureX assistant. Ask me things like 'what is cybersecurity', 'roadmap', 'phishing', or 'firewall' and I'll explain or point you to the right lab."
    if any(t in message for t in THANKS):
        return "You're welcome! Good luck with the labs. 🛡️"
    for keywords, response in AI_RESPONSES:
        if any(k in message for k in keywords):
            return response
    return ("I can help explain cybersecurity concepts, give hints for labs, or suggest what to study next. "
            "Try asking about: what is cybersecurity, roadmap, phishing, passwords, firewalls, malware, "
            "networking, linux, forensics, threat hunting, encryption, XSS, or SQL injection.")


@app.route("/api/assistant", methods=["POST"])
def api_assistant():
    message = request.json.get("message", "") if request.is_json else ""
    reply = ai_assistant_reply(message)
    return jsonify({"reply": reply})


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


# Auto-create the database on first load if it doesn't exist yet - this runs
# whether the app is started directly (`python app.py`) or imported by a
# production WSGI server (gunicorn, Vercel, etc.), so the DB is never missing.
if not os.path.exists(db.DB_PATH):
    print("No database found - creating one automatically by running seed.py...")
    import seed
    seed.run()


if __name__ == "__main__":
    app.run(debug=True, port=5111)