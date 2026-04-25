from datetime import datetime, time
from flask import Flask, render_template, request, redirect, url_for, flash, Response
import sqlite3
import os
import csv
import io
from dotenv import load_dotenv
from openpyxl import Workbook, load_workbook

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "devkey")

VALID_DEPARTMENTS = ("CSE", "ECE", "EEE", "MECH", "CIVIL", "IT")
MAX_HALL_CAPACITY = 100
IMPORT_TARGETS = ("students", "halls", "exams")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DB_PATH = os.getenv("DB_PATH", "exam_seating.db")
DB_PATH = RAW_DB_PATH if os.path.isabs(RAW_DB_PATH) else os.path.join(BASE_DIR, RAW_DB_PATH)
SCHEMA_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "sql", "schema.sql"))


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    if not os.path.exists(DB_PATH):
        conn = get_conn()
        with open(SCHEMA_PATH, "r", encoding="ascii") as f:
            conn.executescript(f.read())
        conn.commit()
        conn.close()


def run_app(host=None, port=None, debug=None):
    init_db()
    resolved_host = host or os.getenv("HOST", "127.0.0.1")
    resolved_port = int(port or os.getenv("PORT", "5001"))
    resolved_debug = (
        debug
        if debug is not None
        else os.getenv("FLASK_DEBUG", "True").lower() in ("1", "true", "yes")
    )
    app.run(host=resolved_host, port=resolved_port, debug=resolved_debug, use_reloader=False)


def get_form_choices():
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT reg_no, name FROM Students ORDER BY name")
        students = cur.fetchall()
        cur.execute("SELECT hall_id, hall_name, capacity FROM Halls ORDER BY hall_name")
        halls = cur.fetchall()
        cur.execute("SELECT exam_id, exam_name FROM Exam ORDER BY exam_name")
        exams = cur.fetchall()
        return students, halls, exams
    finally:
        cur.close()
        conn.close()


def get_dashboard_stats():
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT COUNT(*) AS total_students FROM Students")
        total_students = cur.fetchone()["total_students"]

        cur.execute("SELECT COUNT(*) AS total_halls, COALESCE(SUM(capacity), 0) AS total_capacity FROM Halls")
        hall_data = cur.fetchone()

        cur.execute("SELECT COUNT(*) AS total_exams FROM Exam")
        total_exams = cur.fetchone()["total_exams"]

        cur.execute("SELECT COUNT(*) AS total_assignments FROM Allocation")
        total_assignments = cur.fetchone()["total_assignments"]

        cur.execute(
            """
            SELECT exam_id, exam_name, exam_date, exam_time
            FROM Exam
            WHERE date(exam_date) >= date('now')
            ORDER BY exam_date, exam_time, exam_name
            LIMIT 1
            """
        )
        next_exam = cur.fetchone()

        remaining_capacity = hall_data["total_capacity"] - total_students
        capacity_status = "ready"
        if hall_data["total_capacity"] == 0:
            capacity_status = "missing"
        elif remaining_capacity < 0:
            capacity_status = "overbooked"
        elif remaining_capacity <= 10:
            capacity_status = "tight"

        return {
            "total_students": total_students,
            "total_halls": hall_data["total_halls"],
            "total_capacity": hall_data["total_capacity"],
            "total_exams": total_exams,
            "total_assignments": total_assignments,
            "remaining_capacity": remaining_capacity,
            "capacity_status": capacity_status,
            "next_exam": next_exam,
        }
    finally:
        cur.close()
        conn.close()


def get_student_page_data(search_text="", department_filter=""):
    conn = get_conn()
    cur = conn.cursor()
    try:
        query = "SELECT * FROM Students"
        filters = []
        params = []

        if search_text:
            filters.append("(name LIKE ? OR reg_no LIKE ?)")
            like_value = f"%{search_text}%"
            params.extend((like_value, like_value))

        if department_filter:
            filters.append("department = ?")
            params.append(department_filter)

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += " ORDER BY id DESC"
        cur.execute(query, tuple(params))
        students = cur.fetchall()

        cur.execute(
            """
            SELECT department, COUNT(*) AS total_students
            FROM Students
            GROUP BY department
            ORDER BY department
            """
        )
        department_summary = cur.fetchall()
        return students, department_summary
    finally:
        cur.close()
        conn.close()


def get_hall_page_data(search_text=""):
    conn = get_conn()
    cur = conn.cursor()
    try:
        query = """
        SELECT
            h.hall_id,
            h.hall_name,
            h.capacity,
            COUNT(DISTINCT a.exam_id) AS used_in_exams,
            COUNT(a.alloc_id) AS total_assignments
        FROM Halls h
        LEFT JOIN Allocation a ON h.hall_id = a.hall_id
        """
        params = []
        if search_text:
            query += " WHERE h.hall_name LIKE ?"
            params.append(f"%{search_text}%")

        query += " GROUP BY h.hall_id, h.hall_name, h.capacity ORDER BY h.hall_id DESC"
        cur.execute(query, tuple(params))
        halls = cur.fetchall()

        cur.execute("SELECT COUNT(*) AS total_halls, COALESCE(SUM(capacity), 0) AS total_capacity FROM Halls")
        totals = cur.fetchone()
        return halls, totals
    finally:
        cur.close()
        conn.close()


