# 🎓 Smart Campus — Exam Hall & Seat Allocation System

A web-based examination management system built for the **Software Engineering** course. **Smart Campus** automates the process of assigning students to exam halls and seat numbers, replacing error-prone manual distribution with an auditable, conflict-free workflow, while providing students with an instant lookup portal using only their University ID.

---

## 👥 Project Team

| # | Student Name (Arabic) | Student Name (English) | GitHub Profile |
| :-: | :--- | :--- | :--- |
| **1** | **علي فتح الله العطوي** | Ali Fathallah Al-Atawi | `@AliElatawi` |
| **2** | **علي محمد علي طوبار** | Ali Mohamed Ali Tobar | `@username` |
| **3** | **إسلام حامد النحراوي** | Eslam Hamed Elnehrawy | `@eslamelnehrawy` |
| **4** | **مجدي مفرح القمري** | Magdy Mofreh |
                         |`@Magdy-6RT|
| **5** | **محمد المعداوي** | Mohamed Al-Maadawy | `@username` |
| **6** | *(Add 6th Member Name)* | *(Add English Name)* | `@username` |

> **Note for Team Members:** Please edit this table directly on GitHub to replace `@username` with your actual GitHub handle (and add the 6th member's name) so your commit appears in the repository's **Contributors** list.

---

## 📌 Problem Statement & Overview

Managing exam seating manually across multiple halls and hundreds of students often leads to duplicate seat assignments, capacity overflows, and confusion on exam day. **Smart Campus** solves this by separating administrative preparation from public student access:

* **For Students (Public Access):** No login required. Students simply enter their **University ID** on the home page to view their confirmed exam hall, floor/location, and exact seat number.
* **For Exam Officers / Admins (Authenticated Access):** A secure dashboard to manage students and exam halls (individually or via bulk `.xlsx` Excel imports), generate automated seating drafts, manually adjust seats with full audit logging, and publish a single confirmed allocation batch.

---

## ✨ Key Features

* **⚡ Automated Seat Allocation (`DRAFT` Workflow):** Select available exam halls and automatically distribute registered students across valid seat numbers (`1` to `capacity`) with zero collisions.
* **✅ Controlled Publishing (`CONFIRMED` & `ARCHIVED` States):** Ensures students only see finalized seating arrangements. Confirming a new batch automatically archives the previous active batch within a single atomic database transaction.
* **📊 Bulk Excel Import (`.xlsx`):** Upload spreadsheets to import students or exam halls in bulk using `OpenPyXL`, complete with row-level validation and a summary report of accepted and rejected rows.
* **🔄 Manual Seat Reassignment & Audit Trail:** Move a student to another hall or seat when needed. Every manual modification is permanently recorded in an **Audit Log** (tracking the admin, old/new hall, old/new seat, and timestamp).
* **🔒 Security & Data Integrity Built-In:**
  * Password hashing via `Werkzeug` (`generate_password_hash`).
  * Session protection (`HttpOnly`, `SameSite=Lax`) and custom CSRF token verification on all `POST` requests.
  * Parameterized SQL queries to prevent SQL Injection.
  * Strict SQLite constraints (`UNIQUE`, `CHECK`, and `FOREIGN KEY` enforcement) preventing duplicate seats or over-capacity assignments.

---

## 🛠️ Tech Stack & Architecture

The application follows a clean **Layered / MVC-like Architecture**:

* **Backend:** Python 3, Flask (`app.py`)
* **Database:** SQLite (`campus.db` initialized via `schema.sql`)
* **Frontend:** HTML5, CSS3, Jinja2 Templates (`templates/`)
* **File Processing:** OpenPyXL (`.xlsx` parsing & validation)

---

## 📂 Project Structure

```text
smart-campus/
├── app.py                              # Main Flask application, routes, auth, and allocation logic
├── schema.sql                          # Relational database schema, constraints, and indexes
├── campus.db                           # SQLite database file (auto-generated on first run)
├── SOFTWARE_ENGINEERING_DOC.md         # Full SE documentation (FR/NFR, UML diagrams, Oral Q&A)
├── templates/                          # Jinja2 HTML views (Student lookup, Admin dashboard, Halls, Students, Audit)
└── README.md                           # Project overview & setup guide
```

---

## 🚀 Getting Started (Local Setup)

### 1. Prerequisites
Make sure you have **Python 3.8+** installed on your machine.

### 2. Clone the Repository
```bash
git clone https://github.com/alitobar/Smart-Campus.git
cd Smart-Campus
```

### 3. Create a Virtual Environment & Install Dependencies
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate

pip install flask openpyxl werkzeug
```

### 4. Run the Application
```bash
python app.py
```
Once running, open your browser and navigate to:
* **Student Lookup Portal:** `http://127.0.0.1:5000/`
* **Admin Login Portal:** `http://127.0.0.1:5000/login`

---

## 📖 Documentation

For detailed Software Engineering artifacts—including **Functional & Non-Functional Requirements**, **Use Case**, **ER/Class**, **State**, and **Sequence Diagrams**—please refer to [`SOFTWARE_ENGINEERING_DOC.md`](./SOFTWARE_ENGINEERING_DOC.md).
