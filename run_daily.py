#!/usr/bin/env python3
"""Daily Startup Career & Referral Radar runner."""

import argparse
import csv
import json
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.career_scraper import scan_startup_careers
from src.dashboard_gen import generate_dashboard_html
from src.email_digest import load_smtp_config, send_daily_email_digest
from src.matcher import ProfileMatcher
from src.models import Startup
from src.outreach import OutreachGenerator, sync_drafts_to_gmail_imap
from src.people_finder import find_contacts_for_startup, load_known_people
from src.storage import RadarStorage


def load_startups(csv_path: Path) -> List[Startup]:
    startups: List[Startup] = []
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            startups.append(
                Startup(
                    company=(row.get("Company") or "").strip(),
                    city=(row.get("City") or "").strip(),
                    locality=(row.get("Locality (approx.)") or "").strip(),
                    domain=(row.get("Domain") or "").strip(),
                    total_funding_m=(row.get("Total funding (USD M)") or "").strip(),
                    funding_approx=(row.get("Funding approx?") or "").strip(),
                    latest_stage=(row.get("Latest stage") or "").strip(),
                    last_round=(row.get("Last round") or "").strip(),
                    team_size=(row.get("Team size (est.)") or "").strip(),
                    founded=(row.get("Founded") or "").strip(),
                    founders=(row.get("Founders") or "").strip(),
                    what_they_do=(row.get("What they do") or "").strip(),
                    website=(row.get("Website") or "").strip(),
                )
            )
    return startups


