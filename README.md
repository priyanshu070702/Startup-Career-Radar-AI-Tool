# Startup Career & Referral Radar

An automated daily job-discovery, profile-matching, LinkedIn outreach, and email referral-draft application. Given a CSV list of startups and your career profile, it crawls each company's career page/ATS, matches suitable openings to your experience level, finds HR/engineering contacts, pre-fills LinkedIn & email referral templates, builds an interactive web dashboard, and sends a daily morning email digest.

---

## What It Does

1. **Career Page & ATS Discovery (`src/career_scraper.py`)**
   - Scans every startup website in `data/startups.csv` concurrently.
   - Automatically discovers career pages (`/careers`, `/jobs`, `/join-us`, `careers.<domain>`, `jobs.<domain>`) and embedded Applicant Tracking Systems (**Greenhouse**, **Lever**, **Ashby**, **Workable**, **SmartRecruiters**, **Keka**, **Darwinbox**, **Freshteam**, **Zoho Recruit**, **Rippling**, **Recruitee**, **PyjamaHR**, **Wellfound**), plus JSON-LD (`JobPosting`), HTML job links, and an optional Playwright fallback for JS-rendered SPAs.
   - Extracts publicly listed hiring emails (`careers@`, `jobs@`, `hr@`, `talent@`, `hiring@`, etc.) while filtering out non-hiring and placeholder addresses.

2. **Experience-Calibrated Job Matching (`src/matcher.py`)**
   - Scores every discovered role against your custom resume tracks in `data/profile.json` (`AI Engineer`, `Backend Engineer`, `Frontend Engineer`, or any custom tracks you define).
   - Filters out unrelated non-engineering functions and roles outside your `experience_bounds` (e.g., Principal/Staff/Director/Manager roles or internships when targeting mid-level roles).
   - Assigns each matched job a **Match Score (%)**, **Matched Skills**, and the exact **Recommended Referral Document Type** (`doc_type` & `doc_filename`).

3. **People, HR & Email Discovery (`src/people_finder.py`)**
   - Combines scraped public hiring emails (`verified_public`), curated/researched HR & engineering leaders (`data/known_people.json`), and founders from `data/startups.csv`.
   - Generates one-click LinkedIn People Search URLs for HR/Recruiters, Engineering Managers, and individual contacts, plus corporate email pattern suggestions (`suggested_pattern`) when no public inbox is listed.

4. **Outreach Templates & Email Drafts (`src/outreach.py`)**
   - Populates 4 ready-to-use templates from `data/templates.json` for every contact:
     1. **LinkedIn Connection Request Note** (strictly enforced `<= 200` characters)
     2. **LinkedIn Alternative Note** (post / shared-group style)
     3. **LinkedIn Follow-up Message** (sent after connection acceptance, referencing the open role and resume doc)
     4. **Email Referral Draft** (subject, body, target email, and recommended attachment doc type)
   - Saves `.eml` draft files in `data/drafts/`, exports `data/drafts_export.json`, and can sync **unsynced** drafts directly into Gmail's `[Gmail]/Drafts` via IMAP (`--sync-imap`) without creating duplicates.

5. **Interactive Dashboard & Daily Morning Email (`src/dashboard_gen.py`, `server.py`, `src/email_digest.py`)**
   - Generates a standalone interactive `data/dashboard.html` and serves it on `http://127.0.0.1:8765` via `server.py` with filters (City, Resume Track, Status, Search), 1-click copy buttons, `mailto:` links, and persistent status tracking (`NEW`, `SAVED`, `APPLIED`, `REFERRED`) in SQLite (`data/radar.db`).
   - Sends a daily HTML morning email digest (`--send-email`) highlighting **New Today** openings, top matches by track, contacts, and attaches the full interactive HTML dashboard.

---

## Project Structure

