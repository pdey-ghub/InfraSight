
import sqlite3
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "infrasight.db"

VALID_STATUSES = ["Pending", "In Progress", "Resolved"]

DEFECT_CATEGORIES = {
    "Peeling": ("Performance", "Low"),
    "Major Crack": ("Structural", "High"),
    "Minor Crack": ("Structural", "Medium"),
    "Crack": ("Structural", "High"),
    "Spalling": ("Structural", "High"),
    "Algae": ("Performance", "Medium")
}


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_code TEXT UNIQUE,
            name TEXT NOT NULL,
            location TEXT NOT NULL,
            defect_type TEXT NOT NULL,
            description TEXT NOT NULL,
            image_filename TEXT,
            category TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            confidence REAL,
            detection_json TEXT,
            created_at TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


def create_complaint(
    name,
    location,
    defect_type,
    description,
    image_filename=None,
    confidence=None,
    detection_json=None
):
    if defect_type not in DEFECT_CATEGORIES:
        raise ValueError("Invalid defect type")

    category, priority = DEFECT_CATEGORIES[defect_type]

    connection = get_connection()
    cursor = connection.cursor()

    try:
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO complaints (
                name,
                location,
                defect_type,
                description,
                image_filename,
                category,
                priority,
                status,
                confidence,
                detection_json,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name,
            location,
            defect_type,
            description,
            image_filename,
            category,
            priority,
            "Pending",
            confidence,
            detection_json,
            created_at
        ))

        complaint_id = cursor.lastrowid
        complaint_code = f"INF-{100 + complaint_id}"

        cursor.execute("""
            UPDATE complaints
            SET complaint_code = ?
            WHERE id = ?
        """, (complaint_code, complaint_id))

        connection.commit()

        return get_complaint(complaint_code)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_complaints(status=None, category=None, priority=None):
    connection = get_connection()

    query = "SELECT * FROM complaints WHERE 1=1"
    parameters = []

    if status:
        query += " AND status = ?"
        parameters.append(status)

    if category:
        query += " AND category = ?"
        parameters.append(category)

    if priority:
        query += " AND priority = ?"
        parameters.append(priority)

    query += " ORDER BY id DESC"

    rows = connection.execute(query, parameters).fetchall()
    connection.close()

    return [dict(row) for row in rows]


def get_complaint(complaint_code):
    connection = get_connection()

    row = connection.execute("""
        SELECT * FROM complaints
        WHERE complaint_code = ?
    """, (complaint_code,)).fetchone()

    connection.close()

    return dict(row) if row else None


def update_status(complaint_code, new_status):
    if new_status not in VALID_STATUSES:
        raise ValueError("Invalid complaint status")

    connection = get_connection()

    cursor = connection.execute("""
        UPDATE complaints
        SET status = ?
        WHERE complaint_code = ?
    """, (new_status, complaint_code))

    connection.commit()
    updated = cursor.rowcount > 0
    connection.close()

    if updated:
        return get_complaint(complaint_code)

    return None


def get_dashboard_stats():
    connection = get_connection()

    rows = connection.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
            SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress,
            SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END) AS resolved
        FROM complaints
    """).fetchone()

    connection.close()

    return {
        "total": rows["total"] or 0,
        "pending": rows["pending"] or 0,
        "in_progress": rows["in_progress"] or 0,
        "resolved": rows["resolved"] or 0
    }


init_db()
