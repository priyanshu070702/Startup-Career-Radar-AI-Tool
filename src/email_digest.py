import html
import os
import smtplib
import ssl
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, Dict, List, Optional


TRACK_META = {
    "ai_engineer": ("🤖 AI & LLM / GenAI Engineering", "#6366f1", "#eef2ff"),
    "backend_engineer": ("⚙️ Backend & Distributed Systems", "#0891b2", "#ecfeff"),
    "frontend_engineer": ("🎨 Frontend & Product UI", "#d97706", "#fffbeb"),
}


def load_smtp_config(project_root: Path) -> Dict[str, str]:
    env_vars: Dict[str, str] = {}
    candidates = [
        project_root / ".env",
        Path("/Users/priyanshu/.gemini/antigravity/scratch/job-hunter-ai/.env"),
    ]
    for path in candidates:
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env_vars.setdefault(k.strip(), v.strip().strip('"').strip("'"))
            break
    # Environment variables override .env if set
    for k in ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "RECIPIENT_EMAIL"):
        if os.getenv(k):
            env_vars[k] = os.getenv(k, "")
    return env_vars


def build_digest_html(payload: Dict[str, Any], new_job_urls: Optional[set] = None, max_per_track: int = 12) -> str:
    run_date = datetime.now().strftime("%d %b %Y")
    startups = {s["company"]: s for s in payload.get("startups", [])}
    jobs = payload.get("jobs", [])
    contacts = payload.get("contacts", [])
    drafts = payload.get("drafts", [])
    new_job_urls = new_job_urls or set()

    contacts_by_co: Dict[str, List[Dict]] = {}
    for c in contacts:
        contacts_by_co.setdefault(c["company"], []).append(c)

    drafts_by_co: Dict[str, Dict] = {}
    for d in drafts:
        drafts_by_co.setdefault(d["company"], d)

    careers_found = sum(1 for s in startups.values() if s.get("career_page_url"))
    verified_emails = sum(1 for c in contacts if c.get("email_status") == "verified_public")

    sections_html = ""
    for track_id, (track_title, color, bg) in TRACK_META.items():
        t_jobs = [j for j in jobs if j.get("matched_track_id") == track_id][:max_per_track]
        if not t_jobs:
            continue

        cards = ""
        for j in t_jobs:
            s = startups.get(j["company"], {})
            co_contacts = contacts_by_co.get(j["company"], [])
            hr_or_eng = [c for c in co_contacts if c.get("category") in ("HR / Talent", "Engineering Leader")]
            contact_line = ", ".join(
                f"{html.escape(c['name'])} ({html.escape(c.get('email') or c.get('role', ''))})"
                for c in hr_or_eng[:2]
            ) or "Founders & LinkedIn Search in Dashboard"

            d_sample = drafts_by_co.get(j["company"], {})
            li_hr_url = d_sample.get("linkedin_search_hr_url", "")
            is_new_badge = (
                '<span style="background:#dcfce7;color:#166534;font-size:11px;font-weight:700;padding:2px 7px;border-radius:4px;margin-right:6px;">NEW TODAY</span>'
                if j["url"] in new_job_urls
                else ""
            )
            skills_html = "".join(
                f'<span style="display:inline-block;background:#f3f4f6;color:#374151;font-size:11px;padding:2px 7px;border-radius:10px;margin:2px 4px 2px 0;">{html.escape(sk)}</span>'
                for sk in (j.get("matching_skills") or [])[:5]
            )

            cards += f"""
            <div style="background:#ffffff;border:1px solid #e5e7eb;border-radius:10px;padding:15px;margin-bottom:12px;">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;">
                <div>
                  {is_new_badge}
                  <span style="background:{bg};color:{color};font-size:11px;font-weight:700;padding:2px 7px;border-radius:4px;">{j.get('match_score', 0)}% MATCH</span>
                  <h3 style="margin:6px 0 2px;font-size:16px;color:#111827;">
                    <a href="{html.escape(j['url'])}" style="color:#1d4ed8;text-decoration:none;">{html.escape(j['title'])}</a>
                  </h3>
                  <div style="font-size:13px;color:#4b5563;">
                    <strong>{html.escape(j['company'])}</strong> &bull; {html.escape(j.get('location') or s.get('city') or 'India')} &bull; {html.escape(s.get('domain', ''))} ({html.escape(s.get('latest_stage', ''))})
                  </div>
                </div>
              </div>
              <div style="margin:8px 0;">{skills_html}</div>
              <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:6px;padding:7px 10px;font-size:12px;color:#92400e;margin:6px 0;">
                <strong>📄 Referral Doc Type:</strong> <code>{html.escape(j.get('doc_filename', ''))}</code>
              </div>
              <div style="font-size:12px;color:#374151;margin:6px 0;">
                <strong>👥 Contacts:</strong> {contact_line}
              </div>
              <div style="margin-top:10px;">
                <a href="{html.escape(j['url'])}" style="display:inline-block;background:#2563eb;color:#ffffff;padding:6px 12px;border-radius:6px;font-size:12px;font-weight:600;text-decoration:none;margin-right:6px;">Apply Opening &rarr;</a>
                {f'<a href="{html.escape(li_hr_url)}" style="display:inline-block;background:#0f172a;color:#ffffff;padding:6px 12px;border-radius:6px;font-size:12px;font-weight:600;text-decoration:none;">Find HR on LinkedIn &rarr;</a>' if li_hr_url else ''}
              </div>
            </div>
            """

        sections_html += f"""
        <div style="margin-top:24px;">
          <h2 style="margin:0 0 12px;padding-bottom:6px;border-bottom:2px solid {color};font-size:17px;color:#111827;">
            {track_title} ({len(t_jobs)} shown)
          </h2>
          {cards}
        </div>
        """

    return f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <div style="max-width:720px;margin:20px auto;background:#f9fafb;border:1px solid #e5e7eb;border-radius:12px;overflow:hidden;">
    <div style="background:linear-gradient(135deg,#0f172a,#1e3a8a);color:#ffffff;padding:22px 24px;">
      <h1 style="margin:0;font-size:21px;">🚀 Startup Career &amp; Referral Radar — {run_date}</h1>
      <p style="margin:6px 0 0;font-size:13px;color:#cbd5e1;">
        Daily scan across {len(startups)} Indian startups &bull; Tailored for Priyanshu Dhapodkar (2.5+ YOE, SDE-2)
      </p>
    </div>

    <div style="padding:18px 24px;">
      <div style="background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:12px 14px;font-size:13px;color:#1e3a8a;margin-bottom:16px;">
        <strong>📊 Today's Summary:</strong> {careers_found} career pages scanned &bull; <strong>{len(jobs)}</strong> suitable openings ({len(new_job_urls)} new today) &bull; <strong>{verified_emails}</strong> verified public hiring emails &bull; <strong>{len(drafts)}</strong> LinkedIn/Email referral drafts.<br/>
        <strong>📎 Attached:</strong> Download &amp; open the attached <code>Startup_Career_Radar_Dashboard.html</code> for all 118 startups, copyable LinkedIn notes (&lt;200 chars), and email drafts.
      </div>

      {sections_html}

      <div style="margin-top:24px;padding-top:14px;border-top:1px solid #e5e7eb;font-size:12px;color:#6b7280;text-align:center;">
        Generated automatically by Startup Career &amp; Referral Radar &bull; Local DB &amp; Drafts synced
      </div>
    </div>
  </div>