def get_exam_page_data(search_text=""):
    conn = get_conn()
    cur = conn.cursor()
    try:
        query = """
        SELECT
            e.exam_id,
            e.exam_name,
            e.exam_date,
            e.exam_time,
            COUNT(a.alloc_id) AS assigned_students,
            COUNT(DISTINCT a.hall_id) AS used_halls
        FROM Exam e
        LEFT JOIN Allocation a ON e.exam_id = a.exam_id
        """
        params = []
        if search_text:
            query += " WHERE e.exam_name LIKE ?"
            params.append(f"%{search_text}%")

        query += " GROUP BY e.exam_id, e.exam_name, e.exam_date, e.exam_time ORDER BY e.exam_date DESC, e.exam_time DESC, e.exam_id DESC"
        cur.execute(query, tuple(params))
        exams = cur.fetchall()

        cur.execute("SELECT COUNT(*) AS upcoming_exams FROM Exam WHERE date(exam_date) >= date('now')")
        upcoming_exams = cur.fetchone()["upcoming_exams"]
        return exams, upcoming_exams
    finally:
        cur.close()
        conn.close()


def get_allocation_summary(selected_exam_id=""):
    conn = get_conn()
    cur = conn.cursor()
    try:
        exam_summary = None
        hall_summary = []
        department_summary = []

        if selected_exam_id and selected_exam_id.isdigit():
            cur.execute(
                """
                SELECT
                    e.exam_id,
                    e.exam_name,
                    e.exam_date,
                    e.exam_time,
                    COUNT(a.alloc_id) AS assigned_students,
                    COUNT(DISTINCT a.hall_id) AS used_halls
                FROM Exam e
                LEFT JOIN Allocation a ON e.exam_id = a.exam_id
                WHERE e.exam_id = ?
                GROUP BY e.exam_id, e.exam_name, e.exam_date, e.exam_time
                """,
                (int(selected_exam_id),),
            )
            exam_summary = cur.fetchone()

            cur.execute(
                """
                SELECT
                    h.hall_name,
                    h.capacity,
                    COUNT(a.alloc_id) AS assigned_students
                FROM Halls h
                LEFT JOIN Allocation a
                    ON h.hall_id = a.hall_id
                    AND a.exam_id = ?
                GROUP BY h.hall_id, h.hall_name, h.capacity
                HAVING COUNT(a.alloc_id) > 0
                ORDER BY h.hall_name
                """,
                (int(selected_exam_id),),
            )
            hall_rows = cur.fetchall()
            hall_summary = [
                {
                    "hall_name": row["hall_name"],
                    "capacity": row["capacity"],
                    "assigned_students": row["assigned_students"],
                    "utilization_percent": int((row["assigned_students"] / row["capacity"]) * 100) if row["capacity"] else 0,
                }
                for row in hall_rows
            ]

            cur.execute(
                """
                SELECT s.department, COUNT(a.alloc_id) AS total_students
                FROM Allocation a
                JOIN Students s ON a.reg_no = s.reg_no
                WHERE a.exam_id = ?
                GROUP BY s.department
                ORDER BY s.department
                """,
                (int(selected_exam_id),),
            )
            department_summary = cur.fetchall()

        return exam_summary, hall_summary, department_summary
    finally:
        cur.close()
        conn.close()


def auto_assign_exam_seats(exam_id):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT exam_id, exam_name FROM Exam WHERE exam_id = ?", (exam_id,))
        exam = cur.fetchone()
        if exam is None:
            raise ValueError("Selected exam does not exist.")

        cur.execute("SELECT reg_no, department FROM Students ORDER BY department, reg_no")
        students = cur.fetchall()
        if not students:
            raise ValueError("Add or import students before auto assigning seats and halls.")

        cur.execute("SELECT hall_id, hall_name, capacity FROM Halls ORDER BY hall_name, hall_id")
        halls = cur.fetchall()
        if not halls:
            raise ValueError("Add or import halls before auto assigning seats and halls.")

        total_capacity = sum(hall["capacity"] for hall in halls)
        if total_capacity < len(students):
            raise ValueError(
                f"Not enough hall capacity. {len(students)} student(s) need seats, but only {total_capacity} seat(s) are available."
            )

        students = build_department_balanced_order(students)
        assignments = []
        student_index = 0
        for hall in halls:
            for seat_no in range(1, hall["capacity"] + 1):
                if student_index >= len(students):
                    break
                assignments.append((students[student_index]["reg_no"], hall["hall_id"], exam_id, seat_no))
                student_index += 1
            if student_index >= len(students):
                break

        cur.execute("DELETE FROM Allocation WHERE exam_id = ?", (exam_id,))
        cur.executemany(
            "INSERT INTO Allocation (reg_no, hall_id, exam_id, seat_no) VALUES (?, ?, ?, ?)",
            assignments,
        )
        conn.commit()
        return exam["exam_name"], len(assignments)
    except sqlite3.Error as err:
        conn.rollback()
        raise ValueError(humanize_db_error(err)) from err
    finally:
        cur.close()
        conn.close()


