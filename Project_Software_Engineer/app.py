import os, re, secrets, sqlite3
from datetime import datetime
from functools import wraps

import click
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from openpyxl import load_workbook
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "dev-change-me"),
    DATABASE=os.path.join(app.root_path, "campus.db"),
    ID_LENGTH=int(os.environ.get("ID_LENGTH", 8)),  # fixed length set by the college
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
)


# ---------- database ----------
def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@app.cli.command("init-db")
def init_db():
    with open(os.path.join(app.root_path, "schema.sql")) as f:
        db().executescript(f.read())
    click.echo("Database ready.")


@app.cli.command("create-admin")
@click.argument("username")
@click.password_option()
def create_admin(username, password):
    db().execute("INSERT INTO admin_user(username, password_hash) VALUES(?, ?)",
                 (username, generate_password_hash(password)))
    db().commit()
    click.echo(f"Officer '{username}' created.")


# ---------- security ----------
@app.before_request
def check_csrf():
    if request.method == "POST":
        token = session.get("_csrf")
        if not token or not secrets.compare_digest(token, request.form.get("_csrf", "")):
            abort(400)


@app.context_processor
def inject():
    session.setdefault("_csrf", secrets.token_hex(16))
    return {"csrf": session["_csrf"], "id_len": app.config["ID_LENGTH"]}


def login_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if "admin_id" not in session:
            return redirect(url_for("login"))
        return view(*a, **kw)
    return wrapped


def valid_uid(uid):
    return bool(re.fullmatch(r"[0-9]{%d}" % app.config["ID_LENGTH"], uid or ""))


# ---------- student lookup & login (UC-06, UC-07) ----------
@app.route("/", methods=["GET", "POST"])
def lookup():
    result, searched = None, False
    if request.method == "POST":
        searched = True
        result = db().execute(
            """SELECT h.name AS hall, h.location, a.seat_number AS seat
               FROM seat_assignment a
               JOIN student s USING(student_id) JOIN exam_hall h USING(hall_id)
               JOIN allocation_batch b USING(allocation_id)
               WHERE b.status = 'CONFIRMED' AND s.university_id = ?""",
            (request.form.get("university_id", "").strip(),)).fetchone()
    return render_template("lookup.html", result=result, searched=searched)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db().execute("SELECT * FROM admin_user WHERE username = ?",
                         (request.form.get("username", "").strip(),)).fetchone()
        if u and check_password_hash(u["password_hash"], request.form.get("password", "")):
            session.clear()
            session["admin_id"] = u["admin_id"]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")  # generic on purpose
    return render_template("login.html")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("lookup"))


# ---------- students (UC-03) ----------
def check_student(name, uid):
    if not name or not uid:
        return "Name and university ID are required."
    if not valid_uid(uid):
        return f"University ID must be exactly {app.config['ID_LENGTH']} digits."


@app.route("/students", methods=["GET", "POST"])
@login_required
def students():
    if request.method == "POST":
        name, uid = request.form.get("name", "").strip(), request.form.get("university_id", "").strip()
        err = check_student(name, uid)
        if not err:
            try:
                with db() as c:
                    c.execute("INSERT INTO student(name, university_id) VALUES(?, ?)", (name, uid))
                flash("Student added.", "ok")
            except sqlite3.IntegrityError:
                err = "This university ID already exists."
        if err:
            flash(err, "error")
        return redirect(url_for("students"))
    rows = db().execute("SELECT * FROM student ORDER BY university_id").fetchall()
    return render_template("students.html", students=rows)


@app.post("/students/<int:sid>/update")
@login_required
def update_student(sid):
    name, uid = request.form.get("name", "").strip(), request.form.get("university_id", "").strip()
    err = check_student(name, uid)
    if not err:
        try:
            with db() as c:
                c.execute("UPDATE student SET name=?, university_id=? WHERE student_id=?", (name, uid, sid))
            flash("Student updated.", "ok")
        except sqlite3.IntegrityError:
            err = "This university ID already exists."
    if err:
        flash(err, "error")
    return redirect(url_for("students"))