```text
startup-career-radar/
├── run_daily.py                  # Main CLI pipeline (scan -> match -> contacts -> drafts -> dashboard -> email)
├── server.py                     # Local HTTP dashboard server (http://127.0.0.1:8765)
├── Launch_Startup_Radar.command  # Double-click macOS launcher (runs scan + starts dashboard server)
├── setup_daily_schedule.sh       # Installs & loads macOS launchd daily 8:30 AM scheduler
├── .env.example                  # Template for Gmail SMTP / IMAP credentials
├── data/
│   ├── startups.csv              # Input list of target startups (company, city, domain, founders, website, etc.)
│   ├── profile.json              # Candidate bio, experience bounds, and resume tracks
│   ├── templates.json            # LinkedIn & Email referral message templates
│   ├── known_people.json         # Optional curated HR/Talent/Engineering contacts per company
│   ├── radar.db                  # SQLite database (auto-created at runtime)
│   ├── dashboard.html            # Generated interactive dashboard (auto-created at runtime)
│   ├── drafts_export.json        # Exported JSON of all outreach bundles (auto-created at runtime)
│   └── drafts/                   # Individual .eml draft files (auto-created at runtime)
└── src/
    ├── models.py                 # Dataclasses (Startup, JobOpening, ContactPerson, OutreachBundle)
    ├── career_scraper.py         # Website & ATS crawler + public email extractor
    ├── matcher.py                # Experience & skill scoring engine
    ├── people_finder.py          # HR, engineering leader, founder & LinkedIn search builder
    ├── outreach.py               # Template renderer, .eml writer & duplicate-safe Gmail IMAP sync
    ├── email_digest.py           # Morning HTML digest builder & SMTP sender
    ├── dashboard_gen.py          # Interactive single-file HTML dashboard generator
    └── storage.py                # SQLite persistence layer
```

---

## Quick Start (For New Users)