def build_department_balanced_order(students):
    grouped_students = {department: [] for department in VALID_DEPARTMENTS}

    for student in students:
        grouped_students.setdefault(student["department"], []).append(student)

    ordered_students = []
    while True:
        added_in_round = False
        for department in VALID_DEPARTMENTS:
            if grouped_students.get(department):
                ordered_students.append(grouped_students[department].pop(0))
                added_in_round = True
        if not added_in_round:
            break

    return ordered_students


def clear_exam_assignments(exam_id):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT exam_name FROM Exam WHERE exam_id = ?", (exam_id,))
        exam = cur.fetchone()
        if exam is None:
            raise ValueError("Selected exam does not exist.")

        cur.execute("DELETE FROM Allocation WHERE exam_id = ?", (exam_id,))
        deleted_count = cur.rowcount
        conn.commit()
        return exam["exam_name"], deleted_count
    except sqlite3.Error as err:
        conn.rollback()
        raise ValueError(humanize_db_error(err)) from err
    finally:
        cur.close()
        conn.close()


def validate_student_form(name, reg_no, department):
    if not name or not reg_no:
        return "Name and Register No are required."
    if not 6 <= len(reg_no) <= 12:
        return "Register No must be between 6 and 12 characters."
    if department not in VALID_DEPARTMENTS:
        return f"Department must be one of: {', '.join(VALID_DEPARTMENTS)}."
    return None


def validate_hall_form(hall_name, capacity_text):
    if not hall_name or not capacity_text.isdigit():
        return "Hall name and valid capacity are required."

    capacity = int(capacity_text)
    if capacity < 1 or capacity > MAX_HALL_CAPACITY:
        return f"Capacity must be between 1 and {MAX_HALL_CAPACITY}."

    return None


def validate_allocation_form(reg_no, hall_id_text, exam_id_text, seat_no_text):
    if not reg_no or not hall_id_text.isdigit() or not exam_id_text.isdigit() or not seat_no_text.isdigit():
        return None, "All fields are required and must be valid."

    hall_id = int(hall_id_text)
    exam_id = int(exam_id_text)
    seat_no = int(seat_no_text)

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT capacity FROM Halls WHERE hall_id = ?", (hall_id,))
        hall = cur.fetchone()
        if hall is None:
            return None, "Selected hall does not exist."

        if seat_no < 1 or seat_no > hall["capacity"]:
            return None, f"Seat number must be between 1 and {hall['capacity']} for the selected hall."

        cur.execute("SELECT 1 FROM Students WHERE reg_no = ?", (reg_no,))
        if cur.fetchone() is None:
            return None, "Selected student does not exist."

        cur.execute("SELECT 1 FROM Exam WHERE exam_id = ?", (exam_id,))
        if cur.fetchone() is None:
            return None, "Selected exam does not exist."

        return (hall_id, exam_id, seat_no), None
    finally:
        cur.close()
        conn.close()


def normalize_header(value):
    return str(value or "").strip().lower().replace(" ", "_")


def get_required_columns(dataset):
    if dataset == "students":
        return {
            "name": ("name",),
            "reg_no": ("reg_no", "register_no", "register_number", "reg"),
            "department": ("department", "dept"),
        }
    if dataset == "halls":
        return {
            "hall_name": ("hall_name", "hall", "hall_no", "hall_number"),
            "capacity": ("capacity", "seats", "seat_capacity"),
        }
    if dataset == "exams":
        return {
            "exam_name": ("exam_name", "exam", "subject"),
            "exam_date": ("exam_date", "date"),
            "exam_time": ("exam_time", "time"),
        }
    raise ValueError("Unsupported dataset.")


def get_template_rows(dataset):
    if dataset == "students":
        return [
            {"name": "Aarav Kumar", "reg_no": "CSE001", "department": "CSE"},
            {"name": "Diya Sharma", "reg_no": "ECE001", "department": "ECE"},
        ]
    if dataset == "halls":
        return [
            {"hall_name": "Main Block A", "capacity": 60},
            {"hall_name": "Seminar Hall 1", "capacity": 40},
        ]
    if dataset == "exams":
        return [
            {"exam_name": "Mathematics", "exam_date": "2026-04-10", "exam_time": "10:00:00"},
            {"exam_name": "Physics", "exam_date": "2026-04-11", "exam_time": "14:00:00"},
        ]
    raise ValueError("Unsupported dataset.")


def map_headers(headers, dataset):
    normalized = {normalize_header(header): index for index, header in enumerate(headers)}
    mapping = {}
    for field, aliases in get_required_columns(dataset).items():
        for alias in aliases:
            if alias in normalized:
                mapping[field] = normalized[alias]
                break
        if field not in mapping:
            raise ValueError(f"Missing required column '{field}' in the uploaded Excel file.")
    return mapping