@app.post("/students/<int:sid>/delete")
@login_required
def delete_student(sid):
    in_confirmed = db().execute(
        """SELECT 1 FROM seat_assignment a JOIN allocation_batch b USING(allocation_id)
           WHERE a.student_id=? AND b.status='CONFIRMED'""", (sid,)).fetchone()
    if in_confirmed:
        flash("This student has a seat in the confirmed allocation. Move or reassign the seat first.", "error")
    else:
        with db() as c:
            c.execute("DELETE FROM student WHERE student_id=?", (sid,))
        flash("Student deleted.", "ok")
    return redirect(url_for("students"))


@app.post("/students/import")
@login_required
def import_students():
    try:
        ws = load_workbook(request.files["file"], read_only=True, data_only=True).active
        rows = list(ws.iter_rows(min_row=2, values_only=True))  # row 1 = header
    except Exception:
        flash("Could not read the file. Upload a valid .xlsx file.", "error")
        return redirect(url_for("students"))
    existing = {r[0] for r in db().execute("SELECT university_id FROM student")}
    good, errors = [], []
    for i, row in enumerate(rows, start=2):
        name, uid = (list(row) + [None, None])[:2]
        if name is None and uid is None:
            continue
        if isinstance(uid, float) and uid.is_integer():
            uid = int(uid)
        name, uid = str(name or "").strip(), str(uid if uid is not None else "").strip()
        err = check_student(name, uid) or ("Duplicate ID." if uid in existing else None)
        if err:
            errors.append(f"Row {i}: {err}")
        else:
            good.append((name, uid))
            existing.add(uid)
    with db() as c:
        c.executemany("INSERT INTO student(name, university_id) VALUES(?, ?)", good)
    flash(f"Imported {len(good)} students; {len(errors)} rows rejected.", "ok" if not errors else "error")
    for e in errors[:15]:
        flash(e, "error")
    if len(errors) > 15:
        flash(f"...and {len(errors) - 15} more rejected rows.", "error")
    return redirect(url_for("students"))


# ---------- halls (UC-02) ----------
def read_hall():
    name, loc = request.form.get("name", "").strip(), request.form.get("location", "").strip()
    try:
        cap = int(request.form.get("capacity", ""))
    except ValueError:
        cap = 0
    if not name or not loc or cap <= 0:
        return None, "Name, location and a capacity above zero are required."
    return (name, loc, cap), None


@app.route("/halls", methods=["GET", "POST"])
@login_required
def halls():
    if request.method == "POST":
        data, err = read_hall()
        if err:
            flash(err, "error")
        else:
            with db() as c:
                c.execute("INSERT INTO exam_hall(name, location, capacity) VALUES(?,?,?)", data)
            flash("Hall added.", "ok")
        return redirect(url_for("halls"))
    rows = db().execute(
        """SELECT h.*, (SELECT MAX(seat_number) FROM seat_assignment WHERE hall_id=h.hall_id) AS max_seat
           FROM exam_hall h ORDER BY name""").fetchall()
    return render_template("halls.html", halls=rows)


@app.post("/halls/<int:hid>/update")
@login_required
def update_hall(hid):
    data, err = read_hall()
    if not err:
        top = db().execute("SELECT MAX(seat_number) FROM seat_assignment WHERE hall_id=?", (hid,)).fetchone()[0]
        if top and data[2] < top:
            err = f"Capacity cannot be below {top}, the highest seat number already in use in this hall."
    if err:
        flash(err, "error")
    else:
        with db() as c:
            c.execute("UPDATE exam_hall SET name=?, location=?, capacity=? WHERE hall_id=?", (*data, hid))
        flash("Hall updated.", "ok")
    return redirect(url_for("halls"))


@app.post("/halls/<int:hid>/delete")
@login_required
def delete_hall(hid):
    try:
        with db() as c:
            c.execute("DELETE FROM exam_hall WHERE hall_id=?", (hid,))
        flash("Hall deleted.", "ok")
    except sqlite3.IntegrityError:
        flash("This hall is used in an allocation and cannot be deleted.", "error")
    return redirect(url_for("halls"))


