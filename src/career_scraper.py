import gzip
import html
import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Dict, List, Optional, Set, Tuple

from .models import JobOpening, Startup

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)

ATS_PATTERNS = [
    ("greenhouse", re.compile(r"https?://(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board\?for=)?([A-Za-z0-9_-]+)", re.I)),
    ("lever", re.compile(r"https?://jobs(?:\.eu)?\.lever\.co/([A-Za-z0-9_.-]+)", re.I)),
    ("ashby", re.compile(r"https?://jobs\.ashbyhq\.com/([A-Za-z0-9_.-]+)", re.I)),
    ("workable", re.compile(r"https?://apply\.workable\.com/([A-Za-z0-9_.-]+)", re.I)),
    ("smartrecruiters", re.compile(r"https?://jobs\.smartrecruiters\.com/([A-Za-z0-9_.-]+)", re.I)),
    ("keka", re.compile(r"https?://([A-Za-z0-9_-]+)\.keka\.com/careers[^\s\"'<>]*", re.I)),
    ("darwinbox", re.compile(r"https?://([A-Za-z0-9_-]+)\.darwinbox\.(?:in|com)[^\s\"'<>]*", re.I)),
    ("freshteam", re.compile(r"https?://([A-Za-z0-9_-]+)\.freshteam\.com/jobs[^\s\"'<>]*", re.I)),
    ("zohorecruit", re.compile(r"https?://([A-Za-z0-9_-]+)\.zohorecruit\.(?:in|com)[^\s\"'<>]*", re.I)),
    ("recruitee", re.compile(r"https?://([A-Za-z0-9_-]+)\.recruitee\.com[^\s\"'<>]*", re.I)),
    ("rippling", re.compile(r"https?://ats\.rippling\.com/([A-Za-z0-9_.-]+)[^\s\"'<>]*", re.I)),
    ("pyjamahr", re.compile(r"https?://(?:app\.)?pyjamahr\.com/careers\?company=([A-Za-z0-9_.-]+)", re.I)),
    ("wellfound", re.compile(r"https?://wellfound\.com/company/([A-Za-z0-9_.-]+)/jobs", re.I)),
]

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PRIORITY_EMAIL_PREFIXES = (
    "career", "careers", "job", "jobs", "hr", "talent", "people",
    "recruit", "hiring", "team", "join", "hello", "contact", "info",
)
NON_HIRING_EMAIL_PREFIXES = (
    "support", "cloudsupport", "billing", "marketing", "sales", "biz",
    "legal", "privacy", "security", "dpo", "grievance", "press", "media",
    "noreply", "no-reply", "donotreply", "abuse", "help", "investors", "finance",
)
IGNORED_EMAIL_DOMAINS = (
    "sentry.io", "wixpress.com", "example.com", "schema.org", "w3.org",
    "googleapis.com", "cloudflare.com", "googletagmanager.com",
    "company.com", "acme.com", "acme-pay.co", "yourdomain.com", "domain.com",
    "email.com", "test.com", "sample.com", "placeholder.com",
)


class _LinkAndTextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: List[Tuple[str, str]] = []
        self.iframes: List[str] = []
        self.scripts: List[Tuple[Dict[str, str], str]] = []
        self.text_parts: List[str] = []
        self._in_a = False
        self._a_href = ""
        self._a_text: List[str] = []
        self._in_script = False
        self._script_attrs: Dict[str, str] = {}
        self._script_buf: List[str] = []
        self._skip_text = False

    def handle_starttag(self, tag, attrs):
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t in ("script", "style", "noscript"):
            self._skip_text = True
        if t == "a":
            self._in_a = True
            self._a_href = attr_map.get("href", "")
            self._a_text = []
        elif t == "iframe":
            src = attr_map.get("src", "")
            if src:
                self.iframes.append(src)
        elif t == "script":
            self._in_script = True
            self._script_attrs = attr_map
            self._script_buf = []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style", "noscript"):
            self._skip_text = False
        if t == "a" and self._in_a:
            txt = " ".join("".join(self._a_text).split())
            self.links.append((self._a_href, txt))
            self._in_a = False
        elif t == "script" and self._in_script:
            self.scripts.append((self._script_attrs, "".join(self._script_buf)))
            self._in_script = False

    def handle_data(self, data):
        if self._in_a:
            self._a_text.append(data)
        if self._in_script:
            self._script_buf.append(data)
        if not self._skip_text:
            s = data.strip()
            if s:
                self.text_parts.append(s)


