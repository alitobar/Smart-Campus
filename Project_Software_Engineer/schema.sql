CREATE TABLE IF NOT EXISTS admin_user (
    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS student (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    university_id TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS exam_hall (
    hall_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0)
);

CREATE TABLE IF NOT EXISTS allocation_batch (
    allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    status TEXT NOT NULL CHECK (status IN ('DRAFT', 'CONFIRMED', 'ARCHIVED')),
    created_at TEXT NOT NULL,
    confirmed_at TEXT
);

CREATE TABLE IF NOT EXISTS seat_assignment (
    assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    allocation_id INTEGER NOT NULL REFERENCES allocation_batch(allocation_id) ON DELETE CASCADE,
    student_id INTEGER NOT NULL REFERENCES student(student_id) ON DELETE CASCADE,
    hall_id INTEGER NOT NULL REFERENCES exam_hall(hall_id),
    seat_number INTEGER NOT NULL CHECK (seat_number > 0),
    assigned_at TEXT NOT NULL,
    UNIQUE (allocation_id, student_id),
    UNIQUE (allocation_id, hall_id, seat_number)
);

CREATE TABLE IF NOT EXISTS audit_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    assignment_id INTEGER REFERENCES seat_assignment(assignment_id) ON DELETE SET NULL,
    admin_id INTEGER NOT NULL REFERENCES admin_user(admin_id),
    old_hall_id INTEGER NOT NULL REFERENCES exam_hall(hall_id),
    old_seat INTEGER NOT NULL,
    new_hall_id INTEGER NOT NULL REFERENCES exam_hall(hall_id),
    new_seat INTEGER NOT NULL,
    changed_at TEXT NOT NULL
);
