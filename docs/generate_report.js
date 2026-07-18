const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  ImageRun, PageBreak, TableOfContents, Header, Footer, PageNumber,
  LevelFormat, NumberingType, ExternalHyperlink
} = require("docx");

const ACCENT = "1F8A63";      // dark teal accent used in headings
const DARK = "111827";
const GREY = "6B7280";
const LIGHT_BG = "F2F7F5";

function h1(text) {
  return new Paragraph({ text, heading: HeadingLevel.HEADING_1, spacing: { before: 300, after: 160 } });
}
function h2(text) {
  return new Paragraph({ text, heading: HeadingLevel.HEADING_2, spacing: { before: 220, after: 120 } });
}
function body(text, opts = {}) {
  return new Paragraph({
    spacing: { after: 140, line: 300 },
    children: [new TextRun({ text, size: 22, color: DARK, ...opts })],
  });
}
function bullet(text) {
  return new Paragraph({
    numbering: { reference: "bullet-list", level: 0 },
    spacing: { after: 60 },
    children: [new TextRun({ text, size: 22, color: DARK })],
  });
}
function pageBreak() {
  return new Paragraph({ children: [new PageBreak()] });
}
function caption(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 200 },
    children: [new TextRun({ text, italics: true, size: 18, color: GREY })],
  });
}

function makeTable(headerRow, rows, colWidths) {
  const totalWidth = 9000;
  const widths = colWidths || headerRow.map(() => totalWidth / headerRow.length);
  const headerCells = headerRow.map((text, i) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA },
    shading: { type: ShadingType.CLEAR, fill: ACCENT },
    children: [new Paragraph({ children: [new TextRun({ text, bold: true, color: "FFFFFF", size: 20 })] })],
  }));
  const bodyRows = rows.map(r => new TableRow({
    children: r.map((text, i) => new TableCell({
      width: { size: widths[i], type: WidthType.DXA },
      children: [new Paragraph({ children: [new TextRun({ text: String(text), size: 20, color: DARK })] })],
    })),
  }));
  return new Table({
    width: { size: totalWidth, type: WidthType.DXA },
    columnWidths: widths,
    rows: [new TableRow({ children: headerCells, tableHeader: true }), ...bodyRows],
  });
}

const diagramBuffer = fs.readFileSync(__dirname + "/architecture_diagram.png");