def fetch_url(url: str, timeout: int = 10) -> Tuple[str, str]:
    """Return (final_url, text_body). Returns ('', '') on failure."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/json,application/xhtml+xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip",
        },
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                raw = gzip.decompress(raw)
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.geturl(), raw.decode(charset, errors="replace")
    except ssl.SSLError:
        try:
            unverified = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=timeout, context=unverified) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                    raw = gzip.decompress(raw)
                return resp.geturl(), raw.decode("utf-8", errors="replace")
        except Exception:
            return "", ""
    except Exception:
        return "", ""


def extract_emails(raw_html: str, company_domain: str = "") -> List[str]:
    found: Set[str] = set()
    for m in EMAIL_RE.findall(raw_html or ""):
        e = m.lower().strip(".,;:'\"")
        local, _, dom = e.partition("@")
        if any(bad in dom for bad in IGNORED_EMAIL_DOMAINS):
            continue
        if any(local == p or local.startswith(p + "+") or local.startswith(p + ".") for p in NON_HIRING_EMAIL_PREFIXES):
            continue
        if company_domain and company_domain not in dom:
            # Skip third-party / unrelated demo emails unless clearly a hiring inbox
            if not any(local.startswith(p) for p in ("career", "jobs", "hr", "talent", "hiring", "recruit")):
                continue
        if e.endswith((".png", ".jpg", ".jpeg", ".svg", ".webp", ".css", ".js")):
            continue
        found.add(e)

    def rank(em: str) -> Tuple[int, int, str]:
        local, _, dom = em.partition("@")
        dom_match = 0 if (company_domain and company_domain in dom) else 1
        pref_rank = len(PRIORITY_EMAIL_PREFIXES)
        for idx, p in enumerate(PRIORITY_EMAIL_PREFIXES):
            if local.startswith(p):
                pref_rank = idx
                break
        return (dom_match, pref_rank, em)

    return sorted(found, key=rank)


def detect_ats(text_or_url: str) -> Optional[Tuple[str, str, str]]:
    """Return (provider, slug, matched_url) if an ATS is detected."""
    for provider, pat in ATS_PATTERNS:
        m = pat.search(text_or_url or "")
        if m:
            return provider, m.group(1), m.group(0)
    return None


def _strip_tags(s: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html.unescape(s or "")).split())


def fetch_ats_jobs(provider: str, slug: str, matched_url: str, company: str, career_url: str) -> List[JobOpening]:
    jobs: List[JobOpening] = []
    if provider == "greenhouse":
        _, body = fetch_url(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true", timeout=10)
        if body:
            try:
                data = json.loads(body)
                for j in data.get("jobs", []):
                    loc = (j.get("location") or {}).get("name", "")
                    depts = [d.get("name", "") for d in j.get("departments", []) if d.get("name")]
                    jobs.append(
                        JobOpening(
                            company=company,
                            title=j.get("title", "").strip(),
                            url=j.get("absolute_url", matched_url),
                            location=loc,
                            department=", ".join(depts),
                            description=_strip_tags(j.get("content", ""))[:4000],
                            ats_provider="greenhouse",
                            career_page_url=career_url or f"https://boards.greenhouse.io/{slug}",
                        )
                    )
            except Exception:
                pass
    elif provider == "lever":
        _, body = fetch_url(f"https://api.lever.co/v0/postings/{slug}?mode=json", timeout=10)
        if body:
            try:
                data = json.loads(body)
                if isinstance(data, list):
                    for j in data:
                        cats = j.get("categories") or {}
                        jobs.append(
                            JobOpening(
                                company=company,
                                title=j.get("text", "").strip(),
                                url=j.get("hostedUrl", matched_url),
                                location=cats.get("location", ""),
                                department=cats.get("team", "") or cats.get("department", ""),
                                description=_strip_tags(j.get("descriptionPlain", "") or j.get("description", ""))[:4000],
                                ats_provider="lever",
                                career_page_url=career_url or f"https://jobs.lever.co/{slug}",
                            )
                        )
            except Exception:
                pass
    elif provider == "ashby":
        _, body = fetch_url(f"https://api.ashbyhq.com/posting-api/job-board/{slug}", timeout=10)
        if body:
            try:
                data = json.loads(body)
                for j in data.get("jobs", []):
                    jobs.append(
                        JobOpening(
                            company=company,
                            title=j.get("title", "").strip(),
                            url=j.get("jobUrl", f"https://jobs.ashbyhq.com/{slug}"),
                            location=j.get("location", ""),
                            department=j.get("department", "") or j.get("team", ""),
                            description=_strip_tags(j.get("descriptionPlain", "") or j.get("descriptionHtml", ""))[:4000],
                            ats_provider="ashby",
                            career_page_url=career_url or f"https://jobs.ashbyhq.com/{slug}",
                        )
                    )
            except Exception:
                pass
    elif provider == "workable":
        _, body = fetch_url(f"https://apply.workable.com/api/v1/widget/accounts/{slug}", timeout=10)
        if body:
            try:
                data = json.loads(body)
                for j in data.get("jobs", []):
                    loc = ", ".join(x for x in [j.get("city"), j.get("country")] if x)
                    jobs.append(
                        JobOpening(
                            company=company,
                            title=j.get("title", "").strip(),
                            url=j.get("url", f"https://apply.workable.com/{slug}"),
                            location=loc,
                            department=j.get("department", ""),
                            description="",
                            ats_provider="workable",
                            career_page_url=career_url or f"https://apply.workable.com/{slug}",
                        )
                    )
            except Exception:
                pass
    elif provider == "smartrecruiters":
        _, body = fetch_url(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings", timeout=10)
        if body:
            try:
                data = json.loads(body)
                for j in data.get("content", []):
                    loc_obj = j.get("location") or {}
                    loc = ", ".join(x for x in [loc_obj.get("city"), loc_obj.get("country")] if x)
                    pid = j.get("id", "")
                    jobs.append(
                        JobOpening(
                            company=company,
                            title=j.get("name", "").strip(),
                            url=f"https://jobs.smartrecruiters.com/{slug}/{pid}" if pid else matched_url,
                            location=loc,
                            department=(j.get("department") or {}).get("label", ""),
                            description="",
                            ats_provider="smartrecruiters",
                            career_page_url=career_url or f"https://jobs.smartrecruiters.com/{slug}",
                        )
                    )
            except Exception:
                pass
    return jobs


def _parse_json_ld_jobs(scripts: List[Tuple[Dict[str, str], str]], company: str, base_url: str, career_url: str) -> List[JobOpening]:
    jobs: List[JobOpening] = []
    for attrs, content in scripts:
        if "ld+json" not in attrs.get("type", "").lower():
            continue
        try:
            obj = json.loads(content)
        except Exception:
            continue
        items = obj if isinstance(obj, list) else [obj]
        for item in items:
            if not isinstance(item, dict):
                continue
            if item.get("@type") == "JobPosting":
                title = str(item.get("title", "")).strip()
                url = str(item.get("url", "") or career_url)
                if url and not url.startswith("http"):
                    url = urllib.parse.urljoin(base_url, url)
                loc = ""
                jl = item.get("jobLocation")
                if isinstance(jl, dict):
                    addr = jl.get("address") or {}
                    if isinstance(addr, dict):
                        loc = addr.get("addressLocality", "") or addr.get("addressCountry", "")
                if title:
                    jobs.append(
                        JobOpening(
                            company=company,
                            title=title,
                            url=url,
                            location=loc,
                            description=_strip_tags(str(item.get("description", "")))[:4000],
                            ats_provider="json-ld",
                            career_page_url=career_url,
                        )
                    )
    return jobs


def _extract_html_link_jobs(links: List[Tuple[str, str]], company: str, page_url: str, career_url: str) -> List[JobOpening]:
    jobs: List[JobOpening] = []
    seen: Set[str] = set()
    role_hints = (
        "engineer", "developer", "sde", "mts", "member of technical staff",
        "applied scientist", "research scientist", "software", "architect",
    )
    job_url_hints = (
        "/job", "/jobs", "/career", "/position", "/opening", "/role",
        "jobdetails", "greenhouse", "lever.co", "ashbyhq", "workable",
        "smartrecruiters", "keka.com", "darwinbox", "freshteam", "zohorecruit",
    )
    nav_noise = {
        "careers", "jobs", "join us", "open positions", "view all jobs", "see all openings",
        "learn more", "apply now", "apply", "home", "about", "about us", "contact",
        "login", "sign in", "privacy policy", "terms", "blog", "ai engineering platform",
        "developer platform", "software testing", "platform engineering",
    }
    for href, text in links:
        t = " ".join((text or "").split())
        if not t or len(t) < 6 or len(t) > 130:
            continue
        tl = t.lower()
        if tl in nav_noise or tl.startswith("careers") or "join a team of engineers" in tl or "open roles across" in tl or any(tl.endswith(sfx) for sfx in (" platform", " solutions", " products", " blog")):
            continue
        if not any(h in tl for h in role_hints):
            continue
        full_url = urllib.parse.urljoin(page_url, href or "")
        if not full_url.startswith("http"):
            continue
        if not any(uh in full_url.lower() for uh in job_url_hints):
            continue
        if full_url in seen and tl in seen:
            continue
        seen.add(full_url)
        seen.add(tl)
        jobs.append(
            JobOpening(
                company=company,
                title=t,
                url=full_url,
                location="",
                ats_provider="html",
                career_page_url=career_url,
            )
        )
    return jobs


def _playwright_render(url: str, timeout_ms: int = 12000) -> Tuple[str, str, List[str]]:
    """Render JS-heavy career page via Playwright and return (final_url, html, iframe_srcs)."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return "", "", []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(user_agent=USER_AGENT)
            page = ctx.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.wait_for_timeout(2200)
            final_url = page.url
            content = page.content()
            iframes = [f.url for f in page.frames if f.url and f.url != final_url]
            browser.close()
            return final_url, content, iframes
    except Exception:
        return "", "", []


