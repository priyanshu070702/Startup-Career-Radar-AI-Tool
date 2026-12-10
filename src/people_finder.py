import json
import re
import urllib.parse
from pathlib import Path
from typing import Dict, List, Tuple

from .models import ContactPerson, Startup


def parse_founders(founders_raw: str) -> List[str]:
    if not founders_raw:
        return []
    cleaned = re.sub(r"\+\s*(?:\d+|team|1|2|3|4)", "", founders_raw, flags=re.I)
    parts = [p.strip(" ,;") for p in cleaned.split(";")]
    return [p for p in parts if p and len(p) >= 3 and p.lower() != "team"]


def build_linkedin_search_urls(company: str) -> Tuple[str, str]:
    hr_q = urllib.parse.quote(f"{company} HR Talent Acquisition Recruiter")
    eng_q = urllib.parse.quote(f"{company} Engineering Manager Software Engineer")
    return (
        f"https://www.linkedin.com/search/results/people/?keywords={hr_q}",
        f"https://www.linkedin.com/search/results/people/?keywords={eng_q}",
    )


def build_person_linkedin_search_url(name: str, company: str) -> str:
    q = urllib.parse.quote(f"{name} {company}")
    return f"https://www.linkedin.com/search/results/people/?keywords={q}"


def suggest_corporate_email(name: str, domain: str) -> str:
    if not name or not domain:
        return ""
    tokens = [re.sub(r"[^a-z]", "", t.lower()) for t in name.split()]
    tokens = [t for t in tokens if len(t) >= 2]
    if not tokens:
        return ""
    return f"{tokens[0]}@{domain}"


def load_known_people(path: Path) -> Dict[str, List[Dict]]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def find_contacts_for_startup(
    startup: Startup,
    public_emails: List[str],
    known_people_map: Dict[str, List[Dict]] = None,
) -> List[ContactPerson]:
    contacts: List[ContactPerson] = []
    domain = urllib.parse.urlparse(startup.base_url).netloc.replace("www.", "") if startup.base_url else ""
    best_public_email = public_emails[0] if public_emails else ""

    # 1. Verified public recruiting inbox if scraped from the company site
    if best_public_email:
        contacts.append(
            ContactPerson(
                company=startup.company,
                name=f"{startup.company} Recruiting Team",
                role="Careers / Public Hiring Email",
                category="HR / Talent",
                linkedin_url="",
                email=best_public_email,
                email_status="verified_public",
                source="company_website",
            )
        )

    # 2. Curated / web-discovered HR, Talent Acquisition & Engineering leaders
    for kp in (known_people_map or {}).get(startup.company, []):
        name = kp["name"]
        email_val = kp.get("email") or suggest_corporate_email(name, domain)
        email_stat = kp.get("email_status") or ("suggested_pattern" if email_val else "none")
        if email_stat == "verified_public" and any(c.email == email_val for c in contacts):
            continue
        li_url = kp.get("linkedin_url") or build_person_linkedin_search_url(name, startup.company)
        contacts.append(
            ContactPerson(
                company=startup.company,
                name=name,
                role=kp.get("role", "HR / Talent"),
                category=kp.get("category", "HR / Talent"),
                linkedin_url=li_url,
                email=email_val,
                email_status=email_stat,
                source="web_research",
            )
        )

    # 3. Founders from the startups sheet (with 1-click LinkedIn profile search link)
    for founder in parse_founders(startup.founders)[:2]:
        if any(c.name.lower() == founder.lower() for c in contacts):
            continue
        email_val = suggest_corporate_email(founder, domain)
        contacts.append(
            ContactPerson(
                company=startup.company,
                name=founder,
                role="Founder / Co-Founder",
                category="Founder",
                linkedin_url=build_person_linkedin_search_url(founder, startup.company),
                email=email_val,
                email_status="suggested_pattern" if email_val else "none",
                source="startup_sheet",
            )
        )

    # 4. Fallback HR/Hiring Team entry if neither public email nor contacts exist
    if not contacts:
        fallback_email = f"careers@{domain}" if domain else ""
        hr_url, _ = build_linkedin_search_urls(startup.company)
        contacts.append(
            ContactPerson(
                company=startup.company,
                name=f"{startup.company} Hiring Team",
                role="Talent Acquisition / Engineering",
                category="HR / Talent",
                linkedin_url=hr_url,
                email=fallback_email,
                email_status="suggested_pattern" if fallback_email else "none",
                source="fallback",
            )
        )

    return contacts