@app.post("/halls/import")
@login_required
def import_halls():
    try:
        ws = load_workbook(request.files["file"], read_only=True, data_only=True).active
        rows = list(ws.iter_rows(min_row=2, values_only=True))  # row 1 = header
    except Exception:
        flash("Could not read the file. Upload a valid .xlsx file.", "error")
        return redirect(url_for("halls"))
    existing = {r[0].strip().lower() for r in db().execute("SELECT name FROM exam_hall")}
    good, errors = [], []
    for i, row in enumerate(rows, start=2):
        name, loc, cap_raw = (list(row) + [None, None, None])[:3]
        if name is None and loc is None and cap_raw is None:
            continue
        name, loc = str(name or "").strip(), str(loc or "").strip()
        try:
            cap = int(cap_raw) if not (isinstance(cap_raw, float) and not cap_raw.is_integer()) else int(cap_raw)
        except (TypeError, ValueError):
            cap = 0
        if not name or not loc or cap <= 0:
            errors.append(f"Row {i}: Name, location and a capacity above zero are required.")
        elif name.lower() in existing:
            errors.append(f"Row {i}: Duplicate hall name.")
        else:
            good.append((name, loc, cap))
            existing.add(name.lower())
    with db() as c:
        c.executemany("INSERT INTO exam_hall(name, location, capacity) VALUES(?, ?, ?)", good)
    flash(f"Imported {len(good)} halls; {len(errors)} rows rejected.", "ok" if not errors else "error")
    for e in errors[:15]:
        flash(e, "error")
    if len(errors) > 15:
        flash(f"...and {len(errors) - 15} more rejected rows.", "error")
    return redirect(url_for("halls"))


# ---------- allocations (UC-01, UC-04, UC-05) ----------
@app.get("/allocations")
@login_required
def dashboard():
    batches = db().execute(
        """SELECT b.*, (SELECT COUNT(*) FROM seat_assignment WHERE allocation_id=b.allocation_id) AS seated
           FROM allocation_batch b ORDER BY allocation_id DESC""").fetchall()
    halls = db().execute("SELECT * FROM exam_hall ORDER BY name").fetchall()
    return render_template("dashboard.html", batches=batches, halls=halls)


@app.post("/allocations/new")
@login_required
def new_allocation():
    ids = request.form.getlist("halls", type=int)
    if not ids:
        flash("Select at least one hall.", "error")
        return redirect(url_for("dashboard"))
    c = db()
    halls = c.execute(f"SELECT * FROM exam_hall WHERE hall_id IN ({','.join('?' * len(ids))}) ORDER BY name", ids).fetchall()
    studs = c.execute("SELECT student_id FROM student ORDER BY university_id").fetchall()
    seats = ((h["hall_id"], n) for h in halls for n in range(1, h["capacity"] + 1))
    with c:
        aid = c.execute("INSERT INTO allocation_batch(status, created_at) VALUES('DRAFT', ?)", (now(),)).lastrowid
        # zip stops at the shorter side: no seat reused, capacity never exceeded
        c.executemany("INSERT INTO seat_assignment(allocation_id, student_id, hall_id, seat_number, assigned_at) VALUES(?,?,?,?,?)",
                      [(aid, s["student_id"], hid, n, now()) for s, (hid, n) in zip(studs, seats)])
    left = max(0, len(studs) - sum(h["capacity"] for h in halls))
    flash(f"Draft created. {left} students could not be assigned." if left else "Draft created. Every student has a seat.",
          "error" if left else "ok")
    return redirect(url_for("batch", aid=aid))


@app.get("/allocations/<int:aid>")
@login_required
def batch(aid):
    b = db().execute("SELECT * FROM allocation_batch WHERE allocation_id=?", (aid,)).fetchone() or abort(404)
    rows = db().execute(
        """SELECT a.assignment_id, a.hall_id, a.seat_number, s.name, s.university_id, h.name AS hall, h.capacity
           FROM seat_assignment a JOIN student s USING(student_id) JOIN exam_hall h USING(hall_id)
           WHERE a.allocation_id=? ORDER BY h.name, a.seat_number""", (aid,)).fetchall()
    unassigned = db().execute(
        """SELECT * FROM student WHERE student_id NOT IN
           (SELECT student_id FROM seat_assignment WHERE allocation_id=?) ORDER BY university_id""", (aid,)).fetchall()
    halls = db().execute("SELECT * FROM exam_hall ORDER BY name").fetchall()
    return render_template("batch.html", b=b, rows=rows, unassigned=unassigned, halls=halls)


