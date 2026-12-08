import csv
import sqlite3
from pathlib import Path
from validator import normalize_phone, run_pipeline, validate_row


def test_normalize_phone_strips_formatting():
    assert normalize_phone(" +1 (305) 555-0199 ") == "+13055550199"
    assert normalize_phone("0057 304-341-7058") == "+573043417058"


def test_validate_row_accepts_valid_lead():
    ok, clean, reason = validate_row(
        {
            "lead_id": "L-101",
            "full_name": "Ana Gomez",
            "email": "ANA.Gomez@Example.COM ",
            "phone": "+57 300 123 4567",
            "company": "Acme Logistics",
        }
    )
    assert ok is True
    assert reason == ""
    assert clean["email"] == "ana.gomez@example.com"
    assert clean["phone"] == "+573001234567"


def test_validate_row_rejects_bad_email_and_phone():
    ok_email, _, reason_email = validate_row(
        {
            "lead_id": "L-102",
            "full_name": "John Doe",
            "email": "invalid-email",
            "phone": "+13055550199",
            "company": "Test Co",
        }
    )
    assert ok_email is False
    assert reason_email == "invalid_email"

    ok_phone, _, reason_phone = validate_row(
        {
            "lead_id": "L-103",
            "full_name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "305-555-0199",
            "company": "Test Co",
        }
    )
    assert ok_phone is False
    assert reason_phone == "invalid_e164_phone"


def test_run_pipeline_loads_clean_and_quarantines_invalid_and_duplicates(tmp_path: Path):
    csv_file = tmp_path / "leads.csv"
    db_file = tmp_path / "leads.db"
    quarantine_file = tmp_path / "quarantine.csv"

    with csv_file.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["lead_id", "full_name", "email", "phone", "company"]
        )
        writer.writeheader()
        writer.writerow(
            {
                "lead_id": "1",
                "full_name": "Carlos Ruiz",
                "email": "carlos@example.com",
                "phone": "+573001112233",
                "company": "Bogota Tech",
            }
        )
        writer.writerow(
            {
                "lead_id": "2",
                "full_name": "Carlos Duplicate",
                "email": "CARLOS@example.com",
                "phone": "+573001112233",
                "company": "Bogota Tech",
            }
        )
        writer.writerow(
            {
                "lead_id": "3",
                "full_name": "Bad Lead",
                "email": "bad_email",
                "phone": "+13055550100",
                "company": "No Mail",
            }
        )

    stats = run_pipeline(csv_file, db_file, quarantine_file)
    assert stats == {"total": 3, "loaded": 1, "quarantined": 2}

    conn = sqlite3.connect(db_file)
    rows = conn.execute("SELECT lead_id, email FROM clean_leads").fetchall()
    conn.close()
    assert rows == [("1", "carlos@example.com")]

    with quarantine_file.open("r", encoding="utf-8") as qf:
        q_rows = list(csv.DictReader(qf))
    assert len(q_rows) == 2
    assert q_rows[0]["quarantine_reason"] == "duplicate_email"
    assert q_rows[1]["quarantine_reason"] == "invalid_email"
