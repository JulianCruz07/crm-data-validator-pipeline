import csv
import re
import sqlite3
from pathlib import Path

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
E164_PHONE_RE = re.compile(r"^\+[1-9]\d{7,14}$")


def normalize_phone(raw_phone: str) -> str:
    """Strip formatting characters and preserve leading '+' for E.164 check."""
    cleaned = re.sub(r"[\s().-]", "", (raw_phone or "").strip())
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    return cleaned


def validate_row(row: dict[str, str]) -> tuple[bool, dict[str, str], str]:
    """Validate a single CRM lead row. Returns (is_valid, normalized_row, reason)."""
    lead_id = (row.get("lead_id") or "").strip()
    full_name = (row.get("full_name") or "").strip()
    email = (row.get("email") or "").strip().lower()
    phone = normalize_phone(row.get("phone") or "")
    company = (row.get("company") or "").strip()

    if not lead_id:
        return False, {}, "missing_lead_id"
    if not full_name:
        return False, {}, "missing_full_name"
    if not EMAIL_RE.match(email):
        return False, {}, "invalid_email"
    if not E164_PHONE_RE.match(phone):
        return False, {}, "invalid_e164_phone"

    return (
        True,
        {
            "lead_id": lead_id,
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "company": company,
        },
        "",
    )


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS clean_leads (
            lead_id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL,
            company TEXT
        )
        """
    )
    conn.commit()


def run_pipeline(csv_path: Path, db_path: Path, quarantine_path: Path) -> dict[str, int]:
    """Read raw CRM CSV, load valid unique rows to SQLite, and quarantine invalid rows."""
    conn = sqlite3.connect(db_path)
    init_db(conn)

    total = 0
    loaded = 0
    quarantined = 0
    seen_emails: set[str] = set()

    with csv_path.open("r", encoding="utf-8", newline="") as infile, quarantine_path.open(
        "w", encoding="utf-8", newline=""
    ) as qfile:
        reader = csv.DictReader(infile)
        fieldnames = list(reader.fieldnames or []) + ["quarantine_reason"]
        writer = csv.DictWriter(qfile, fieldnames=fieldnames)
        writer.writeheader()

        for row in reader:
            total += 1
            is_valid, clean, reason = validate_row(row)
            if not is_valid:
                row["quarantine_reason"] = reason
                writer.writerow(row)
                quarantined += 1
                continue

            if clean["email"] in seen_emails:
                row["quarantine_reason"] = "duplicate_email"
                writer.writerow(row)
                quarantined += 1
                continue

            seen_emails.add(clean["email"])
            conn.execute(
                """
                INSERT OR REPLACE INTO clean_leads (lead_id, full_name, email, phone, company)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    clean["lead_id"],
                    clean["full_name"],
                    clean["email"],
                    clean["phone"],
                    clean["company"],
                ),
            )
            loaded += 1

    conn.commit()
    conn.close()
    return {"total": total, "loaded": loaded, "quarantined": quarantined}


if __name__ == "__main__":
    base = Path(__file__).parent
    stats = run_pipeline(
        base / "sample_crm_export.csv",
        base / "crm_leads.db",
        base / "quarantined_leads.csv",
    )
    print(f"Pipeline finished: {stats}")
