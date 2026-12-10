# Startup Career & Referral Radar

Daily automated job-matching, LinkedIn outreach, and email referral draft app built for **Priyanshu Dhapodkar** (2.5+ YOE, SDE-2 @ Fiserv — AI/GenAI, Backend Java/Python, Frontend React/Next.js).

## What It Does
1. **Career Page Discovery & ATS Scraping**: Scans all 114 startups in `data/startups.csv`, discovers career pages and ATS boards (Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Keka, Darwinbox, JSON-LD, HTML + Playwright JS fallback), and extracts open roles.
2. **Experience-Calibrated Job Matching**: Evaluates each role against your 3 resume tracks (`data/profile.json`) and assigns the exact **Referral Document Type**:
   - `Priyanshu_Dhapodkar_AI_Engineer_Resume.pdf`
   - `Priyanshu_Dhapodkar_Backend_Engineer_Resume.pdf`
   - `Priyanshu_Dhapodkar_Frontend_Engineer_Resume.pdf`
3. **People, HR & Email Discovery**: Finds HR/Recruiters & Engineering Leaders on LinkedIn, extracts founders from your startup sheet, scrapes publicly listed `careers@` / `hr@` / `talent@` emails from company websites, and generates 1-click LinkedIn People Search URLs.
4. **Outreach Templates & Email Drafts**: Fills your PDF LinkedIn templates (Connection Request <= 200 chars, Alternative Note, Follow-up Message) and creates Email Referral Drafts (`.eml` files in `data/drafts/`, `data/drafts_export.json`, and optional Gmail IMAP Draft sync).
5. **Interactive Dashboard**: View everything in `data/dashboard.html` or run the local web app (`python3 server.py` at `http://127.0.0.1:8765`).

## Daily Usage
- **One-click app**: Double-click `Launch_Startup_Radar.command` (or run `python3 run_daily.py --serve`)
- **CLI daily run**: `python3 run_daily.py --open`
- **Schedule daily at 8:30 AM (macOS)**: `./setup_daily_schedule.sh`
- **Optional Gmail IMAP Draft sync (uses `.env` App Password)**: `python3 run_daily.py --sync-imap`
# Startup-Career-Radar