def read_excel_rows(file_storage, dataset):
    workbook = load_workbook(file_storage, data_only=True)
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        raise ValueError("The uploaded Excel file is empty.")

    headers = rows[0]
    mapping = map_headers(headers, dataset)
    parsed_rows = []

    for row_number, row in enumerate(rows[1:], start=2):
        values = [row[index] if index < len(row) else None for index in range(len(headers))]
        if all(value in (None, "") for value in values):
            continue

        parsed = {}
        for field, index in mapping.items():
            value = row[index] if index < len(row) else None
            parsed[field] = value
        parsed_rows.append((row_number, parsed))

    if not parsed_rows:
        raise ValueError("The uploaded Excel file has no data rows.")

    return parsed_rows


def normalize_excel_date(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if hasattr(value, "isoformat") and not isinstance(value, str):
        return value.isoformat()

    text = str(value or "").strip()
    if not text:
        raise ValueError("Exam date is required.")

    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError("Exam date must be a valid date.")


def normalize_excel_time(value):
    if value in (None, ""):
        return "10:00:00"
    if isinstance(value, datetime):
        return value.time().strftime("%H:%M:%S")
    if isinstance(value, time):
        return value.strftime("%H:%M:%S")

    text = str(value).strip()
    for fmt in ("%H:%M:%S", "%H:%M", "%I:%M %p"):
        try:
            return datetime.strptime(text, fmt).time().strftime("%H:%M:%S")
        except ValueError:
            continue
    raise ValueError("Exam time must be a valid time.")


def validate_import_row(dataset, row_number, row_data):
    try:
        if dataset == "students":
            name = str(row_data["name"] or "").strip()
            reg_no = str(row_data["reg_no"] or "").strip()
            department = str(row_data["department"] or "CSE").strip().upper() or "CSE"
            error = validate_student_form(name, reg_no, department)
            if error:
                raise ValueError(error)
            return (name, reg_no, department)

        if dataset == "halls":
            hall_name = str(row_data["hall_name"] or "").strip()
            capacity_text = str(row_data["capacity"] or "").strip()
            error = validate_hall_form(hall_name, capacity_text)
            if error:
                raise ValueError(error)
            return (hall_name, int(capacity_text))

        if dataset == "exams":
            exam_name = str(row_data["exam_name"] or "").strip()
            exam_date = normalize_excel_date(row_data["exam_date"])
            exam_time = normalize_excel_time(row_data["exam_time"])
            if not exam_name:
                raise ValueError("Exam name is required.")
            return (exam_name, exam_date, exam_time)
    except ValueError as err:
        raise ValueError(f"Row {row_number}: {err}") from err

    raise ValueError(f"Row {row_number}: Unsupported import dataset.")


def import_dataset(dataset, file_storage):
    parsed_rows = read_excel_rows(file_storage, dataset)
    validated_rows = [validate_import_row(dataset, row_number, row_data) for row_number, row_data in parsed_rows]

    conn = get_conn()
    cur = conn.cursor()
    try:
        if dataset == "students":
            cur.executemany(
                """
                INSERT INTO Students (name, reg_no, department)
                VALUES (?, ?, ?)
                ON CONFLICT(reg_no) DO UPDATE SET
                    name = excluded.name,
                    department = excluded.department
                """,
                validated_rows,
            )
        elif dataset == "halls":
            cur.executemany(
                """
                INSERT INTO Halls (hall_name, capacity)
                VALUES (?, ?)
                ON CONFLICT(hall_name) DO UPDATE SET
                    capacity = excluded.capacity
                """,
                validated_rows,
            )
        elif dataset == "exams":
            cur.executemany(
                """
                INSERT INTO Exam (exam_name, exam_date, exam_time)
                VALUES (?, ?, ?)
                ON CONFLICT(exam_name) DO UPDATE SET
                    exam_date = excluded.exam_date,
                    exam_time = excluded.exam_time
                """,
                validated_rows,
            )
        else:
            raise ValueError("Unsupported import dataset.")

        conn.commit()
        return len(validated_rows)
    except sqlite3.Error as err:
        conn.rollback()
        raise ValueError(humanize_db_error(err)) from err
    finally:
        cur.close()
        conn.close()


def humanize_db_error(err):
    message = str(err)
    if "UNIQUE constraint failed: Students.reg_no" in message:
        return "A student with that Register No already exists."
    if "UNIQUE constraint failed: Halls.hall_name" in message:
        return "A hall with that name already exists."
    if "UNIQUE constraint failed: Exam.exam_name" in message:
        return "An exam with that name already exists."
    if "UNIQUE constraint failed: Allocation.reg_no, Allocation.exam_id" in message:
        return "That student already has a seat for the selected exam."
    if "UNIQUE constraint failed: Allocation.hall_id, Allocation.seat_no, Allocation.exam_id" in message:
        return "That seat is already assigned in the selected hall for this exam."
    if "FOREIGN KEY constraint failed" in message:
        return "This record is linked to existing assignments and cannot be removed until those assignments are cleared."
    return f"Error: {message}"


def sanitize_export_name(value, fallback):
    safe_value = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in str(value or "")).strip("_")
    return safe_value or fallback


