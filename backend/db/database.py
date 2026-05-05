"""Database layer — SQLite for claims, ChromaDB for vector search."""

import json
import sqlite3
from datetime import datetime
from typing import Optional
from uuid import UUID

from backend.config import DATABASE_PATH
from backend.models.claims import Claim


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DATABASE_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS claims (
            id TEXT PRIMARY KEY,
            form_type TEXT DEFAULT 'unknown',
            status TEXT DEFAULT 'uploaded',
            patient_info TEXT DEFAULT '{}',
            provider_info TEXT DEFAULT '{}',
            insurance_info TEXT DEFAULT '{}',
            diagnosis_codes TEXT DEFAULT '[]',
            procedure_lines TEXT DEFAULT '[]',
            total_charge REAL DEFAULT 0.0,
            amount_paid REAL DEFAULT 0.0,
            balance_due REAL DEFAULT 0.0,
            validation_issues TEXT DEFAULT '[]',
            ocr_raw_text TEXT DEFAULT '',
            original_filename TEXT DEFAULT '',
            file_path TEXT DEFAULT '',
            created_at TEXT,
            updated_at TEXT
        );
    """)
    conn.commit()
    conn.close()


def _row_to_claim(row: sqlite3.Row) -> Claim:
    """Deserialize a DB row into a Claim model."""
    return Claim(
        id=UUID(row["id"]),
        form_type=row["form_type"],
        status=row["status"],
        patient_info=json.loads(row["patient_info"]),
        provider_info=json.loads(row["provider_info"]),
        insurance_info=json.loads(row["insurance_info"]),
        diagnosis_codes=json.loads(row["diagnosis_codes"]),
        procedure_lines=json.loads(row["procedure_lines"]),
        total_charge=row["total_charge"],
        amount_paid=row["amount_paid"],
        balance_due=row["balance_due"],
        validation_issues=json.loads(row["validation_issues"]),
        ocr_raw_text=row["ocr_raw_text"],
        original_filename=row["original_filename"],
        file_path=row["file_path"],
        created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else datetime.utcnow(),
        updated_at=datetime.fromisoformat(row["updated_at"]) if row["updated_at"] else datetime.utcnow(),
    )


def save_claim(claim: Claim) -> Claim:
    conn = get_connection()
    conn.execute(
        """
        INSERT OR REPLACE INTO claims
        (id, form_type, status, patient_info, provider_info, insurance_info,
         diagnosis_codes, procedure_lines, total_charge, amount_paid, balance_due,
         validation_issues, ocr_raw_text, original_filename, file_path,
         created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(claim.id), claim.form_type, claim.status,
            json.dumps(claim.patient_info.model_dump(), default=str),
            json.dumps(claim.provider_info.model_dump(), default=str),
            json.dumps(claim.insurance_info.model_dump(), default=str),
            json.dumps([d.model_dump() for d in claim.diagnosis_codes], default=str),
            json.dumps([p.model_dump() for p in claim.procedure_lines], default=str),
            claim.total_charge, claim.amount_paid, claim.balance_due,
            json.dumps([v.model_dump() for v in claim.validation_issues], default=str),
            claim.ocr_raw_text, claim.original_filename, claim.file_path,
            claim.created_at.isoformat(), claim.updated_at.isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    return claim


def get_claim(claim_id: UUID) -> Optional[Claim]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM claims WHERE id = ?", (str(claim_id),)).fetchone()
    conn.close()
    if row is None:
        return None
    return _row_to_claim(row)


def list_claims(limit: int = 50, offset: int = 0) -> list[Claim]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM claims ORDER BY updated_at DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    conn.close()
    return [_row_to_claim(r) for r in rows]


def delete_claim(claim_id: UUID) -> bool:
    conn = get_connection()
    cursor = conn.execute("DELETE FROM claims WHERE id = ?", (str(claim_id),))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted
