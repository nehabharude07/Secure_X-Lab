# 🛡️ SecureX Lab — Cyber Defence Learning Playground

A cloud-ready web application where students learn cybersecurity through **practical, interactive labs** instead of theory alone — built with **Python Flask**.

> Instead of attacking real systems, students practice in **safe simulations**: spotting phishing emails, configuring firewalls, reading network logs, analyzing malware indicators, and running incident-response drills.

---

## 1. Features

| Module | Description |
|---|---|
| Landing page | Hero, about, features, learning paths preview, why-us |
| Authentication | Register, login, logout, forgot password, 3 roles (Student / Instructor / Admin) |
| Student dashboard | Enrolled courses, progress %, badges, certificates, recent quiz activity |
| Learning paths | Beginner → Intermediate → Advanced tracks (14 working courses across all 12 paths) |
| Course module | Video (real embedded YouTube lesson) → notes → lab → quiz → completion |
| **8 interactive labs** | Password Strength Analyzer, Phishing Detection, Firewall Rule Builder, Network Traffic Analysis, Malware Detection, Incident Response Simulation, Auth Log Analysis, Secure Coding Challenge |
| Quiz module | 20-question bank per course; each attempt randomly serves 10 in a new order, with instant scoring & explanations |
| Progress tracking | Courses, labs, quizzes, badges in one view |
| Certificates | Auto-generated, printable, unique certificate ID |
| Instructor panel | Create courses, view students |
| Admin panel | Manage users/roles, platform stats |
| Leaderboard | Points & XP ranking |
| Discussion forum | Post questions, reply to classmates |
| AI Assistant | Rule-based chat widget (bottom-right) — hints & explanations, runs entirely on the Flask server, no external API key needed |

---

## 2. Tech Stack