### 1. Prerequisites
- **Python 3.9+** (uses Python's standard library — **no `pip install` required** for core features).
- **Optional**: `playwright` (`pip install playwright && playwright install chromium`) if you want JS-rendered SPA fallback for career pages that load jobs client-side. Pass `--no-playwright` if you don't have Playwright installed.

### 2. Clone & Configure Email Credentials (Optional, needed for Morning Email & Gmail Draft Sync)
```bash
git clone <your-repo-url>
cd startup-career-radar
cp .env.example .env
```
Edit `.env` with your Gmail address and a [Google App Password](https://myaccount.google.com/apppasswords) (requires 2-Step Verification on your Google Account):
```ini
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USER=your.email@gmail.com
SMTP_PASSWORD=your_16_char_app_password
RECIPIENT_EMAIL=your.email@gmail.com
```

### 3. Run the App
- **Option A — Run scan + open live web dashboard (`http://127.0.0.1:8765`)**:
  ```bash
  python3 run_daily.py --serve
  ```
  *(On macOS, you can also double-click `Launch_Startup_Radar.command` in Finder.)*

- **Option B — Run scan + open static `data/dashboard.html`**:
  ```bash
  python3 run_daily.py --open
  ```

- **Option C — Run scan + send email digest + sync new Gmail drafts**:
  ```bash
  python3 run_daily.py --send-email --sync-imap
  ```

- **Useful CLI Flags (`run_daily.py`)**:
  - `--limit 20`: Test on the first 20 startups only.
  - `--workers 15`: Set concurrent website scanning threads (default: `15`).
  - `--no-playwright`: Skip headless Chromium fallback.
  - `--clean-refresh`: Clear old jobs/contacts before re-scanning (preserves non-`NEW` job statuses).
  - `--rebuild-dashboard`: Regenerate `data/dashboard.html` and `data/drafts_export.json` from `data/radar.db` without re-scraping.
  - `--send-email`: Email the HTML digest + attached dashboard to `RECIPIENT_EMAIL`.
  - `--sync-imap`: Upload unsynced priority email drafts to `[Gmail]/Drafts` via IMAP.

- **Start just the dashboard server (without re-scanning)**:
  ```bash
  python3 server.py
  ```

---

## How to Run the Daily Scheduler

### macOS (`launchd` — Recommended)
1. Make sure `.env` is configured and you've customized `data/profile.json` (see below).
2. Run the setup script:
   ```bash
   chmod +x setup_daily_schedule.sh
   ./setup_daily_schedule.sh
   ```
   This installs `~/Library/LaunchAgents/com.priyanshu.startupcareerradar.plist` and schedules `python3 run_daily.py --send-email --sync-imap` every day at **8:30 AM**.
3. **Customize the schedule time or label**:
   Edit `setup_daily_schedule.sh` before running it:
   - Change `PLIST_NAME="com.<yourname>.startupcareerradar.plist"` and the `<string>com.<yourname>.startupcareerradar</string>` label.
   - Change `<key>Hour</key>` and `<key>Minute</key>` under `StartCalendarInterval` (24-hour clock).
4. **Verify, trigger manually, or stop**:
   ```bash
   launchctl list com.priyanshu.startupcareerradar     # Check status
   launchctl start com.priyanshu.startupcareerradar    # Run immediately
   launchctl unload ~/Library/LaunchAgents/com.priyanshu.startupcareerradar.plist  # Disable
   ```
   Logs are saved to `data/daily_radar.log` and `data/daily_radar_err.log`.

### Linux / macOS Alternative (`cron`)
```bash
crontab -e
```
Add a line to run daily at 8:30 AM:
```cron
30 8 * * * cd /path/to/startup-career-radar && /usr/bin/python3 run_daily.py --send-email --sync-imap >> data/daily_radar.log 2>> data/daily_radar_err.log
```

---

## How to Customize for Your Own Profile

Before running for yourself, update the following files:

### 1. Your Name, Bio, Experience & Target Job Roles — `data/profile.json`
- **`candidate` object** (used in outreach templates, email signatures, and `.eml` `From` header):
  - `name`, `first_name`, `email`, `phone`, `location`
  - `experience_years`, `current_role`, `current_company`, `previous_company`, `education`
  - `linkedin`, `github`, `resume_link` (link included in LinkedIn follow-ups and email drafts)
- **`experience_bounds` object**:
  - `min_years`, `max_years`, `disqualify_min_years_above` (e.g., set `disqualify_min_years_above: 2.0` if you're a new grad, or `6.0` for senior roles).
- **`tracks` array** (define as many role profiles as you want):
  - `id`: Unique key (e.g., `"ai_engineer"`, `"data_scientist"`, `"product_manager"`).
  - `name`: Display name on dashboard & templates.
  - `doc_type` & `doc_filename`: Which resume/document you want recommended for referral on roles matching this track (e.g., `"YourName_Backend_Resume.pdf"`).
  - `short_hook`: 1-line summary inserted into your email referral pitch.
  - `target_titles`: List of job titles to match (`"Backend Engineer"`, `"Data Engineer"`, etc.).
  - `primary_skills` & `secondary_skills`: Weighted keywords scored against job titles & descriptions.

### 2. Seniority & Title Filtering Rules — `src/matcher.py`
- **`EXCLUDE_TITLE_KEYWORDS`**: Non-target departments to ignore (currently excludes sales, marketing, HR, finance, etc. — remove `"product designer"` or `"recruiter"` if you are targeting those roles!).
- **`SENIOR_DISQUALIFIERS`**: Titles to skip (e.g., `"principal"`, `"staff "`, `"director"`, `"sde3"` — adjust for your seniority level).
- **`INTERN_ONLY_KEYWORDS`**: Remove `"intern"`, `"internship"` if you *are* looking for internships!
- **`TECH_TITLE_SIGNALS`**: Broad title keywords required to consider a link a matching role (update if targeting non-engineering roles like Product Management or Design).
- **Minimum score threshold**: `best_score < 28.0` in `ProfileMatcher.evaluate()` controls how strict matching is.

### 3. LinkedIn & Email Outreach Templates — `data/templates.json`
- Customize the wording of:
  - `linkedin_connection_note` (keep concise; `src/outreach.py` enforces `<= 200` characters)
  - `linkedin_alternative_note`
  - `linkedin_followup_message`
  - `email_referral_draft` (`subject_template` and `body_template`)
- Available placeholders include `{first_name}`, `{candidate_name}`, `{current_company}`, `{education}`, `{company}`, `{domain}`, `{what_they_do}`, `{what_they_do_short}`, `{role_title}`, `{job_location}`, `{job_url}`, `{track_name}`, `{track_hook}`, `{top_skills}`, `{doc_type}`, `{resume_link}`, `{linkedin}`, `{github}`, `{phone}`, `{candidate_email}`.
- Note: In `src/outreach.py`, check `track_short_map` and `conn_note` fallback text if you add new `track` IDs or want to change `"SDE-2"` / `"2.5+ YOE"` in the short connection note.

### 4. Target Startups & Known Contacts — `data/startups.csv` & `data/known_people.json`
- **`data/startups.csv`**: Replace or add rows with your own target companies. Required columns:
  `Company,City,Locality (approx.),Domain,Total funding (USD M),Funding approx?,Latest stage,Last round,Team size (est.),Founded,Founders,What they do,Website`
- **`data/known_people.json`**: Replace with HR, Talent Acquisition, or Engineering Manager names/emails you want attached to specific companies (or clear the file `{}` to start fresh with only website-scraped emails + CSV founders).

### 5. Dashboard & Email Digest Branding — `src/dashboard_gen.py` & `src/email_digest.py`
- **`src/dashboard_gen.py`**: Update the `<header>` subtitle (`Tailored for ...`) and the `<select id="trackFilter">` options if you add/rename track IDs in `data/profile.json`.
- **`src/email_digest.py`**: Update `TRACK_META` (to match your `track.id` keys from `profile.json`), the email `<p>` subtitle (`Tailored for ...`), and `max_per_track` (default `12` roles per track).

### 6. Clean Refresh After Editing Config
Whenever you change `profile.json`, `templates.json`, `startups.csv`, or `known_people.json`, run:
```bash
python3 run_daily.py --clean-refresh
```