def run_pipeline(
    limit: int = 0,
    workers: int = 15,
    use_playwright: bool = True,
    sync_imap: bool = False,
    send_email: bool = False,
    skip_scrape: bool = False,
    clean_refresh: bool = False,
) -> Dict:
    data_dir = ROOT / "data"
    db_path = data_dir / "radar.db"
    if clean_refresh and db_path.exists():
        # Preserve any user-marked statuses before clearing stale scraped items
        saved_statuses = {}
        try:
            with sqlite3.connect(str(db_path)) as conn:
                for url, st in conn.execute("SELECT url, status FROM jobs WHERE status != 'NEW'"):
                    saved_statuses[url] = st
                conn.execute("DELETE FROM jobs")
                conn.execute("DELETE FROM contacts")
                conn.execute("DELETE FROM outreach_drafts")
        except Exception:
            saved_statuses = {}
    else:
        saved_statuses = {}

    storage = RadarStorage(db_path)
    matcher = ProfileMatcher(data_dir / "profile.json")
    known_people_map = load_known_people(data_dir / "known_people.json")
    outreach = OutreachGenerator(
        data_dir / "profile.json",
        data_dir / "templates.json",
        data_dir / "drafts",
    )

    if clean_refresh:
        for f in (data_dir / "drafts").glob("*.eml"):
            f.unlink(missing_ok=True)

    startups = load_startups(data_dir / "startups.csv")
    if limit > 0:
        startups = startups[:limit]

    print(f"[Radar] Loaded {len(startups)} startups from startups.csv")

    career_pages_found = 0
    jobs_matched = 0
    new_jobs = 0
    new_job_urls = set()
    contacts_found = 0
    drafts_generated = 0

    if not skip_scrape:
        print(f"[Radar] Scanning career pages across {len(startups)} startups ({workers} workers)...")
        scan_results: List[Dict] = []
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = {
                pool.submit(scan_startup_careers, st, use_playwright): st
                for st in startups
            }
            for idx, fut in enumerate(as_completed(futs), 1):
                st = futs[fut]
                try:
                    res = fut.result()
                except Exception as exc:
                    res = {
                        "startup": st,
                        "career_page_url": "",
                        "ats_provider": "error",
                        "scan_status": f"error: {exc}",
                        "jobs": [],
                        "public_emails": [],
                    }
                scan_results.append(res)
                if idx % 20 == 0 or idx == len(startups):
                    print(f"  -> Progress: {idx}/{len(startups)} websites checked")

        by_name = {r["startup"].company: r for r in scan_results}
        ordered_results = [by_name[s.company] for s in startups if s.company in by_name]

        print("[Radar] Matching jobs, enriching HR/People & building outreach drafts...")
        for res in ordered_results:
            st: Startup = res["startup"]
            if res["career_page_url"]:
                career_pages_found += 1

            storage.upsert_startup_scan(
                st,
                res["career_page_url"],
                res["ats_provider"],
                res["scan_status"],
                res["public_emails"],
            )

            matched = []
            for raw_job in res["jobs"]:
                ev = matcher.evaluate(raw_job, st)
                if ev:
                    is_new = storage.upsert_job(ev)
                    if ev.url in saved_statuses:
                        storage.update_job_status(ev.url, saved_statuses[ev.url])
                    matched.append(ev)
                    jobs_matched += 1
                    if is_new:
                        new_jobs += 1
                        new_job_urls.add(ev.url)

            matched.sort(key=lambda j: j.match_score, reverse=True)
            top_job = matched[0] if matched else None

            contacts = find_contacts_for_startup(st, res["public_emails"], known_people_map)
            for c in contacts:
                storage.upsert_contact(c)
                contacts_found += 1
                bundle = outreach.build_bundle(st, c, top_job, write_eml=True)
                storage.upsert_outreach(bundle)
                drafts_generated += 1

        storage.log_run(
            len(startups),
            career_pages_found,
            jobs_matched,
            new_jobs,
            contacts_found,
            drafts_generated,
        )

    payload = storage.fetch_dashboard_payload()
    dashboard_path = data_dir / "dashboard.html"
    generate_dashboard_html(payload, dashboard_path)
    (data_dir / "drafts_export.json").write_text(
        json.dumps(payload["drafts"], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    if send_email:
        send_daily_email_digest(ROOT, payload, dashboard_path, new_job_urls=new_job_urls)

    if sync_imap:
        cfg = load_smtp_config(ROOT)
        user = cfg.get("SMTP_USER")
        pw = cfg.get("SMTP_PASSWORD")
        if user and pw:
            hiring_cos = {j["company"] for j in payload["jobs"]}
            priority_drafts = [
                d for d in payload["drafts"]
                if d.get("email_status") == "verified_public"
                or (d.get("company") in hiring_cos and d.get("contact_category") in ("HR / Talent", "Engineering Leader"))
            ]
            created = sync_drafts_to_gmail_imap(priority_drafts, user, pw, limit=25, storage=storage)
            print(f"[Radar] Synced {created} new drafts into Gmail [Gmail]/Drafts via IMAP.")

    summary = {
        "startups": len(payload["startups"]),
        "career_pages_found": sum(1 for s in payload["startups"] if s.get("career_page_url")),
        "jobs_matched": len(payload["jobs"]),
        "new_jobs": new_jobs,
        "contacts": len(payload["contacts"]),
        "drafts": len(payload["drafts"]),
        "dashboard_path": str(data_dir / "dashboard.html"),
    }
    print("[Radar] Done!", json.dumps(summary, indent=2))
    return summary


def main():
    parser = argparse.ArgumentParser(description="Daily Startup Career & Referral Radar")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of startups (0 = all)")
    parser.add_argument("--workers", type=int, default=15, help="Concurrent website workers")
    parser.add_argument("--no-playwright", action="store_true", help="Disable Playwright JS fallback")
    parser.add_argument("--send-email", action="store_true", help="Send morning HTML digest email with dashboard attached")
    parser.add_argument("--sync-imap", action="store_true", help="Push new drafts to Gmail [Gmail]/Drafts via IMAP")
    parser.add_argument("--clean-refresh", action="store_true", help="Clear old jobs/contacts before scanning (keeps non-NEW statuses)")
    parser.add_argument("--rebuild-dashboard", action="store_true", help="Rebuild dashboard & drafts from DB without re-scraping")
    parser.add_argument("--open", action="store_true", help="Open dashboard.html in default browser after run")
    parser.add_argument("--serve", action="store_true", help="Start local web dashboard server after run")
    args = parser.parse_args()

    res = run_pipeline(
        limit=args.limit,
        workers=args.workers,
        use_playwright=not args.no_playwright,
        sync_imap=args.sync_imap,
        send_email=args.send_email,
        skip_scrape=args.rebuild_dashboard,
        clean_refresh=args.clean_refresh,
    )

    if args.serve:
        subprocess.run([sys.executable, str(ROOT / "server.py")], check=False)
    elif args.open:
        subprocess.run(["open", res["dashboard_path"]], check=False)


if __name__ == "__main__":
    main()
