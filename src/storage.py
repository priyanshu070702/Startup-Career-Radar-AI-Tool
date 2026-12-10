import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import ContactPerson, JobOpening, OutreachBundle, Startup


class RadarStorage:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS startups (
                    company TEXT PRIMARY KEY,
                    city TEXT,
                    locality TEXT,
                    domain TEXT,
                    total_funding_m TEXT,
                    latest_stage TEXT,
                    team_size TEXT,
                    founders TEXT,
                    what_they_do TEXT,
                    website TEXT,
                    career_page_url TEXT,
                    ats_provider TEXT,
                    scan_status TEXT,
                    public_emails TEXT,
                    last_scanned_at TEXT
                );

                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company TEXT NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL UNIQUE,
                    location TEXT,
                    department TEXT,
                    ats_provider TEXT,
                    career_page_url TEXT,
                    match_score REAL,
                    matched_track_id TEXT,
                    matched_track_name TEXT,
                    doc_type TEXT,
                    doc_filename TEXT,
                    matching_skills TEXT,
                    fit_reason TEXT,
                    status TEXT DEFAULT 'NEW',
                    first_seen_at TEXT,
                    last_seen_at TEXT
                );

                CREATE TABLE IF NOT EXISTS contacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company TEXT NOT NULL,
                    name TEXT NOT NULL,
                    role TEXT,
                    category TEXT,
                    linkedin_url TEXT,
                    email TEXT,
                    email_status TEXT,
                    source TEXT,
                    updated_at TEXT,
                    UNIQUE(company, name, role)
                );

                CREATE TABLE IF NOT EXISTS outreach_drafts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company TEXT NOT NULL,
                    contact_name TEXT NOT NULL,
                    contact_role TEXT,
                    contact_category TEXT,
                    linkedin_url TEXT,
                    email_to TEXT,
                    email_status TEXT,
                    role_title TEXT,
                    job_url TEXT,
                    doc_type TEXT,
                    doc_filename TEXT,
                    connection_note TEXT,
                    alternative_note TEXT,
                    followup_message TEXT,
                    email_subject TEXT,
                    email_body TEXT,
                    eml_path TEXT,
                    linkedin_search_hr_url TEXT,
                    linkedin_search_eng_url TEXT,
                    draft_status TEXT DEFAULT 'READY',
                    updated_at TEXT,
                    UNIQUE(company, contact_name, role_title)
                );

                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_at TEXT,
                    startups_total INTEGER,
                    career_pages_found INTEGER,
                    jobs_matched INTEGER,
                    new_jobs INTEGER,
                    contacts_found INTEGER,
                    drafts_generated INTEGER
                );
                """
            )

    def upsert_startup_scan(
        self,
        startup: Startup,
        career_page_url: str,
        ats_provider: str,
        scan_status: str,
        public_emails: List[str],
    ) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO startups (
                    company, city, locality, domain, total_funding_m, latest_stage,
                    team_size, founders, what_they_do, website, career_page_url,
                    ats_provider, scan_status, public_emails, last_scanned_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(company) DO UPDATE SET
                    city=excluded.city,
                    locality=excluded.locality,
                    domain=excluded.domain,
                    total_funding_m=excluded.total_funding_m,
                    latest_stage=excluded.latest_stage,
                    team_size=excluded.team_size,
                    founders=excluded.founders,
                    what_they_do=excluded.what_they_do,
                    website=excluded.website,
                    career_page_url=CASE WHEN excluded.career_page_url != '' THEN excluded.career_page_url ELSE startups.career_page_url END,
                    ats_provider=excluded.ats_provider,
                    scan_status=excluded.scan_status,
                    public_emails=excluded.public_emails,
                    last_scanned_at=excluded.last_scanned_at
                """,
                (
                    startup.company,
                    startup.city,
                    startup.locality,
                    startup.domain,
                    startup.total_funding_m,
                    startup.latest_stage,
                    startup.team_size,
                    startup.founders,
                    startup.what_they_do,
                    startup.website,
                    career_page_url,
                    ats_provider,
                    scan_status,
                    json.dumps(public_emails),
                    now,
                ),
            )

    def upsert_job(self, job: JobOpening) -> bool:
        """Returns True if job is newly discovered."""
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as conn:
            row = conn.execute("SELECT id, status FROM jobs WHERE url = ?", (job.url,)).fetchone()
            is_new = row is None
            if is_new:
                conn.execute(
                    """
                    INSERT INTO jobs (
                        company, title, url, location, department, ats_provider,
                        career_page_url, match_score, matched_track_id, matched_track_name,
                        doc_type, doc_filename, matching_skills, fit_reason,
                        status, first_seen_at, last_seen_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'NEW', ?, ?)
                    """,
                    (
                        job.company, job.title, job.url, job.location, job.department,
                        job.ats_provider, job.career_page_url, job.match_score,
                        job.matched_track_id, job.matched_track_name, job.doc_type,
                        job.doc_filename, json.dumps(job.matching_skills),
                        job.fit_reason, now, now,
                    ),
                )
            else:
                conn.execute(
                    """
                    UPDATE jobs SET
                        title=?, location=?, department=?, match_score=?,
                        matched_track_id=?, matched_track_name=?, doc_type=?,
                        doc_filename=?, matching_skills=?, fit_reason=?, last_seen_at=?
                    WHERE url=?
                    """,
                    (
                        job.title, job.location, job.department, job.match_score,
                        job.matched_track_id, job.matched_track_name, job.doc_type,
                        job.doc_filename, json.dumps(job.matching_skills),
                        job.fit_reason, now, job.url,
                    ),
                )
                job.status = row["status"]
            job.is_new = is_new
            return is_new

    def upsert_contact(self, c: ContactPerson) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO contacts (
                    company, name, role, category, linkedin_url, email,
                    email_status, source, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(company, name, role) DO UPDATE SET
                    category=excluded.category,
                    linkedin_url=CASE WHEN excluded.linkedin_url != '' THEN excluded.linkedin_url ELSE contacts.linkedin_url END,
                    email=CASE WHEN excluded.email != '' THEN excluded.email ELSE contacts.email END,
                    email_status=CASE WHEN excluded.email != '' THEN excluded.email_status ELSE contacts.email_status END,
                    source=excluded.source,
                    updated_at=excluded.updated_at
                """,
                (
                    c.company, c.name, c.role, c.category, c.linkedin_url,
                    c.email, c.email_status, c.source, now,
                ),
            )

    def upsert_outreach(self, b: OutreachBundle) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO outreach_drafts (
                    company, contact_name, contact_role, contact_category,
                    linkedin_url, email_to, email_status, role_title, job_url,
                    doc_type, doc_filename, connection_note, alternative_note,
                    followup_message, email_subject, email_body, eml_path,
                    linkedin_search_hr_url, linkedin_search_eng_url, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(company, contact_name, role_title) DO UPDATE SET
                    contact_role=excluded.contact_role,
                    contact_category=excluded.contact_category,
                    linkedin_url=CASE WHEN excluded.linkedin_url != '' THEN excluded.linkedin_url ELSE outreach_drafts.linkedin_url END,
                    email_to=CASE WHEN excluded.email_to != '' THEN excluded.email_to ELSE outreach_drafts.email_to END,
                    email_status=excluded.email_status,
                    job_url=excluded.job_url,
                    doc_type=excluded.doc_type,
                    doc_filename=excluded.doc_filename,
                    connection_note=excluded.connection_note,
                    alternative_note=excluded.alternative_note,
                    followup_message=excluded.followup_message,
                    email_subject=excluded.email_subject,
                    email_body=excluded.email_body,
                    eml_path=excluded.eml_path,
                    linkedin_search_hr_url=excluded.linkedin_search_hr_url,
                    linkedin_search_eng_url=excluded.linkedin_search_eng_url,
                    updated_at=excluded.updated_at
                """,
                (
                    b.company, b.contact_name, b.contact_role, b.contact_category,
                    b.linkedin_url, b.email_to, b.email_status, b.role_title, b.job_url,
                    b.doc_type, b.doc_filename, b.connection_note, b.alternative_note,
                    b.followup_message, b.email_subject, b.email_body, b.eml_path,
                    b.linkedin_search_hr_url, b.linkedin_search_eng_url, now,
                ),
            )

    def log_run(
        self,
        startups_total: int,
        career_pages_found: int,
        jobs_matched: int,
        new_jobs: int,
        contacts_found: int,
        drafts_generated: int,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO runs (
                    run_at, startups_total, career_pages_found, jobs_matched,
                    new_jobs, contacts_found, drafts_generated
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now().isoformat(timespec="seconds"),
                    startups_total, career_pages_found, jobs_matched,
                    new_jobs, contacts_found, drafts_generated,
                ),
            )

    def update_job_status(self, job_url: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE jobs SET status=? WHERE url=?", (status, job_url))

    def update_draft_status(self, company: str, contact_name: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE outreach_drafts SET draft_status=? WHERE company=? AND contact_name=?",
                (status, company, contact_name),
            )

    def fetch_dashboard_payload(self) -> Dict[str, Any]:
        with self._connect() as conn:
            startups = [dict(r) for r in conn.execute("SELECT * FROM startups ORDER BY company").fetchall()]
            jobs = [dict(r) for r in conn.execute("SELECT * FROM jobs ORDER BY match_score DESC, company").fetchall()]
            contacts = [dict(r) for r in conn.execute("SELECT * FROM contacts ORDER BY company, category").fetchall()]
            drafts = [dict(r) for r in conn.execute("SELECT * FROM outreach_drafts ORDER BY company, id").fetchall()]
            last_run = conn.execute("SELECT * FROM runs ORDER BY id DESC LIMIT 1").fetchone()

        for s in startups:
            try:
                s["public_emails"] = json.loads(s.get("public_emails") or "[]")
            except Exception:
                s["public_emails"] = []
        for j in jobs:
            try:
                j["matching_skills"] = json.loads(j.get("matching_skills") or "[]")
            except Exception:
                j["matching_skills"] = []

        return {
            "startups": startups,
            "jobs": jobs,
            "contacts": contacts,
            "drafts": drafts,
            "last_run": dict(last_run) if last_run else None,
        }