const doc = new Document({
  numbering: {
    config: [{
      reference: "bullet-list",
      levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 260 } } } }],
    }],
  },
  styles: {
    default: {
      heading1: { run: { size: 32, bold: true, color: ACCENT, font: "Calibri" }, paragraph: { spacing: { before: 300, after: 160 } } },
      heading2: { run: { size: 26, bold: true, color: DARK, font: "Calibri" }, paragraph: { spacing: { before: 200, after: 100 } } },
    },
  },
  sections: [
    // ------------------------------------------------------------------
    // COVER PAGE
    // ------------------------------------------------------------------
    {
      properties: { page: { size: { width: 12240, height: 15840 } } },
      children: [
        new Paragraph({ spacing: { before: 1600 }, alignment: AlignmentType.CENTER,
          children: [new TextRun({ text: "SecureX Lab", bold: true, size: 64, color: ACCENT })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 200, after: 400 },
          children: [new TextRun({ text: "Cyber Defence Learning Playground", size: 32, color: DARK })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 100 },
          children: [new TextRun({ text: "A Flask-based Interactive Cybersecurity Training Platform", italics: true, size: 24, color: GREY })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 800 },
          children: [new TextRun({ text: "B.Tech Final Year Project Report", size: 24, bold: true, color: DARK })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 600 },
          children: [new TextRun({ text: "Submitted by: [Student Name]", size: 22, color: DARK })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 },
          children: [new TextRun({ text: "Roll No: [Roll Number]", size: 22, color: DARK })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 },
          children: [new TextRun({ text: "Department of Computer Science & Engineering", size: 22, color: DARK })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 400 },
          children: [new TextRun({ text: "[College / University Name]", size: 22, color: DARK })] }),
        new Paragraph({ alignment: AlignmentType.CENTER,
          children: [new TextRun({ text: "Academic Year 2025 – 2026", size: 20, color: GREY })] }),
      ],
    },

    // ------------------------------------------------------------------
    // TABLE OF CONTENTS
    // ------------------------------------------------------------------
    {
      properties: {},
      headers: { default: new Header({ children: [new Paragraph({ children: [new TextRun({ text: "SecureX Lab — Project Report", size: 16, color: GREY })] })] }) },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: GREY })] })] }) },
      children: [
        h1("Table of Contents"),
        body("1. Introduction"),
        body("2. Problem Statement"),
        body("3. Objectives"),
        body("4. Scope of the Project"),
        body("5. System Architecture"),
        body("6. Module-wise Description"),
        body("7. Database Design"),
        body("8. Technology Stack"),
        body("9. Dataset Used"),
        body("10. User Roles & Permissions"),
        body("11. Implementation Highlights"),
        body("12. Testing"),
        body("13. Future Scope"),
        body("14. Conclusion"),
        body("15. References"),
        pageBreak(),

        // ------------------------------------------------------------
        h1("1. Introduction"),
        body("Cybersecurity education has traditionally leaned heavily on theory: textbooks, slide decks, and multiple-choice quizzes that test recall rather than practical skill. SecureX Lab was built to close that gap. It is a cloud-ready web application where students learn cyber defence by doing — inspecting suspicious emails, writing firewall rules, reading network logs, and walking through incident-response playbooks — all inside safe, guided simulations rather than on real, potentially fragile infrastructure."),
        body("The platform is aimed at undergraduate students, bootcamp learners, and institutions that want a hands-on cybersecurity lab environment without the overhead of provisioning real vulnerable machines. It combines a structured curriculum (learning paths → courses → labs → quizzes) with gamified progress tracking (points, XP, badges, certificates, and a leaderboard) to keep learners engaged."),
        body("This report documents the design, architecture, database schema, feature set, and implementation of SecureX Lab, built using Python Flask, SQLite, and server-rendered HTML/CSS/JavaScript."),

        h1("2. Problem Statement"),
        body("Most academic cybersecurity courses are theory-heavy: students memorise the CIA triad, OWASP Top 10, or firewall concepts without ever configuring a rule, spotting a real phishing indicator, or reading an actual traffic log. This creates a gap between what students can recite and what they can actually do when faced with a live decision under time pressure."),
        body("At the same time, giving students access to genuinely vulnerable systems for offensive practice raises ethical and safety concerns, especially in a shared academic environment. SecureX Lab addresses both problems by offering realistic, safe simulations that train defensive skill, judgement, and pattern recognition — without ever touching real infrastructure or teaching offensive exploitation."),

        h1("3. Objectives"),
        bullet("Provide a structured, self-paced curriculum from beginner to advanced cybersecurity topics."),
        bullet("Replace passive reading with interactive, scored simulations for core defensive skills."),
        bullet("Track individual progress: courses completed, lab scores, quiz results, badges, and certificates."),
        bullet("Support three distinct roles — Student, Instructor, and Admin — with appropriate permissions."),
        bullet("Keep the learning experience engaging through XP, points, and a leaderboard."),
        bullet("Build the entire system so it can be run locally with a single command, with no external paid services required."),

        h1("4. Scope of the Project"),
        body("The current implementation covers the full learner journey described in the project brief: landing page, authentication with three roles, a student dashboard, learning paths grouped by difficulty, a course module (video → notes → lab → quiz → completion), fourteen courses (every learning path now has at least one working course), eight interactive cyber-defence labs, a randomized 20-question-per-topic quiz engine, progress tracking, auto-generated certificates, instructor and admin panels, a leaderboard, a discussion forum, and a lightweight rule-based AI assistant widget."),
        body("Out of scope for this iteration: real video hosting/streaming, payment/subscription handling, mobile native apps, and integration with real production security tools (SIEM, EDR, etc.) — the labs are educational simulations, not live security tooling."),

        pageBreak(),

        // ------------------------------------------------------------
        h1("5. System Architecture"),
        body("SecureX Lab follows a classic three-tier, server-rendered architecture: a browser client, a Flask application layer handling routing, business logic, and session-based authentication, and a SQLite data layer. This keeps the stack simple to run, grade, and extend, while remaining modular enough to later swap SQLite for PostgreSQL/MongoDB or add a JWT-secured API for a separate frontend."),
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { before: 200, after: 80 },
          children: [new ImageRun({ data: diagramBuffer, transformation: { width: 560, height: 403 }, type: "png" })],
        }),
        caption("Figure 5.1 — SecureX Lab system architecture: client, application, and data layers."),
        h2("5.1 Client Layer"),
        body("Server-rendered Jinja2 templates styled with a custom dark 'Signal Room' theme, plus small vanilla-JS modules for live interactions (e.g. the live password-strength meter and the AI assistant chat widget)."),
        h2("5.2 Application Layer"),
        body("A single Flask application (app.py) exposes route groups for authentication, the dashboard, learning paths and courses, the eight interactive labs, quizzes, progress tracking, certificates, instructor/admin panels, the leaderboard, the forum, and the AI assistant API. Role-based access is enforced with lightweight @login_required and @role_required decorators."),
        h2("5.3 Data Layer"),
        body("A single SQLite database (instance/securex.db) with thirteen tables, created from schema.sql and populated by seed.py, which also loads the two starter CSV datasets used by the Phishing Detection and Network Traffic Analysis labs."),

        h1("6. Module-wise Description"),
        h2("6.1 Landing Page"),
        body("Introduces the platform with a hero section, an about/features overview, a preview of learning paths, a 'why choose us' section, and login/register/contact entry points."),
        h2("6.2 Authentication"),
        body("Register, login, logout, and forgot-password flows, with passwords hashed using Werkzeug's PBKDF2-based generate_password_hash. Three roles are supported: Student, Instructor, and Admin."),
        h2("6.3 Student Dashboard"),
        body("Shows a welcome message, enrolled courses with progress bars, badges, certificates, and the five most recent quiz attempts, alongside aggregate points and XP."),
        h2("6.4 Learning Paths"),
        body("Twelve learning paths grouped into Beginner, Intermediate, and Advanced tiers, matching the original project brief (Cybersecurity Basics, Linux Basics, Networking Fundamentals, Password Security, Web Security, Network Security, Email Security, Firewall Basics, Incident Response, Digital Forensics, Malware Analysis, and Threat Hunting)."),
        h2("6.5 Course Module"),
        body("Each course follows the lesson → video → notes → lab → quiz → completion flow. Completing a course auto-generates a downloadable/printable certificate and awards points and XP."),
        h2("6.6 Interactive Cyber Defence Labs"),
        body("The heart of the platform. Eight labs are implemented, each scored server-side and logged to the lab_attempts table:"),
        bullet("Password Strength Analyzer — live strength scoring (Weak/Medium/Strong) with actionable feedback."),
        bullet("Phishing Detection Challenge — ten realistic email samples to classify as phishing or legitimate, with red-flag explanations."),
        bullet("Firewall Rule Builder — learners define allowed ports and an external-blocking policy, then see which simulated traffic would have been blocked or allowed."),
        bullet("Network Traffic Analysis — learners flag suspicious connections in a simulated log drawn from network_logs.csv."),
        bullet("Malware Detection Exercise — learners inspect file metadata (name, size, signature status) to flag malicious files."),
        bullet("Incident Response Simulation — learners rank the five IR lifecycle stages (Identify, Contain, Eradicate, Recover, Lessons Learned) in the correct order for a server-compromise scenario."),
        bullet("Authentication Log Analysis — learners spot brute-force patterns in a simulated login log."),
        bullet("Secure Coding Challenge — learners identify vulnerable vs. safe code snippets (SQL injection, hard-coded secrets, command injection, XSS)."),

        h2("6.7 Quiz Module"),
        body("Each course has an associated quiz backed by a pool of 20 multiple-choice questions. Every attempt randomly draws 10 of those 20 questions in a fresh order, so retaking a quiz feels different each time and reduces answer memorisation. Results include instant scoring, per-question feedback, and explanations, stored in the quiz_attempts table and contributing to the student's points and XP."),
        h2("6.8 Progress Tracking"),
        body("A dedicated Progress page aggregates course completion, lab scores, quiz history, and badges into one view."),
        h2("6.9 Certificates"),
        body("Automatically generated on course completion with a unique certificate ID, student name, course name, and completion date; certificates are viewable and printable/exportable as PDF from the browser."),
        h2("6.10 Instructor Panel"),
        body("Instructors can create new courses (title, description, video URL, notes) against a chosen learning path and view the list of enrolled students with their points and XP."),
        h2("6.11 Admin Panel"),
        body("Admins see platform-wide statistics (total users, students, instructors, courses) and can change any user's role."),
        h2("6.12 Leaderboard & Achievements"),
        body("Ranks students by points earned from completed courses, labs, and quizzes, encouraging friendly competition and continued engagement."),
        h2("6.13 Discussion Forum"),
        body("A simple Q&A forum where students can post questions and reply to each other's threads."),
        h2("6.14 AI Assistant"),
        body("A lightweight, rule-based chat widget (bottom-right of every page) that explains core concepts and gives hints for the labs. It runs entirely inside the Flask backend via a keyword-matching /api/assistant endpoint, so no external AI API key is required for the assistant to function."),

        pageBreak(),

        // ------------------------------------------------------------
        h1("7. Database Design"),
        body("The schema (schema.sql) defines thirteen tables. The core entity-relationships are: a user has many enrollments, lab_attempts, quiz_attempts, certificates, and badges; a learning_path has many courses; a course has many labs and one quiz; a quiz has many questions."),
        makeTable(
          ["Table", "Purpose"],
          [
            ["users", "Student / Instructor / Admin accounts, roles, points, XP"],
            ["learning_paths", "Beginner / Intermediate / Advanced tracks"],
            ["courses", "Video, notes, and metadata per course"],
            ["enrollments", "Per-user course progress and completion status"],
            ["labs", "Interactive lab metadata linked to a course"],
            ["lab_attempts", "Score per user per lab attempt"],
            ["quizzes / questions", "MCQ quiz definitions per course"],
            ["quiz_attempts", "Score history per user per quiz"],
            ["certificates", "Auto-generated certificate records"],
            ["badges", "Achievement badges earned by a user"],
            ["forum_posts / forum_replies", "Discussion forum content"],
            ["phishing_samples", "Dataset backing the Phishing Detection lab"],
            ["network_logs", "Dataset backing the Network Traffic Analysis lab"],
          ],
          [2800, 6200]
        ),

        h1("8. Technology Stack"),
        makeTable(
          ["Layer", "Technology"],
          [
            ["Backend", "Python 3, Flask"],
            ["Database", "SQLite (Python's built-in sqlite3 module)"],
            ["Frontend", "Jinja2 templates, hand-written HTML/CSS/JavaScript"],
            ["Authentication", "Flask sessions + Werkzeug password hashing"],
            ["Styling", "Custom CSS design system ('Signal Room' dark theme)"],
            ["Version control", "Git & GitHub"],
          ],
          [3000, 6000]
        ),
        body("Note: the original project brief proposed React, MongoDB Atlas, JWT, and cloud hosting on Vercel/Render. This implementation deliberately uses Flask + SQLite + server-rendered templates so the entire project runs locally with a single 'pip install' and no external services, database server, or paid API keys — well suited to academic submission and grading. The 'Notes for scaling' section of the README explains how to migrate to the React/MongoDB/JWT stack if desired."),

        h1("9. Dataset Used"),
        body("Two CSV datasets ship inside the /dataset folder and are loaded into the database by seed.py:"),
        bullet("phishing_emails.csv — ten labelled email samples (sender, subject, body, is_phishing flag, red flags) powering the Phishing Detection Challenge lab."),
        bullet("network_logs.csv — fifteen simulated connection log entries (timestamp, source/destination IP, port, protocol, byte count, suspicious flag) powering the Network Traffic Analysis lab."),
        body("New or larger public datasets (e.g. a Kaggle phishing-URL dataset or a CICIDS-style intrusion dataset) can be dropped into /dataset and wired into seed.py following the pattern documented in the README's 'Dataset' section — this keeps all sample data centralised instead of hard-coded across the codebase."),

        h1("10. User Roles & Permissions"),
        makeTable(
          ["Role", "Capabilities"],
          [
            ["Student", "Enroll in courses, attempt labs & quizzes, earn badges/certificates, use the forum"],
            ["Instructor", "Everything a student can do, plus create courses and view student progress"],
            ["Admin", "Everything an instructor can do, plus manage user roles and view platform-wide analytics"],
          ],
          [2500, 6500]
        ),

        pageBreak(),

        h1("11. Implementation Highlights"),
        bullet("Password strength scoring runs both live (client-side fetch to /api/password-strength) and on submit, so learners get instant feedback without a page reload."),
        bullet("Every lab's scoring logic lives in app.py so results cannot be manipulated from the browser; only the final score is returned to the template."),
        bullet("Role checks are implemented as reusable decorators (login_required, role_required) rather than repeated per-route checks."),
        bullet("The AI assistant is fully offline/rule-based by design, so the project has zero dependency on external paid APIs to demonstrate the feature."),
        bullet("All datasets are loaded from plain CSV files, making it trivial to swap in a larger real-world dataset for a stronger academic submission."),

        h1("12. Testing"),
        body("Each route was exercised with automated Flask test-client requests covering: public pages (home, learning paths, leaderboard, forum, login, register), authenticated pages (dashboard, progress, course detail) for the demo student account, all eight lab submission flows, the quiz submission flow, the course enroll → complete → certificate-issue flow, the instructor course-creation flow, and the admin role-change flow. All routes returned the expected HTTP 200 status during verification."),

        h1("13. Future Scope"),
        bullet("Add live video hosting and progress checkpoints within videos."),
        bullet("Replace the rule-based AI assistant with a real LLM-backed API for richer, context-aware hints."),
        bullet("Introduce timed, proctored quizzes and anti-cheating measures for formal assessment."),
        bullet("Add team-based labs and classroom/cohort management for instructors."),
        bullet("Expand datasets with real-world, larger-scale phishing and network-intrusion data for more advanced labs."),
        bullet("Migrate to PostgreSQL/MongoDB and containerise with Docker for multi-user cloud deployment."),

        h1("14. Conclusion"),
        body("SecureX Lab demonstrates that a focused, well-scoped Flask application can deliver a genuinely hands-on cybersecurity learning experience without requiring complex infrastructure. By combining a structured curriculum with scored, interactive simulations across the most common defensive skill areas — phishing triage, firewall configuration, log analysis, malware indicators, incident response, and secure coding — the platform gives students practice that goes meaningfully beyond reading slides or answering trivia questions."),
        body("As a B.Tech final-year project, it showcases full-stack web development (routing, authentication, relational schema design, templated UI), applied cybersecurity concepts, and thoughtful product decisions (gamification, role separation, dataset-driven labs) that make it both an educational tool and a solid demonstration of software engineering practice."),

        h1("15. References"),
        bullet("Flask documentation — https://flask.palletsprojects.com/"),
        bullet("Python sqlite3 module documentation — https://docs.python.org/3/library/sqlite3.html"),
        bullet("OWASP Top 10 — https://owasp.org/www-project-top-ten/"),
        bullet("NIST Computer Security Incident Handling Guide (SP 800-61)"),
        bullet("Werkzeug Security utilities documentation — https://werkzeug.palletsprojects.com/"),
      ],
    },
  ],
});

Packer.toBuffer(doc).then((buffer) => {
  fs.writeFileSync(__dirname + "/SecureX_Lab_Project_Report.docx", buffer);
  console.log("Report written.");
});