</body>
</html>"""


def send_daily_email_digest(
    project_root: Path,
    payload: Dict[str, Any],
    dashboard_path: Path,
    new_job_urls: Optional[set] = None,
) -> bool:
    cfg = load_smtp_config(project_root)
    smtp_host = cfg.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(cfg.get("SMTP_PORT", "465") or "465")
    smtp_user = cfg.get("SMTP_USER", "")
    smtp_pass = cfg.get("SMTP_PASSWORD", "")
    recipient = cfg.get("RECIPIENT_EMAIL", smtp_user or "priyanshud070702work@gmail.com")

    if not smtp_user or not smtp_pass:
        print("[EmailDigest] SMTP credentials not configured; skipped sending morning email.")
        return False

    run_date = datetime.now().strftime("%d %b %Y")
    jobs_count = len(payload.get("jobs", []))
    new_count = len(new_job_urls or set())

    html_body = build_digest_html(payload, new_job_urls=new_job_urls)
    subject = f"🚀 Startup Radar ({run_date}): {jobs_count} Suitable Roles ({new_count} New) + Referral Dashboard"

    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"] = f"Startup Career Radar <{smtp_user}>"
    msg["To"] = recipient
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    if dashboard_path.exists():
        clean_date = datetime.now().strftime("%Y-%m-%d")
        att_name = f"Startup_Career_Radar_Dashboard_{clean_date}.html"
        part = MIMEApplication(dashboard_path.read_bytes(), Name=att_name)
        part["Content-Disposition"] = f'attachment; filename="{att_name}"'
        msg.attach(part)

    ssl_ctx = ssl.create_default_context()
    try:
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_host, smtp_port, context=ssl_ctx, timeout=20)
        else:
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=20)
            server.starttls(context=ssl_ctx)
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_user, [recipient], msg.as_string())
        server.quit()
        print(f"[EmailDigest] Sent morning startup radar email to {recipient} ({jobs_count} roles, {new_count} new).")
        return True
    except ssl.SSLError:
        try:
            unverified = ssl._create_unverified_context()
            if smtp_port == 465:
                server = smtplib.SMTP_SSL(smtp_host, smtp_port, context=unverified, timeout=20)
            else:
                server = smtplib.SMTP(smtp_host, smtp_port, timeout=20)
                server.starttls(context=unverified)
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, [recipient], msg.as_string())
            server.quit()
            print(f"[EmailDigest] Sent morning startup radar email to {recipient} ({jobs_count} roles, {new_count} new).")
            return True
        except Exception as exc:
            print(f"[EmailDigest] Failed to send email: {exc}")
            return False
    except Exception as exc:
        print(f"[EmailDigest] Failed to send email: {exc}")
        return False