def get_allocation_export_rows(selected_exam_id=""):
    conn = get_conn()
    cur = conn.cursor()
    try:
        query = """
        SELECT e.exam_name, e.exam_date, e.exam_time, h.hall_name, a.seat_no, s.reg_no, s.name, s.department
        FROM Allocation a
        JOIN Students s ON a.reg_no = s.reg_no
        JOIN Halls h ON a.hall_id = h.hall_id
        JOIN Exam e ON a.exam_id = e.exam_id
        """
        params = ()
        filename_base = "seat_hall_assignments"

        if selected_exam_id:
            if not selected_exam_id.isdigit():
                raise ValueError("Choose a valid exam to export assignments.")

            cur.execute("SELECT exam_name FROM Exam WHERE exam_id = ?", (int(selected_exam_id),))
            exam = cur.fetchone()
            if exam is None:
                raise ValueError("Selected exam does not exist.")

            query += " WHERE e.exam_id = ?"
            params = (int(selected_exam_id),)
            filename_base = f"{sanitize_export_name(exam['exam_name'], 'exam')}_assignments"

        query += " ORDER BY e.exam_date, e.exam_time, h.hall_name, a.seat_no, s.reg_no"
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows, filename_base
    finally:
        cur.close()
        conn.close()


def escape_pdf_text(value):
    return str(value).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf_content_stream(lines, page_width=842, page_height=595):
    font_size = 10
    leading = 14
    left_margin = 36
    top_start = page_height - 36
    stream_lines = ["BT", f"/F1 {font_size} Tf", f"{left_margin} {top_start} Td", f"{leading} TL"]

    for index, line in enumerate(lines):
        escaped_line = escape_pdf_text(line)
        if index == 0:
            stream_lines.append(f"({escaped_line}) Tj")
        else:
            stream_lines.append(f"T* ({escaped_line}) Tj")

    stream_lines.append("ET")
    return "\n".join(stream_lines).encode("latin-1", errors="replace")


def build_simple_pdf(title, lines):
    page_width = 842
    page_height = 595
    lines_per_page = 36
    pages = []

    for start in range(0, max(len(lines), 1), lines_per_page):
        page_lines = [title, ""]
        page_lines.extend(lines[start:start + lines_per_page] or ["No allocated student data found."])
        pages.append(build_pdf_content_stream(page_lines, page_width=page_width, page_height=page_height))

    objects = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")

    kids = " ".join(f"{3 + (index * 2)} 0 R" for index in range(len(pages)))
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode("ascii"))

    font_object_number = 3 + (len(pages) * 2)
    for index, stream in enumerate(pages):
        page_object_number = 3 + (index * 2)
        content_object_number = page_object_number + 1
        page_object = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_width} {page_height}] "
            f"/Resources << /Font << /F1 {font_object_number} 0 R >> >> /Contents {content_object_number} 0 R >>"
        ).encode("ascii")
        content_object = (
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream"
        )
        objects.append(page_object)
        objects.append(content_object)

    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_position = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_position}\n%%EOF"
        ).encode("ascii")
    )
    return bytes(pdf)


init_db()

@app.route("/")
def index():
    return render_template("index.html", stats=get_dashboard_stats())


@app.route("/import", methods=["GET", "POST"])
def import_excel():
    if request.method == "POST":
        dataset = request.form.get("dataset", "").strip().lower()
        file = request.files.get("excel_file")

        if dataset not in IMPORT_TARGETS:
            flash("Choose what kind of data you want to import.")
            return redirect(url_for("import_excel"))

        if file is None or not file.filename:
            flash("Choose an Excel file to upload.")
            return redirect(url_for("import_excel"))

        extension = os.path.splitext(file.filename)[1].lower()
        if extension not in (".xlsx", ".xlsm"):
            flash("Upload an Excel file in .xlsx or .xlsm format.")
            return redirect(url_for("import_excel"))

        try:
            imported_count = import_dataset(dataset, file)
            flash(f"Imported {imported_count} {dataset} row(s) from Excel.")
        except ValueError as err:
            flash(str(err))

        return redirect(url_for("import_excel"))

    return render_template("import_excel.html", import_targets=IMPORT_TARGETS)


