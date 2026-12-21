#!/usr/bin/env python3
"""
Fiat Lux Living — Automated Sunday 18:00 EST Newsletter Generator ($0 Stack)
Reads the real active roles from data/enriched_jobs.json, scores & selects the
Top 10 US AI/ML Infrastructure roles (prioritizing remote-eligible, explicit USD pay,
and freshest postings across diverse companies), and writes ready-to-send Markdown
for Beehiiv Free ($0 up to 2,500 subscribers) or Substack ($0/mo).
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "brand_config.json"
JOBS_PATH = BASE_DIR / "data" / "enriched_jobs.json"
OUT_MD_PATH = BASE_DIR / "data" / "issue_001_newsletter.md"


def score_role(job: Dict[str, Any]) -> tuple:
    is_remote = 1 if job.get("location", {}).get("us_remote_eligible") else 0
    has_real_salary = 0 if job.get("salary", {}).get("is_estimated") else 1
    max_sal = int(job.get("salary", {}).get("max_annual_usd", 0))
    fresh_score = -float(job.get("verification", {}).get("freshness_hours", 999))
    return (is_remote, has_real_salary, max_sal, fresh_score)


def select_top_10(jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    active = [j for j in jobs if j.get("lifecycle", {}).get("status") not in ("EXPIRED_FILLED", "ARCHIVED")]
    ranked = sorted(active, key=score_role, reverse=True)
    # Maximize company diversity first (1 role per company in top pass)
    picked: List[Dict[str, Any]] = []
    seen_companies: set[str] = set()
    for j in ranked:
        comp = j.get("company_name", "")
        if comp in seen_companies:
            continue
        picked.append(j)
        seen_companies.add(comp)
        if len(picked) == 10:
            return picked
    for j in ranked:
        if j not in picked:
            picked.append(j)
            if len(picked) == 10:
                break
    return picked


def main() -> int:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    brand = config["brand_name"]
    jobs = json.loads(JOBS_PATH.read_text(encoding="utf-8")) if JOBS_PATH.exists() else []
    top10 = select_top_10(jobs)

    if not top10:
        print("No active jobs found. Run scrapers/run_daily_pipeline.py --live first.", file=sys.stderr)
        return 1

    today_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
    lines = [
        f"# Top 10 US AI/ML Infrastructure Roles — {today_str}",
        "",
        f"*Curated by **{brand}** directly from public Ashby & Greenhouse ATS feeds. Every role verified active within 30 days with normalized USD compensation.*",
        "",
        "---",
        "",
    ]

    for idx, j in enumerate(top10, start=1):
        sal = j["salary"]["display_label"]
        loc = j["location"].get("raw_location_string", "Remote - United States")
        skills = ", ".join(j.get("required_skills", [])[:5]) or "AI/ML Infrastructure"
        excerpt = j.get("summary_excerpt", "").strip()
        if len(excerpt) > 160:
            excerpt = excerpt[:157].rsplit(" ", 1)[0] + "..."
        lines.extend([
            f"### {idx}. {j['title']} — **{j['company_name']}**",
            f"- **Compensation:** {sal}",
            f"- **Location:** {loc} ({j['experience_tier']})",
            f"- **Stack:** {skills}",
            f"- **Snapshot:** {excerpt}",
            f"- **[Apply Directly at {j['company_name']} →]({j['application_url']})**",
            "",
        ])

    lines.extend([
        "---",
        "",
        "### Want Roles 24 Hours Early?",
        "Free subscribers get this weekly Sunday 18:00 EST digest. Upgrade to **Insider Alerts ($19/mo USD)** once checkout links are active to get newly verified roles 24 hours before they hit the public board.",
        "",
        "### Hiring AI/ML Infrastructure Engineers?",
        "Reply to this email (or use our checkout link) to pin your role to the top of our board + sponsor next Sunday's digest for **$149 USD (30 days)**.",
        "",
        "---",
        f"*{brand} | [Insert physical mailing address before sending] | [Unsubscribe link inserted automatically by Beehiiv]*",
    ])

    OUT_MD_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[PASS] Generated Issue #1 ({len(top10)} roles across {len({j['company_name'] for j in top10})} companies) -> {OUT_MD_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
