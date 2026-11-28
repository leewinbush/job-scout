"""Store source observations separately from the user's decisions."""
import sqlite3
from datetime import date
from html import escape
from urllib.parse import urlsplit

DECISIONS = ("Review", "Ready", "Pass", "Applied")


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS jobs (
        url TEXT PRIMARY KEY, company TEXT NOT NULL, title TEXT NOT NULL,
        posted TEXT, checked TEXT NOT NULL, live TEXT NOT NULL,
        decision TEXT NOT NULL DEFAULT 'Review')""")
    return db


def record(db, *, url, company, title, posted, checked, live, today):
    if urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
        raise ValueError("Use the canonical HTTPS job URL.")
    if not company.strip() or not title.strip():
        raise ValueError("Company and role title are required.")
    if live not in ("open", "closed", "unknown"):
        raise ValueError("Expected open, closed or unknown.")
    if checked > today or (posted and posted > checked):
        raise ValueError("Check the posting and verification dates.")
    with db:
        db.execute("""INSERT INTO jobs(url, company, title, posted, checked, live)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET company=excluded.company,
            title=excluded.title, posted=CASE WHEN jobs.posted IS NULL THEN excluded.posted
            WHEN excluded.posted IS NULL THEN jobs.posted ELSE min(jobs.posted, excluded.posted) END,
            checked=excluded.checked, live=excluded.live
            WHERE excluded.checked >= jobs.checked""",
            (url, company, title, posted.isoformat() if posted else None, checked.isoformat(), live))


def classify(row, today, fresh_days, cutoff_days):
    if row["live"] != "open" or row["checked"] != today.isoformat() or not row["posted"]:
        return None
    age = (today - date.fromisoformat(row["posted"])).days
    if 0 <= age <= fresh_days:
        return "Fresh"
    if fresh_days < age <= cutoff_days:
        return "Eligible"
    return None


def render(db, today, fresh_days, cutoff_days):
    groups = {"Recommendations": [], "Tracked jobs": []}
    for row in db.execute("SELECT * FROM jobs ORDER BY posted DESC, company, title"):
        badge = classify(row, today, fresh_days, cutoff_days)
        group = "Recommendations" if badge and row["decision"] in ("Ready", "Review") else "Tracked jobs"
        summary = f'{row["company"]} — {row["title"]}'
        groups[group].append(f'<li><a href="{escape(row["url"], quote=True)}">{escape(summary)}</a>'
                             f' · {row["decision"]} · {badge or "Outside recommendations"}'
                             f' · {row["live"]} as of {row["checked"]}</li>')
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><title>Job Scout</title>',
             '<style>body{font:1rem/1.55 system-ui;max-width:65rem;margin:3rem auto;padding:0 1rem}li{margin:.6rem 0}</style>',
             f'<h1>Job Scout</h1><p>Board as of {today.isoformat()}</p>']
    for group, items in groups.items():
        parts.extend([f"<h2>{group}</h2>", "<ul>" + "".join(items) + "</ul>" if items else "<p>No jobs in this view.</p>"])
    return "\n".join(parts) + "</html>"