- **Backend:** Python 3 + Flask
- **Database:** SQLite (via Python's built-in `sqlite3` — no extra DB server needed)
- **Frontend:** Jinja2 templates + hand-written HTML/CSS/JS (no framework build step)
- **Auth:** Session-based login, passwords hashed with Werkzeug's `generate_password_hash`
- **Styling:** Custom "Signal Room" dark theme (see `static/css/style.css`)

> The original project brief suggested React + MongoDB Atlas + JWT. This build uses **Flask + SQLite + server-rendered templates** instead, so the whole app runs with a single `pip install` and no external cloud services, database server, or API keys — ideal for a college project demo or local grading. The architecture is modular, so swapping in MongoDB/JWT/React later is straightforward (see `Notes for scaling` below).

---

## 3. Project Structure

```
securex_lab/
├── app.py                  # All Flask routes (14 feature areas)
├── db.py                   # SQLite connection helper
├── schema.sql              # Full database schema (13 tables)
├── seed.py                 # Creates + fills the database with sample data
├── requirements.txt
├── .gitignore
├── LICENSE
├── README.md
├── dataset/                 # <-- ADD YOUR DATASETS HERE (see Section 5)
│   ├── phishing_emails.csv
│   └── network_logs.csv
├── instance/                # Auto-created on first run; holds securex.db (gitignored)
├── static/
│   ├── css/style.css
│   └── js/assistant.js
├── templates/
│   ├── base.html
│   ├── index.html, login.html, register.html, ...
│   └── labs/                # One template per interactive lab
└── docs/
    ├── architecture_diagram.svg
    └── SecureX_Lab_Project_Report.docx
```

---

## 4. Getting Started

```bash
# 1. Clone / unzip the project, then enter the folder
cd securex_lab

# 2. Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Initialize the database (creates instance/securex.db and loads sample data)
python seed.py

# 5. Run the app
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

### Demo logins (created by `seed.py`)

| Role | Email | Password |
|---|---|---|
| Student | student@securexlab.com | Passw0rd! |
| Instructor | instructor@securexlab.com | Passw0rd! |
| Admin | admin@securexlab.com | Passw0rd! |

To start fresh at any time, just re-run `python seed.py` — it drops and recreates every table.

---

## 5. Adding a notes link or changing a video (no code needed)

As an **instructor or admin**, go to **Instructor Panel → Edit** next to any course. You can update:
- **Video URL** (must be `https://www.youtube.com/embed/VIDEO_ID` format)
- **Notes** text (paste any link directly inside this text and it becomes clickable automatically)
- **Notes link** - a dedicated URL (PDF, Google Doc, Notion page, etc.) that shows as a "📄 View full notes" button under "2. Read notes" on the course page

If you'd rather edit the seed data directly in code, open **`seed.py`** and find the `courses` list - each course is a tuple `(path, title, description, video_url, notes, notes_url)`. Edit the 4th value for video, 5th for notes text, 6th for the notes link, then re-run `python seed.py`.

## 6. Dataset — where to add it

Two starter datasets already ship in **`/dataset`** and power two of the labs:

- **`dataset/phishing_emails.csv`** → loaded into the `phishing_samples` table → powers the **Phishing Detection Challenge** lab. Columns: `sender, subject, body, is_phishing, red_flags`.
- **`dataset/network_logs.csv`** → loaded into the `network_logs` table → powers the **Network Traffic Analysis** lab. Columns: `timestamp, src_ip, dst_ip, port, protocol, bytes, is_suspicious`.

**To add your own or a larger public dataset (e.g. a Kaggle phishing-URL dataset, a CICIDS network-intrusion dataset, a malware-hash dataset):**

1. Drop the `.csv` file into the **`/dataset`** folder.
2. Open **`seed.py`** and find the section headed:
   ```python
   # 7. Load datasets from /dataset (CSV) into the database
   ```
   Copy one of the existing loader blocks (e.g. the `phishing_csv` block), point it at your new file, and match the column names to a table in `schema.sql` (or add a new `CREATE TABLE` for it).
3. Re-run `python seed.py` to reload the database with your new data.
4. If you added a brand-new table, add a matching Flask route in `app.py` (copy the pattern used by `lab_phishing()` or `lab_network_traffic()`) and a template in `templates/labs/`.

This keeps all sample/lab data in one predictable place instead of scattering hard-coded values across the codebase.

---

## 7. Architecture

See **`docs/architecture_diagram.svg`** for the full system diagram (also embedded in the project report). In short:

```
Browser (Jinja2-rendered HTML/CSS/JS)
        │  HTTP (session cookie)
        ▼
Flask App (app.py) ── routes for auth, dashboard, labs, quizzes, forum, AI assistant
        │
        ▼
db.py (sqlite3 helper)
        │
        ▼
SQLite database (instance/securex.db) ← seeded from schema.sql + /dataset CSVs
```

---

## 8. Deploying this app

This app is a classic Flask + SQLite server: it needs to run as a normal, **always-on process with a writable filesystem** - not a stateless serverless function. That distinction matters a lot for where you deploy it.

### ✅ Recommended: Render (or Railway) - free, and just works
1. Push this project to a GitHub repo.
2. On [render.com](https://render.com), create a **New Web Service** from that repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Deploy. On first request, the app auto-creates and seeds the database (same as running locally) - no extra steps needed.

Railway works the same way (it also auto-detects the `Procfile` / `gunicorn app:app`).

### ⚠️ Vercel - technically possible, but not recommended
Vercel runs Python as **stateless serverless functions**: the filesystem is read-only except `/tmp`, and `/tmp` is wiped on every "cold start". A `vercel.json` + `api/index.py` are included in this project so it *will* run there (it points the database to `/tmp`), but:
- Every cold start = a fresh, empty database. Accounts, progress, and certificates made earlier will disappear.
- Two visitors can even land on two different instances with two different databases at the same time.

This is fine only for a quick UI demo/click-through, not for a real submission where data needs to persist. If you want it to work properly on Vercel, the database needs to move to a real hosted database (e.g. a free Postgres on Supabase/Neon) instead of SQLite - that's a bigger change than a config tweak, so Render/Railway is the much easier path for this project as-is.

---

## 9. Notes for scaling to production

- Swap `sqlite3` for `SQLAlchemy` + PostgreSQL/MongoDB Atlas for concurrent multi-user load.
- Replace session-based auth with JWT if you split the frontend into a separate React app.
- Move the AI Assistant from rule-based keyword matching to a real LLM API call if richer responses are needed.
- Add file storage (S3 / Cloudinary) for real instructor-uploaded videos and PDFs.
- Put `app.secret_key` in an environment variable in production (`.env`, never commit it — see `.gitignore`).

---

## 10. License

Released under the [MIT License](LICENSE) — free to use, modify, and submit as a academic project.