@app.post("/assignments/<int:asid>/move")
@login_required
def move(asid):
    c = db()
    a = c.execute("SELECT a.*, b.status FROM seat_assignment a JOIN allocation_batch b USING(allocation_id) WHERE assignment_id=?",
                  (asid,)).fetchone() or abort(404)
    back = redirect(url_for("batch", aid=a["allocation_id"]))
    if a["status"] == "ARCHIVED":
        flash("Archived allocations cannot be changed.", "error")
        return back
    hall = c.execute("SELECT * FROM exam_hall WHERE hall_id=?", (request.form.get("hall_id", type=int),)).fetchone()
    seat = request.form.get("seat", type=int)
    if not hall or not seat or not 1 <= seat <= hall["capacity"]:
        flash("Choose a valid hall and a seat number within its capacity.", "error")
    elif c.execute("""SELECT 1 FROM seat_assignment WHERE allocation_id=? AND hall_id=? AND seat_number=?
                      AND assignment_id<>?""", (a["allocation_id"], hall["hall_id"], seat, asid)).fetchone():
        flash("That seat is already taken.", "error")
    elif (hall["hall_id"], seat) == (a["hall_id"], a["seat_number"]):
        flash("No change: the student already has this seat.", "error")
    else:
        with c:  # update + log in one transaction; confirmed rows update in place
            c.execute("UPDATE seat_assignment SET hall_id=?, seat_number=? WHERE assignment_id=?", (hall["hall_id"], seat, asid))
            c.execute("""INSERT INTO audit_log(assignment_id, admin_id, old_hall_id, old_seat, new_hall_id, new_seat, changed_at)
                         VALUES(?,?,?,?,?,?,?)""",
                      (asid, session["admin_id"], a["hall_id"], a["seat_number"], hall["hall_id"], seat, now()))
        flash("Seat updated and logged.", "ok")
    return back


@app.post("/allocations/<int:aid>/confirm")
@login_required
def confirm(aid):
    b = db().execute("SELECT status FROM allocation_batch WHERE allocation_id=?", (aid,)).fetchone() or abort(404)
    if b["status"] != "DRAFT":
        flash("Only a draft can be confirmed.", "error")
    else:
        with db() as c:  # archive old, then confirm new, atomically
            c.execute("UPDATE allocation_batch SET status='ARCHIVED' WHERE status='CONFIRMED'")
            c.execute("UPDATE allocation_batch SET status='CONFIRMED', confirmed_at=? WHERE allocation_id=?", (now(), aid))
        flash("Allocation confirmed. Students can now look up their seats.", "ok")
    return redirect(url_for("batch", aid=aid))


@app.post("/allocations/<int:aid>/delete")
@login_required
def delete_batch(aid):
    with db() as c:
        c.execute("DELETE FROM allocation_batch WHERE allocation_id=? AND status='DRAFT'", (aid,))
    flash("Draft deleted.", "ok")
    return redirect(url_for("dashboard"))


@app.get("/audit")
@login_required
def audit():
    rows = db().execute(
        """SELECT l.changed_at, u.username, s.university_id, oh.name AS old_hall, l.old_seat, nh.name AS new_hall, l.new_seat
           FROM audit_log l JOIN admin_user u USING(admin_id)
           LEFT JOIN seat_assignment a USING(assignment_id) LEFT JOIN student s ON s.student_id=a.student_id
           LEFT JOIN exam_hall oh ON oh.hall_id=l.old_hall_id LEFT JOIN exam_hall nh ON nh.hall_id=l.new_hall_id
           ORDER BY l.log_id DESC""").fetchall()
    return render_template("audit.html", rows=rows)


if __name__ == "__main__":
    app.run(debug=False)