@app.route("/import/template/<dataset>")
def download_import_template(dataset):
    dataset = dataset.strip().lower()
    if dataset not in IMPORT_TARGETS:
        flash("Choose a valid template to download.")
        return redirect(url_for("import_excel"))

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = dataset.title()

    columns = list(get_required_columns(dataset).keys())
    sheet.append(columns)
    for row in get_template_rows(dataset):
        sheet.append([row.get(column, "") for column in columns])

    for column_index, column_name in enumerate(columns, start=1):
        sheet.column_dimensions[chr(64 + column_index)].width = max(len(column_name) + 4, 18)

    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)

    filename = f"{dataset}_template.xlsx"
    return Response(
        output.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.route("/students", methods=["GET", "POST"])
def students():
    if request.method == "POST":
        name = request.form["name"].strip()
        reg_no = request.form["reg_no"].strip()
        department = request.form["department"].strip().upper() or "CSE"

        error = validate_student_form(name, reg_no, department)
        if error:
            flash(error)
            return redirect(url_for("students"))

        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO Students (name, reg_no, department) VALUES (?, ?, ?)",
                (name, reg_no, department)
            )
            conn.commit()
            flash("Student added.")
        except sqlite3.Error as err:
            conn.rollback()
            flash(humanize_db_error(err))
        finally:
            cur.close()
            conn.close()

        return redirect(url_for("students"))

    search_text = request.args.get("q", "").strip()
    department_filter = request.args.get("department", "").strip().upper()
    if department_filter and department_filter not in VALID_DEPARTMENTS:
        department_filter = ""

    rows, department_summary = get_student_page_data(search_text, department_filter)
    edit_student = None
    edit_id = request.args.get("edit_id", "").strip()
    if edit_id.isdigit():
        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute("SELECT * FROM Students WHERE id = ?", (int(edit_id),))
            edit_student = cur.fetchone()
        finally:
            cur.close()
            conn.close()
    return render_template(
        "students.html",
        students=rows,
        departments=VALID_DEPARTMENTS,
        department_summary=department_summary,
        search_text=search_text,
        department_filter=department_filter,
        edit_student=edit_student,
    )


@app.route("/students/<int:student_id>/update", methods=["POST"])
def update_student(student_id):
    name = request.form["name"].strip()
    reg_no = request.form["reg_no"].strip()
    department = request.form["department"].strip().upper() or "CSE"

    error = validate_student_form(name, reg_no, department)
    if error:
        flash(error)
        return redirect(url_for("students", edit_id=student_id))

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE Students SET name = ?, reg_no = ?, department = ? WHERE id = ?",
            (name, reg_no, department, student_id),
        )
        if cur.rowcount == 0:
            flash("Student not found.")
        else:
            conn.commit()
            flash("Student updated.")
    except sqlite3.Error as err:
        conn.rollback()
        flash(humanize_db_error(err))
    finally:
        cur.close()
        conn.close()

    return redirect(url_for("students"))


@app.route("/students/<int:student_id>/delete", methods=["POST"])
def delete_student(student_id):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM Students WHERE id = ?", (student_id,))
        if cur.rowcount == 0:
            flash("Student not found.")
        else:
            conn.commit()
            flash("Student deleted.")
    except sqlite3.Error as err:
        conn.rollback()
        flash(humanize_db_error(err))
    finally:
        cur.close()
        conn.close()

    return redirect(url_for("students"))


@app.route("/halls", methods=["GET", "POST"])
def halls():
    if request.method == "POST":
        hall_name = request.form["hall_name"].strip()
        capacity = request.form["capacity"].strip()

        error = validate_hall_form(hall_name, capacity)
        if error:
            flash(error)
            return redirect(url_for("halls"))

        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO Halls (hall_name, capacity) VALUES (?, ?)",
                (hall_name, int(capacity))
            )
            conn.commit()
            flash("Hall added.")
        except sqlite3.Error as err:
            conn.rollback()
            flash(humanize_db_error(err))
        finally:
            cur.close()
            conn.close()

        return redirect(url_for("halls"))

    search_text = request.args.get("q", "").strip()
    rows, hall_totals = get_hall_page_data(search_text)
    edit_hall = None
    edit_id = request.args.get("edit_id", "").strip()
    if edit_id.isdigit():
        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute("SELECT * FROM Halls WHERE hall_id = ?", (int(edit_id),))
            edit_hall = cur.fetchone()
        finally:
            cur.close()
            conn.close()
    return render_template("halls.html", halls=rows, hall_totals=hall_totals, search_text=search_text, edit_hall=edit_hall)


@app.route("/halls/<int:hall_id>/update", methods=["POST"])
def update_hall(hall_id):
    hall_name = request.form["hall_name"].strip()
    capacity = request.form["capacity"].strip()

    error = validate_hall_form(hall_name, capacity)
    if error:
        flash(error)
        return redirect(url_for("halls", edit_id=hall_id))

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE Halls SET hall_name = ?, capacity = ? WHERE hall_id = ?",
            (hall_name, int(capacity), hall_id),
        )
        if cur.rowcount == 0:
            flash("Hall not found.")
        else:
            conn.commit()
            flash("Hall updated.")
    except sqlite3.Error as err:
        conn.rollback()
        flash(humanize_db_error(err))
    finally:
        cur.close()
        conn.close()

    return redirect(url_for("halls"))


@app.route("/halls/<int:hall_id>/delete", methods=["POST"])
def delete_hall(hall_id):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM Halls WHERE hall_id = ?", (hall_id,))
        if cur.rowcount == 0:
            flash("Hall not found.")
        else:
            conn.commit()
            flash("Hall deleted.")
    except sqlite3.Error as err:
        conn.rollback()
        flash(humanize_db_error(err))
    finally:
        cur.close()
        conn.close()

    return redirect(url_for("halls"))


