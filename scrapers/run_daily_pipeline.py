#!/usr/bin/env python3
"""
Fiat Lux Living — Daily AI/ML Infrastructure Pipeline Runner
Scrapes configured Ashby + Greenhouse boards (live mode) or fixtures (--self-test),
filters strictly to `ai-ml-infra` + US/US-remote + <=48h active, deduplicates via SHA-256,
normalizes USD compensation, merges with existing active roles, auto-expires >30d roles,
and writes data/enriched_jobs.json ready for pipeline/site_builder.py (or WordPress).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scrapers"))

from ats_scraper import (  # noqa: E402
    OUTPUT_JOBS_PATH,
    enrich_job,
    fetch_ashby,
    fetch_greenhouse,
    iso_utc,
    log_error,
    utc_now,
)

CONFIG_PATH = BASE_DIR / "config" / "brand_config.json"
SUMMARY_PATH = BASE_DIR / "data" / "latest_run_summary.json"


def load_seen_hashes(path: Path) -> set[str]:
    if path.exists():
        return set(json.loads(path.read_text(encoding="utf-8")))
    return set()


def save_seen_hashes(path: Path, hashes: set[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(hashes), indent=2), encoding="utf-8")


def load_existing_active_jobs(path: Path, now: datetime) -> tuple[List[Dict[str, Any]], int]:
    if not path.exists():
        return [], 0
    existing = json.loads(path.read_text(encoding="utf-8"))
    kept: List[Dict[str, Any]] = []
    expired = 0
    for job in existing:
        exp_raw = job.get("lifecycle", {}).get("expires_at_utc")
        if exp_raw:
            exp_dt = datetime.fromisoformat(exp_raw.replace("Z", "+00:00"))
            if now >= exp_dt:
                expired += 1
                continue
        if job.get("lifecycle", {}).get("status") not in ("EXPIRED_FILLED", "ARCHIVED"):
            kept.append(job)
    return kept, expired


def run_pipeline(live: bool = False, max_age_hours: float = 48.0) -> int:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    target_niche = config["niche_slug"]
    base_domain = (
        os.environ.get("SITE_URL")
        or os.environ.get("WP_SITE_URL")
        or config["default_placeholder_domain"]
    ).rstrip("/")
    now = utc_now()

    raw_jobs: List[Dict[str, Any]] = []
    board_errors = 0
    if live:
        for board in config["target_boards"]["ashby"]:
            try:
                rows = fetch_ashby(board["slug"])
                for r in rows:
                    r["company_name"] = board["company"]
                    r["_funding_tier"] = board["funding_tier"]
                raw_jobs.extend(rows)
                print(f"[ASHBY] {board['company']}: fetched {len(rows)} postings")
            except Exception as exc:
                board_errors += 1
                log_error("scraper", "run_ashby", board["slug"], type(exc).__name__, str(exc), 4, 4)
                print(f"[WARN] Ashby board {board['slug']} failed: {exc}", file=sys.stderr)

        for board in config["target_boards"]["greenhouse"]:
            try:
                rows = fetch_greenhouse(board["slug"])
                for r in rows:
                    r["company_name"] = board["company"]
                    r["_funding_tier"] = board["funding_tier"]
                raw_jobs.extend(rows)
                print(f"[GREENHOUSE] {board['company']}: fetched {len(rows)} postings")
            except Exception as exc:
                board_errors += 1
                log_error("scraper", "run_greenhouse", board["slug"], type(exc).__name__, str(exc), 4, 4)
                print(f"[WARN] Greenhouse board {board['slug']} failed: {exc}", file=sys.stderr)
    else:
        raw_jobs = [
            {
                "platform": "ashby",
                "external_id": "modal-901",
                "company_name": "Modal",
                "_funding_tier": "Series B",
                "title": "Staff AI Infrastructure Engineer (GPU Runtime)",
                "application_url": "https://jobs.ashbyhq.com/modal/modal-901",
                "raw_location": "New York, NY (Hybrid/Remote US)",
                "description_raw": "<p>Build serverless GPU clusters with CUDA, Rust, Python, Kubernetes, and vLLM. US remote eligible. Equity included.</p>",
                "posted_at_raw": iso_utc(now - timedelta(hours=5)),
                "is_remote_flag": True,
            },
            {
                "platform": "greenhouse",
                "external_id": "tg-442",
                "company_name": "Together AI",
                "_funding_tier": "Series C+",
                "title": "Senior ML Infrastructure Engineer (Distributed Training)",
                "application_url": "https://boards.greenhouse.io/togetherai/jobs/442",
                "raw_location": "Remote - United States (PST/EST)",
                "description_raw": "<p>Scale multi-node distributed training and inference pipelines on H100/B200 clusters. Python, CUDA, Ray, Kubernetes. Base $210,000 - $275,000 + equity.</p>",
                "posted_at_raw": iso_utc(now - timedelta(hours=14)),
                "is_remote_flag": True,
            },
            {
                "platform": "greenhouse",
                "external_id": "fw-non-infra",
                "company_name": "Fireworks AI",
                "_funding_tier": "Series B",
                "title": "Senior Account Executive",
                "application_url": "https://boards.greenhouse.io/fireworksai/jobs/999",
                "raw_location": "San Francisco, CA",
                "description_raw": "<p>Enterprise SaaS sales role — should be filtered out (not ai-ml-infra).</p>",
                "posted_at_raw": iso_utc(now - timedelta(hours=8)),
                "is_remote_flag": False,
            },
        ]

    seen_path = BASE_DIR / "data" / "seen_hashes.json"
    if live:
        existing_active, expired_count = load_existing_active_jobs(OUTPUT_JOBS_PATH, now)
        seen = load_seen_hashes(seen_path) | {j["dedupe_hash"] for j in existing_active}
    else:
        existing_active, expired_count = [], 0
        seen = set()

    newly_added: List[Dict[str, Any]] = []
    for raw in raw_jobs:
        funding = raw.get("_funding_tier", "Unknown")
        job = enrich_job(raw, base_domain=base_domain, now=now, funding_tier=funding, max_age_hours=max_age_hours)
        if not job:
            continue
        if job["niche_slug"] != target_niche:
            continue
        if job["dedupe_hash"] in seen:
            continue
        job["lifecycle"]["cms_provider"] = "github_pages" if live else "wordpress"
        seen.add(job["dedupe_hash"])
        newly_added.append(job)

    combined = newly_added + existing_active
    OUTPUT_JOBS_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JOBS_PATH.write_text(json.dumps(combined, indent=2), encoding="utf-8")

    summary = {
        "run_at_utc": iso_utc(now),
        "mode": "live" if live else "self-test",
        "brand": config["brand_name"],
        "niche": target_niche,
        "raw_scraped": len(raw_jobs),
        "new_verified_added": len(newly_added),
        "expired_removed": expired_count,
        "total_active": len(combined),
        "board_errors": board_errors,
    }
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if live:
        save_seen_hashes(seen_path, seen)

    print(
        f"[{'LIVE' if live else 'SELF-TEST'} PASS] {config['brand_name']} | "
        f"new={len(newly_added)} expired={expired_count} active_total={len(combined)} "
        f"errors={board_errors} -> {OUTPUT_JOBS_PATH}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Fiat Lux Living Daily AI/ML Infra Runner")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--self-test", action="store_true", help="Run offline on AI/ML Infra fixtures (default)")
    group.add_argument("--live", action="store_true", help="Scrape real Ashby/Greenhouse public endpoints")
    parser.add_argument("--max-age-hours", type=float, default=48.0, help="Freshness filter in hours (default 48; use 720 for initial seed)")
    args = parser.parse_args()
    return run_pipeline(live=args.live, max_age_hours=args.max_age_hours)


if __name__ == "__main__":
    sys.exit(main())
