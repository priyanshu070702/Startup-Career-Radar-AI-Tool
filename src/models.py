from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Startup:
    company: str
    city: str
    locality: str
    domain: str
    total_funding_m: str
    funding_approx: str
    latest_stage: str
    last_round: str
    team_size: str
    founded: str
    founders: str
    what_they_do: str
    website: str

    @property
    def slug(self) -> str:
        return "".join(c.lower() if c.isalnum() else "-" for c in self.company).strip("-")

    @property
    def base_url(self) -> str:
        w = (self.website or "").strip()
        if not w:
            return ""
        if w.startswith("http://") or w.startswith("https://"):
            return w.rstrip("/")
        return f"https://{w.rstrip('/')}"


@dataclass
class JobOpening:
    company: str
    title: str
    url: str
    location: str = ""
    department: str = ""
    description: str = ""
    ats_provider: str = "custom"
    career_page_url: str = ""
    # Matching fields
    match_score: float = 0.0
    matched_track_id: str = ""
    matched_track_name: str = ""
    doc_type: str = ""
    doc_filename: str = ""
    matching_skills: List[str] = field(default_factory=list)
    fit_reason: str = ""
    is_new: bool = True
    status: str = "NEW"


@dataclass
class ContactPerson:
    company: str
    name: str
    role: str
    category: str  # "HR / Talent", "Founder", "Engineering Leader", "Team"
    linkedin_url: str = ""
    email: str = ""
    email_status: str = "none"  # "verified_public", "suggested_pattern", "none"
    source: str = ""


@dataclass
class OutreachBundle:
    company: str
    contact_name: str
    contact_role: str
    contact_category: str
    linkedin_url: str
    email_to: str
    email_status: str
    role_title: str
    job_url: str
    doc_type: str
    doc_filename: str
    connection_note: str
    connection_note_len: int
    alternative_note: str
    followup_message: str
    email_subject: str
    email_body: str
    eml_path: str = ""
    linkedin_search_hr_url: str = ""
    linkedin_search_eng_url: str = ""