@app.route("/exams", methods=["GET", "POST"])
def exams():
    if request.method == "POST":
        exam_name = request.form["exam_name"].strip()
        exam_date = request.form["exam_date"].strip()
        exam_time = request.form["exam_time"].strip() or "10:00:00"

        if not exam_name or not exam_date:
            flash("Exam name and date are required.")
            return redirect(url_for("exams"))

        try:
            exam_date = normalize_excel_date(exam_date)
            exam_time = normalize_excel_time(exam_time)
        except ValueError as err:
            flash(str(err))
            return redirect(url_for("exams"))

        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO Exam (exam_name, exam_date, exam_time) VALUES (?, ?, ?)",
                (exam_name, exam_date, exam_time)
            )
            conn.commit()
            flash("Exam added.")
        except sqlite3.Error as err:
            conn.rollback()
            flash(humanize_db_error(err))
        finally:
            cur.close()
            conn.close()

        return redirect(url_for("exams"))

    search_text = request.args.get("q", "").strip()
    rows, upcoming_exams = get_exam_page_data(search_text)
    edit_exam = None
    edit_id = request.args.get("edit_id", "").strip()
    if edit_id.isdigit():
        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute("SELECT * FROM Exam WHERE exam_id = ?", (int(edit_id),))
            edit_exam = cur.fetchone()
        finally:
            cur.close()
            conn.close()
    return render_template("exams.html", exams=rows, search_text=search_text, upcoming_exams=upcoming_exams, edit_exam=edit_exam)


@app.route("/exams/<int:exam_id>/update", methods=["POST"])
def update_exam(exam_id):
    exam_name = request.form["exam_name"].strip()
    exam_date = request.form["exam_date"].strip()
    exam_time = request.form["exam_time"].strip() or "10:00:00"

    if not exam_name or not exam_date:
        flash("Exam name and date are required.")
        return redirect(url_for("exams", edit_id=exam_id))

    try:
        exam_date = normalize_excel_date(exam_date)
        exam_time = normalize_excel_time(exam_time)
    except ValueError as err:
        flash(str(err))
        return redirect(url_for("exams", edit_id=exam_id))

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE Exam SET exam_name = ?, exam_date = ?, exam_time = ? WHERE exam_id = ?",
            (exam_name, exam_date, exam_time, exam_id),
        )
        if cur.rowcount == 0:
            flash("Exam not found.")
        else:
            conn.commit()
            flash("Exam updated.")
    except sqlite3.Error as err:
        conn.rollback()
        flash(humanize_db_error(err))
    finally:
        cur.close()
        conn.close()

    return redirect(url_for("exams"))


@app.route("/exams/<int:exam_id>/delete", methods=["POST"])
def delete_exam(exam_id):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM Exam WHERE exam_id = ?", (exam_id,))
        if cur.rowcount == 0:
            flash("Exam not found.")
        else:
            conn.commit()
            flash("Exam deleted.")
    except sqlite3.Error as err:
        conn.rollback()
        flash(humanize_db_error(err))
    finally:
        cur.close()
        conn.close()

    return redirect(url_for("exams"))


@app.route("/allocation", methods=["GET", "POST"])
def allocation():
    if request.method == "POST":
        exam_id = request.form["exam_id"].strip()
        action = request.form.get("action", "assign").strip().lower()
        if not exam_id.isdigit():
            flash("Choose an exam before continuing.")
            return redirect(url_for("allocation"))

        try:
            if action == "clear":
                exam_name, deleted_count = clear_exam_assignments(int(exam_id))
                flash(f"Cleared {deleted_count} seat and hall assignment(s) for {exam_name}.")
            else:
                exam_name, assigned_count = auto_assign_exam_seats(int(exam_id))
                flash(f"Auto assigned seats and halls for {assigned_count} student(s) in {exam_name}.")
        except ValueError as err:
            flash(str(err))

        return redirect(url_for("allocation"))

    students, halls, exams = get_form_choices()
    if not students or not halls or not exams:
        flash("Import students, halls, and exams from Excel before starting seat and hall assignment.")
        return redirect(url_for("import_excel"))

    return render_template("allocation.html", students=students, halls=halls, exams=exams)


@app.route("/allocation/list")
def allocation_list():
    selected_exam_id = request.args.get("exam_id", "").strip()
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT exam_id, exam_name, exam_date, exam_time FROM Exam ORDER BY exam_date, exam_time, exam_name")
        exams = cur.fetchall()

        query = """
        SELECT a.alloc_id, a.seat_no, s.reg_no, s.name, h.hall_name, e.exam_name, e.exam_date, e.exam_time, e.exam_id
        FROM Allocation a
        JOIN Students s ON a.reg_no = s.reg_no
        JOIN Halls h ON a.hall_id = h.hall_id
        JOIN Exam e ON a.exam_id = e.exam_id
        """
        params = ()

        if selected_exam_id:
            if not selected_exam_id.isdigit():
                flash("Choose a valid exam to filter assignments.")
                return redirect(url_for("allocation_list"))
            query += " WHERE e.exam_id = ?"
            params = (int(selected_exam_id),)

        query += " ORDER BY e.exam_date, e.exam_time, h.hall_name, a.seat_no, s.reg_no"
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    exam_summary, hall_summary, department_summary = get_allocation_summary(selected_exam_id)
    return render_template(
        "allocation_list.html",
        allocations=rows,
        exams=exams,
        selected_exam_id=selected_exam_id,
        exam_summary=exam_summary,
        hall_summary=hall_summary,
        department_summary=department_summary,
    )


