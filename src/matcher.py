import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .models import JobOpening, Startup


EXCLUDE_TITLE_KEYWORDS = {
    "sales", "business development", "bdm", "account executive", "sdr", "bdr",
    "marketing", "growth marketing", "content writer", "copywriter", "seo",
    "human resources", "hrbp", "talent acquisition", "recruiter", "recruitment",
    "finance", "accountant", "chartered accountant", "legal", "counsel", "lawyer",
    "office manager", "admin", "receptionist", "telecaller", "customer support",
    "customer care", "operations executive", "field executive", "supply chain",
    "graphic designer", "video editor", "ui/ux designer", "product designer",
    "ux researcher", "brand manager", "pr manager", "social media", "facilities",
    "procurement", "warehouse", "delivery", "driver", "security guard",
}

SENIOR_DISQUALIFIERS = {
    "principal", "staff ", "distinguished", "fellow", "vp ", "vice president",
    "chief ", "cto", "ceo", "cpo", "director", "head of ", "architect",
    "avp", "associate vice president", "sr. manager", "engineering manager",
    "manager,", "manager -", "team lead", "tech lead", "lead engineer",
    "lead site", "sde3", "sde-3", "sde iii", "sde-iii", "software development engineer 3",
    "software engineer 3", "sde 3",
}

INTERN_ONLY_KEYWORDS = {"intern", "internship", "apprentice", "trainee", "campus"}

TECH_TITLE_SIGNALS = {
    "engineer", "developer", "sde", "software", "backend", "frontend", "full stack",
    "fullstack", "full-stack", "ai", "ml", "llm", "genai", "gen ai", "agentic",
    "python", "java", "react", "next.js", "typescript", "node", "golang", "go ",
    "platform", "systems", "cloud", "devops", "sre", "data engineer", "research",
    "applied scientist", "machine learning", "nlp", "computer vision", "rag",
    "robotics", "embedded", "firmware", "web", "mobile", "api", "founding engineer",
    "member of technical staff", "mts", "programmer", "architect",
}


class ProfileMatcher:
    def __init__(self, profile_path: Path):
        with open(profile_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.candidate = data["candidate"]
        self.bounds = data["experience_bounds"]
        self.tracks = data["tracks"]

    @staticmethod
    def _extract_min_exp_years(text: str) -> Optional[float]:
        patterns = [
            r"(\d+(?:\.\d+)?)\s*\+?\s*(?:to|-|–)\s*\d+(?:\.\d+)?\s*(?:years?|yrs?|full\s*time)",
            r"(?:minimum|min|at\s+least)\s+(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)",
            r"(\d+(?:\.\d+)?)\s*\+\s*(?:years?|yrs?|full\s*time)",
        ]
        found = []
        lower = text.lower()
        for pat in patterns:
            for m in re.finditer(pat, lower):
                try:
                    val = float(m.group(1))
                    if 0 <= val <= 20:
                        found.append(val)
                except ValueError:
                    pass
        return min(found) if found else None

    @staticmethod
    def _is_engineering_title(title: str) -> bool:
        t = title.lower().strip()
        if len(t) < 4 or len(t) > 140:
            return False
        for bad in EXCLUDE_TITLE_KEYWORDS:
            if bad in t:
                return False
        return any(sig in t for sig in TECH_TITLE_SIGNALS)

    def evaluate(self, job: JobOpening, startup: Optional[Startup] = None) -> Optional[JobOpening]:
        title_lower = job.title.lower()
        if not self._is_engineering_title(job.title):
            return None

        # Exclude director/staff/principal/intern-only roles for a 2.5 YOE SDE 2
        if any(s in title_lower for s in SENIOR_DISQUALIFIERS):
            return None
        if any(re.search(rf"\b{k}\b", title_lower) for k in INTERN_ONLY_KEYWORDS):
            return None

        combined_text = f"{job.title}\n{job.department}\n{job.description}"
        if startup:
            combined_text += f"\n{startup.domain} {startup.what_they_do}"

        min_exp = self._extract_min_exp_years(f"{job.title} {job.description}")
        max_allowed = float(self.bounds.get("disqualify_min_years_above", 4.0))
        if min_exp is not None and min_exp > max_allowed:
            return None

        best_score = -1.0
        best_track = None
        best_skills: List[str] = []
        best_reasons: List[str] = []

        for track in self.tracks:
            score = 0.0
            matched_skills: List[str] = []
            reasons: List[str] = []

            # 1. Title affinity (up to 42 pts)
            title_hits = [t for t in track["target_titles"] if t.lower() in title_lower]
            if title_hits:
                score += 40.0
                reasons.append(f"Title matches {title_hits[0]}")
            elif "founding engineer" in title_lower or "member of technical staff" in title_lower or "software engineer" in title_lower or "sde" in title_lower:
                score += 28.0
                reasons.append("Core SWE / Founding Engineer fit")
            elif any(w in title_lower for w in ["engineer", "developer"]):
                score += 18.0

            # 2. Primary skill overlap (up to 38 pts)
            text_lower = combined_text.lower()
            for sk in track["primary_skills"]:
                sk_l = sk.lower()
                pattern = rf"(?<!\w){re.escape(sk_l)}(?!\w)"
                if re.search(pattern, text_lower):
                    matched_skills.append(sk)
            prim_pts = min(38.0, len(matched_skills) * 7.5)
            score += prim_pts

            # 3. Secondary skills (up to 12 pts)
            sec_hits = []
            for sk in track["secondary_skills"]:
                sk_l = sk.lower()
                if re.search(rf"(?<!\w){re.escape(sk_l)}(?!\w)", text_lower):
                    sec_hits.append(sk)
            score += min(12.0, len(sec_hits) * 3.0)
            matched_skills.extend([s for s in sec_hits if s not in matched_skills])

            # 4. Experience calibration (up to 10 pts)
            if min_exp is not None:
                if 1.0 <= min_exp <= 3.5:
                    score += 10.0
                    reasons.append(f"Exp {min_exp:g}+ yrs fits 2.5 YOE")
                elif min_exp < 1.0:
                    score += 6.0
            elif any(tag in title_lower for tag in ["sde 2", "sde-2", "sde ii", "ii", "2"]):
                score += 10.0
                reasons.append("SDE-2 level match")
            else:
                score += 5.0

            # Mild penalty if "senior" appears in title without explicit <=3.5 yrs
            if "senior" in title_lower or "sr." in title_lower or "sr " in title_lower:
                if min_exp is None or min_exp > 3.0:
                    score -= 10.0

            if score > best_score:
                best_score = score
                best_track = track
                best_skills = matched_skills[:10]
                best_reasons = reasons

        if best_track is None or best_score < 28.0:
            return None

        job.match_score = round(min(99.0, max(0.0, best_score)), 1)
        job.matched_track_id = best_track["id"]
        job.matched_track_name = best_track["name"]
        job.doc_type = best_track["doc_type"]
        job.doc_filename = best_track["doc_filename"]
        job.matching_skills = best_skills
        skill_txt = f"Skills: {', '.join(best_skills[:5])}" if best_skills else "Domain & title fit"
        job.fit_reason = " • ".join(best_reasons + [skill_txt]) if best_reasons else skill_txt
        return job
