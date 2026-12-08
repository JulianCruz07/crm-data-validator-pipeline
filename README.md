# CRM Data Validator Pipeline

A lightweight Python ETL and data-hygiene pipeline built to clean, validate, and deduplicate raw CRM CSV exports (such as Salesforce or GoHighLevel) before loading them into a relational database.

## Why I Built This
After 5+ years in bilingual Sales Operations and Logistics, I repeatedly saw how malformed emails, inconsistent phone formats, and duplicate leads break CRM reporting and automation workflows. This project automates that validation step using pure Python, regular expressions, SQLite, and `pytest`.

## Features
- **Email & E.164 Phone Validation:** Normalizes phone formatting and validates addresses and international numbers using regex.
- **Deduplication & Quarantine:** Detects duplicate emails (case-insensitive) and isolates invalid records into `quarantined_leads.csv` with explicit error reasons (`invalid_email`, `invalid_e164_phone`, `duplicate_email`).
- **Parameterized SQLite Loading:** Inserts clean records safely into `crm_leads.db` using parameterized SQL queries.
- **Automated Test Suite:** Verified with `pytest` unit and integration tests.

## Quick Start
```bash
# 1. Create and activate a virtual environment (optional)
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 2. Install test runner
pip install pytest

# 3. Run the ETL pipeline on sample data
python validator.py

# 4. Run automated tests
pytest -v
```

## Project Structure
- `validator.py` — Core validation, normalization, quarantine, and SQLite loading logic.
- `test_validator.py` — Automated `pytest` suite covering normalization, edge cases, duplicates, and database output.
- `sample_crm_export.csv` — Sample raw CRM export with valid, malformed, and duplicate rows.