@app.route("/allocation/export")
def allocation_export():
    selected_exam_id = request.args.get("exam_id", "").strip()
    try:
        rows, filename_base = get_allocation_export_rows(selected_exam_id)
    except ValueError as err:
        flash(str(err))
        return redirect(url_for("allocation_list"))

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Exam", "Date", "Time", "Hall", "Seat No", "Reg No", "Name", "Department"])
    for row in rows:
        writer.writerow(
            [
                row["exam_name"],
                row["exam_date"],
                row["exam_time"],
                row["hall_name"],
                row["seat_no"],
                row["reg_no"],
                row["name"],
                row["department"],
            ]
        )

    csv_data = output.getvalue()
    output.close()

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename_base}.csv"},
    )


@app.route("/allocation/export/pdf")
def allocation_export_pdf():
    selected_exam_id = request.args.get("exam_id", "").strip()
    try:
        rows, filename_base = get_allocation_export_rows(selected_exam_id)
    except ValueError as err:
        flash(str(err))
        return redirect(url_for("allocation_list"))

    header = "Exam | Date | Time | Hall | Seat | Reg No | Name | Dept"
    divider = "-" * len(header)
    lines = [header, divider]

    for row in rows:
        lines.append(
            f"{str(row['exam_name'])[:14]:14} | "
            f"{str(row['exam_date'])[:10]:10} | "
            f"{str(row['exam_time'])[:8]:8} | "
            f"{str(row['hall_name'])[:10]:10} | "
            f"{str(row['seat_no'])[:4]:4} | "
            f"{str(row['reg_no'])[:12]:12} | "
            f"{str(row['name'])[:18]:18} | "
            f"{str(row['department'])[:5]:5}"
        )

    title = "Allocated Student Report"
    if selected_exam_id and rows:
        title = f"Allocated Student Report - {rows[0]['exam_name']}"

    pdf_data = build_simple_pdf(title, lines)
    return Response(
        pdf_data,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename_base}.pdf"},
    )


@app.route("/allocation/<int:allocation_id>/delete", methods=["POST"])
def delete_allocation(allocation_id):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM Allocation WHERE alloc_id = ?", (allocation_id,))
        if cur.rowcount == 0:
            flash("Assignment not found.")
        else:
            conn.commit()
            flash("Assignment deleted.")
    except sqlite3.Error as err:
        conn.rollback()
        flash(humanize_db_error(err))
    finally:
        cur.close()
        conn.close()

    exam_id = request.form.get("exam_id", "").strip()
    if exam_id.isdigit():
        return redirect(url_for("allocation_list", exam_id=exam_id))
    return redirect(url_for("allocation_list"))


@app.route("/allocation/print")
def allocation_print():
    selected_exam_id = request.args.get("exam_id", "").strip()
    if not selected_exam_id or not selected_exam_id.isdigit():
        flash("Choose an exam before opening the print view.")
        return redirect(url_for("allocation_list"))

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT exam_id, exam_name, exam_date, exam_time FROM Exam WHERE exam_id = ?",
            (int(selected_exam_id),),
        )
        exam = cur.fetchone()
        if exam is None:
            flash("Selected exam does not exist.")
            return redirect(url_for("allocation_list"))

        cur.execute(
            """
            SELECT h.hall_name, a.seat_no, s.reg_no, s.name, s.department
            FROM Allocation a
            JOIN Students s ON a.reg_no = s.reg_no
            JOIN Halls h ON a.hall_id = h.hall_id
            WHERE a.exam_id = ?
            ORDER BY h.hall_name, a.seat_no, s.reg_no
            """,
            (int(selected_exam_id),),
        )
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    hall_sections = []
    current_hall = None
    hall_rows = []
    hall_department_counts = {}

    for row in rows:
        if current_hall != row["hall_name"]:
            if current_hall is not None:
                hall_sections.append(
                    {
                        "hall_name": current_hall,
                        "rows": hall_rows,
                        "department_counts": sorted(hall_department_counts.items()),
                    }
                )
            current_hall = row["hall_name"]
            hall_rows = []
            hall_department_counts = {}
        hall_rows.append(row)
        hall_department_counts[row["department"]] = hall_department_counts.get(row["department"], 0) + 1

    if current_hall is not None:
        hall_sections.append(
            {
                "hall_name": current_hall,
                "rows": hall_rows,
                "department_counts": sorted(hall_department_counts.items()),
            }
        )

    return render_template("allocation_print.html", exam=exam, hall_sections=hall_sections)


if __name__ == "__main__":
    run_app(host=os.getenv("HOST", "0.0.0.0"))
