import imaplib
import json
import re
import ssl
import time
from email.message import EmailMessage
from pathlib import Path
from typing import Dict, List, Optional

from .models import ContactPerson, JobOpening, OutreachBundle, Startup
from .people_finder import build_linkedin_search_urls


def _safe_filename(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")[:80]


def _shorten(text: str, max_len: int) -> str:
    t = " ".join((text or "").split())
    if len(t) <= max_len:
        return t
    return t[: max_len - 1].rstrip(" ,;:-") + "…"


class OutreachGenerator:
    def __init__(self, profile_path: Path, templates_path: Path, drafts_dir: Path):
        with open(profile_path, "r", encoding="utf-8") as f:
            self.profile = json.load(f)
        with open(templates_path, "r", encoding="utf-8") as f:
            self.templates = json.load(f)
        self.drafts_dir = drafts_dir
        self.drafts_dir.mkdir(parents=True, exist_ok=True)
        self.track_map = {t["id"]: t for t in self.profile["tracks"]}

    def _default_track_for_startup(self, startup: Startup) -> Dict:
        dom = f"{startup.domain} {startup.what_they_do}".lower()
        if any(k in dom for k in ("ai", "llm", "agent", "voice", "vision", "foundation", "model")):
            return self.track_map["ai_engineer"]
        return self.track_map["backend_engineer"]

    def build_bundle(
        self,
        startup: Startup,
        contact: ContactPerson,
        top_job: Optional[JobOpening],
        write_eml: bool = True,
    ) -> OutreachBundle:
        cand = self.profile["candidate"]
        track = self.track_map.get(top_job.matched_track_id, None) if top_job else None
        if track is None:
            track = self._default_track_for_startup(startup)

        track_short_map = {
            "ai_engineer": "AI/GenAI",
            "backend_engineer": "Backend/Java/Python",
            "frontend_engineer": "Frontend/React/Next.js",
        }
        track_short = track_short_map.get(track["id"], "SWE")

        role_title = top_job.title if top_job else f"{track['name']} (General / Upcoming)"
        job_url = top_job.url if top_job else (startup.base_url or "")
        job_location = (top_job.location if top_job and top_job.location else startup.city) or "India"
        doc_type = top_job.doc_type if top_job else track["doc_type"]
        doc_filename = top_job.doc_filename if top_job else track["doc_filename"]
        skills = top_job.matching_skills[:5] if (top_job and top_job.matching_skills) else track["primary_skills"][:5]
        top_skills = ", ".join(skills)

        # Contact first name
        if "Recruiting Team" in contact.name or "Hiring Team" in contact.name:
            first_name = "there"
            recipient_greeting = f"{startup.company} Recruiting Team"
        else:
            first_name = contact.name.split()[0]
            recipient_greeting = first_name

        domain_short = _shorten(startup.domain or "tech", 24)
        what_short = _shorten(startup.what_they_do or startup.domain, 70)

        # 1. Connection Request Note strictly <= 200 characters
        conn_tmpl = self.templates["linkedin_connection_note"]["template"]
        conn_note = conn_tmpl.format(
            first_name=first_name,
            track_short=track_short,
            company=startup.company,
            domain_short=domain_short,
        )
        if len(conn_note) > 200:
            # Progressively compact to guarantee <= 200 chars
            conn_note = (
                f"Hi {first_name}, I'm an SDE-2 ({track_short}, 2.5+ YOE). "
                f"{startup.company}'s work in {domain_short} stood out to me — would love to connect and learn from your journey!"
            )
        if len(conn_note) > 200:
            conn_note = conn_note[:197].rstrip() + "..."

        # 2. Alternative Note
        alt_note = self.templates["linkedin_alternative_note"]["template"].format(
            first_name=first_name,
            company=startup.company,
            domain_short=domain_short,
            what_they_do_short=what_short,
            track_name=track["name"],
            candidate_name=cand["name"],
        )

        # 3. Follow-up Message
        followup = self.templates["linkedin_followup_message"]["template"].format(
            first_name=first_name,
            candidate_name=cand["name"],
            current_company=cand["current_company"],
            education=cand["education"],
            top_skills=top_skills,
            company=startup.company,
            domain=startup.domain,
            what_they_do_short=what_short,
            role_title=role_title,
            track_name=track["name"],
            doc_type=doc_type,
            resume_link=cand["resume_link"],
            linkedin=cand["linkedin"],
            github=cand["github"],
        )

        # 4. Email Referral Draft
        subject = self.templates["email_referral_draft"]["subject_template"].format(
            role_title=role_title,
            company=startup.company,
            candidate_name=cand["name"],
            current_company=cand["current_company"],
        )
        body = self.templates["email_referral_draft"]["body_template"].format(
            recipient_greeting=recipient_greeting,
            candidate_name=cand["name"],
            current_company=cand["current_company"],
            top_skills=top_skills,
            company=startup.company,
            domain=startup.domain,
            what_they_do=startup.what_they_do or startup.domain,
            role_title=role_title,
            job_location=job_location,
            track_hook=track["short_hook"],
            doc_type=doc_type,
            job_url=job_url or startup.base_url,
            resume_link=cand["resume_link"],
            linkedin=cand["linkedin"],
            github=cand["github"],
            phone=cand["phone"],
            candidate_email=cand["email"],
        )

        eml_path_str = ""
        if write_eml:
            fname = f"{_safe_filename(startup.company)}__{_safe_filename(contact.name)}.eml"
            eml_path = self.drafts_dir / fname
            msg = EmailMessage()
            msg["From"] = f"{cand['name']} <{cand['email']}>"
            if contact.email:
                msg["To"] = contact.email
            msg["Subject"] = subject
            msg["X-Unsent"] = "1"
            msg.set_content(body)
            eml_path.write_bytes(msg.as_bytes())
            eml_path_str = str(eml_path)

        hr_search, eng_search = build_linkedin_search_urls(startup.company)

        return OutreachBundle(
            company=startup.company,
            contact_name=contact.name,
            contact_role=contact.role,
            contact_category=contact.category,
            linkedin_url=contact.linkedin_url,
            email_to=contact.email,
            email_status=contact.email_status,
            role_title=role_title,
            job_url=job_url,
            doc_type=doc_type,
            doc_filename=doc_filename,
            connection_note=conn_note,
            connection_note_len=len(conn_note),
            alternative_note=alt_note,
            followup_message=followup,
            email_subject=subject,
            email_body=body,
            eml_path=eml_path_str,
            linkedin_search_hr_url=hr_search,
            linkedin_search_eng_url=eng_search,
        )


def sync_drafts_to_gmail_imap(
    drafts: List[Dict],
    sender_email: str,
    app_password: str,
    only_verified_or_has_email: bool = True,
    limit: int = 30,
    storage=None,
) -> int:
    """Append unsynced drafts into [Gmail]/Drafts without duplicating existing subjects."""
    created = 0
    ctx = ssl._create_unverified_context()
    with imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=ctx) as imap:
        imap.login(sender_email, app_password)
        imap.select('"[Gmail]/Drafts"', readonly=True)
        existing_subjects = set()
        typ, data = imap.search(None, "ALL")
        if typ == "OK" and data and data[0]:
            ids = data[0].split()[-100:]
            if ids:
                _, hdrs = imap.fetch(b",".join(ids), "(BODY.PEEK[HEADER.FIELDS (SUBJECT)])")
                for item in hdrs:
                    if isinstance(item, tuple):
                        raw_hdr = item[1].decode("utf-8", errors="replace")
                        existing_subjects.add(raw_hdr.lower())

        for d in drafts:
            if created >= limit:
                break
            if d.get("draft_status") == "SYNCED":
                continue
            to_addr = (d.get("email_to") or "").strip()
            if only_verified_or_has_email and not to_addr:
                continue
            subj = d["email_subject"]
            if subj[:45].lower() in "\n".join(existing_subjects):
                if storage:
                    storage.update_draft_status(d["company"], d["contact_name"], "SYNCED")
                continue
            msg = EmailMessage()
            msg["From"] = sender_email
            if to_addr:
                msg["To"] = to_addr
            msg["Subject"] = subj
            msg.set_content(d["email_body"])
            imap.append('"[Gmail]/Drafts"', "\\Draft", imaplib.Time2Internaldate(time.time()), msg.as_bytes())
            if storage:
                storage.update_draft_status(d["company"], d["contact_name"], "SYNCED")
            created += 1
    return created