def scan_startup_careers(startup: Startup, use_playwright_fallback: bool = True) -> Dict:
    """Discover career page, ATS jobs, and public emails for a single startup."""
    base = startup.base_url
    if not base:
        return {
            "startup": startup,
            "career_page_url": "",
            "ats_provider": "no_website",
            "scan_status": "no_website",
            "jobs": [],
            "public_emails": [],
        }

    domain = urllib.parse.urlparse(base).netloc.replace("www.", "")
    final_home, home_html = fetch_url(base, timeout=10)
    all_html_for_emails = home_html
    career_candidates: List[str] = []

    if home_html:
        parser = _LinkAndTextParser()
        try:
            parser.feed(home_html)
        except Exception:
            pass

        # Direct ATS check on homepage HTML / links / iframes
        ats_hit = detect_ats(home_html)
        if ats_hit:
            provider, slug, murl = ats_hit
            jobs = fetch_ats_jobs(provider, slug, murl, startup.company, murl)
            if jobs:
                return {
                    "startup": startup,
                    "career_page_url": murl,
                    "ats_provider": provider,
                    "scan_status": "ok",
                    "jobs": jobs,
                    "public_emails": extract_emails(all_html_for_emails, domain),
                }

        for href, text in parser.links:
            combined = f"{href} {text}".lower()
            if any(k in combined for k in ("career", "jobs", "hiring", "join-us", "join us", "openings", "work-with-us", "positions", "greenhouse", "lever", "ashby", "workable", "keka", "darwinbox")):
                full = urllib.parse.urljoin(final_home or base, href)
                if full.startswith("http") and full not in career_candidates:
                    # Prefer explicit career links over generic anchor links
                    if any(ats in full.lower() for ats in ("greenhouse", "lever", "ashby", "workable", "smartrecruiters", "keka", "darwinbox", "freshteam", "zohorecruit")):
                        career_candidates.insert(0, full)
                    else:
                        career_candidates.append(full)

        # Also check /contact or /about quickly for emails if none on home
        for href, text in parser.links:
            if any(k in f"{href} {text}".lower() for k in ("contact", "about")):
                ab_url = urllib.parse.urljoin(final_home or base, href)
                if domain in ab_url:
                    _, ab_html = fetch_url(ab_url, timeout=6)
                    if ab_html:
                        all_html_for_emails += "\n" + ab_html
                    break

    # Fallback candidate URLs
    for probe in (
        f"{base}/careers",
        f"{base}/jobs",
        f"{base}/join-us",
        f"https://careers.{domain}",
        f"https://jobs.{domain}",
    ):
        if probe not in career_candidates:
            career_candidates.append(probe)

    best_career_url = ""
    best_ats = "custom"
    collected_jobs: List[JobOpening] = []
    scan_status = "unreachable" if not home_html else "no_career_page"

    for cand in career_candidates[:5]:
        # Check if candidate URL itself is a known ATS
        ats_hit = detect_ats(cand)
        if ats_hit:
            provider, slug, murl = ats_hit
            best_career_url = cand
            best_ats = provider
            scan_status = "ok"
            collected_jobs = fetch_ats_jobs(provider, slug, murl, startup.company, cand)
            if collected_jobs:
                break

        c_final, c_html = fetch_url(cand, timeout=10)
        if not c_html:
            continue
        all_html_for_emails += "\n" + c_html
        if not best_career_url:
            best_career_url = c_final or cand
            scan_status = "career_page_found"

        # Detect embedded ATS in career page HTML or iframes
        ats_hit = detect_ats(c_html)
        if ats_hit:
            provider, slug, murl = ats_hit
            best_career_url = c_final or cand
            best_ats = provider
            scan_status = "ok"
            ats_jobs = fetch_ats_jobs(provider, slug, murl, startup.company, best_career_url)
            if ats_jobs:
                collected_jobs = ats_jobs
                break

        c_parser = _LinkAndTextParser()
        try:
            c_parser.feed(c_html)
        except Exception:
            pass

        ld_jobs = _parse_json_ld_jobs(c_parser.scripts, startup.company, c_final or cand, best_career_url)
        html_jobs = _extract_html_link_jobs(c_parser.links, startup.company, c_final or cand, best_career_url)
        merged = ld_jobs + html_jobs
        if merged:
            collected_jobs = merged
            scan_status = "ok"
            best_ats = "json-ld" if ld_jobs else "html"
            break

        # Playwright fallback if HTML looks SPA-rendered with 0 jobs
        if use_playwright_fallback and len(" ".join(c_parser.text_parts)) < 1200:
            p_url, p_html, p_frames = _playwright_render(c_final or cand)
            if p_html:
                all_html_for_emails += "\n" + p_html
                for fr in [p_html] + p_frames:
                    ats_hit = detect_ats(fr)
                    if ats_hit:
                        provider, slug, murl = ats_hit
                        ats_jobs = fetch_ats_jobs(provider, slug, murl, startup.company, p_url or cand)
                        if ats_jobs:
                            collected_jobs = ats_jobs
                            best_ats = provider
                            best_career_url = p_url or cand
                            scan_status = "ok"
                            break
                if collected_jobs:
                    break
                p_parser = _LinkAndTextParser()
                try:
                    p_parser.feed(p_html)
                except Exception:
                    pass
                p_jobs = _extract_html_link_jobs(p_parser.links, startup.company, p_url or cand, p_url or cand)
                if p_jobs:
                    collected_jobs = p_jobs
                    best_ats = "playwright"
                    best_career_url = p_url or cand
                    scan_status = "ok"
                    break

    return {
        "startup": startup,
        "career_page_url": best_career_url,
        "ats_provider": best_ats,
        "scan_status": scan_status,
        "jobs": collected_jobs,
        "public_emails": extract_emails(all_html_for_emails, domain),
    }
