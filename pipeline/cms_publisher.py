#!/usr/bin/env python3
"""
Programmatic US Niche Job Board - Module 3: Headless CMS Publisher,
Structured Data (JobPosting JSON-LD), Sitemap + Indexing API / IndexNow,
and 30-Day Expiration Logic.

NOTE (2026 Search Engine Compliance):
- Google/Bing retired legacy unauthenticated sitemap ping endpoints (404).
- JobPosting URLs use Google's official Indexing API (URL_UPDATED / URL_DELETED,
  default quota 200 req/day) + XML sitemap with accurate <lastmod> + IndexNow.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_JOBS_PATH = BASE_DIR / "data" / "enriched_jobs.json"
OUT_PAYLOAD_PATH = BASE_DIR / "data" / "webflow_payload_sample.json"
OUT_SITEMAP_PATH = BASE_DIR / "data" / "sitemap.xml"


def build_job_posting_jsonld(job: Dict[str, Any]) -> Dict[str, Any]:
    """Generate schema.org/JobPosting structured data for Google Jobs eligibility."""
    loc = job["location"]
    sal = job["salary"]
    payload: Dict[str, Any] = {
        "@context": "https://schema.org/",
        "@type": "JobPosting",
        "title": job["title"],
        "description": job["description_markdown"],
        "identifier": {
            "@type": "PropertyValue",
            "name": job["company_name"],
            "value": job["job_id"],
        },
        "datePosted": job["source"].get("posted_at_utc") or job["lifecycle"]["early_access_release_at_utc"],
        "validThrough": job["lifecycle"]["expires_at_utc"],
        "employmentType": job.get("employment_type", "FULL_TIME"),
        "hiringOrganization": {
            "@type": "Organization",
            "name": job["company_name"],
        },
        "directApply": True,
        "baseSalary": {
            "@type": "MonetaryAmount",
            "currency": "USD",
            "value": {
                "@type": "QuantitativeValue",
                "minValue": sal["min_annual_usd"],
                "maxValue": sal["max_annual_usd"],
                "unitText": "YEAR",
            },
        },
    }
    if loc.get("work_model") == "REMOTE":
        payload["jobLocationType"] = "TELECOMMUTE"
        payload["applicantLocationRequirements"] = {
            "@type": "Country",
            "name": "USA",
        }
    else:
        payload["jobLocation"] = {
            "@type": "Place",
            "address": {
                "@type": "PostalAddress",
                "addressLocality": loc.get("city") or "",
                "addressRegion": loc.get("state_code") or "",
                "addressCountry": "US",
            },
        }
    return payload


def build_webflow_v2_payload(job: Dict[str, Any], is_live: bool = True) -> Dict[str, Any]:
    """
    Build Webflow Data API v2 payload for:
    POST https://api.webflow.com/v2/collections/{collection_id}/items/live
    Header: Authorization: Bearer <WEBFLOW_API_TOKEN> (scope: cms:write)
    """
    jsonld = build_job_posting_jsonld(job)
    return {
        "isArchived": job["lifecycle"]["status"] in ("EXPIRED_FILLED", "ARCHIVED"),
        "isDraft": not is_live,
        "fieldData": {
            "name": job["title"],
            "slug": job["seo"]["slug"],
            "company-name": job["company_name"],
            "niche-slug": job["niche_slug"],
            "experience-tier": job["experience_tier"],
            "work-model": job["location"]["work_model"],
            "location-display": job["location"]["raw_location_string"],
            "us-remote-eligible": job["location"]["us_remote_eligible"],
            "salary-min-usd": job["salary"]["min_annual_usd"],
            "salary-max-usd": job["salary"]["max_annual_usd"],
            "salary-display": job["salary"]["display_label"],
            "salary-is-estimated": job["salary"]["is_estimated"],
            "required-skills": ", ".join(job["required_skills"]),
            "application-url": job["application_url"],
            "description-html": f"<p>{html.escape(job['description_markdown']).replace(chr(10), '</p><p>')}</p>",
            "summary-excerpt": job["summary_excerpt"],
            "meta-title": job["seo"]["meta_title"],
            "meta-description": job["seo"]["meta_description"],
            "semantic-tags": ", ".join(job["seo"]["semantic_tags"]),
            "featured-sticky": job["monetization"]["is_featured_sticky"],
            "listing-tier": job["monetization"]["listing_tier"],
            "status": job["lifecycle"]["status"],
            "early-access-until": job["lifecycle"]["public_release_at_utc"],
            "expires-at": job["lifecycle"]["expires_at_utc"],
            "json-ld-schema": json.dumps(jsonld),
        },
    }


def build_google_indexing_payload(url: str, action: str = "URL_UPDATED") -> Dict[str, str]:
    """
    POST https://indexing.googleapis.com/v3/urlNotifications:publish
    Requires Google Cloud Service Account added as Owner in Search Console.
    Valid actions: URL_UPDATED (new/edited JobPosting) or URL_DELETED (expired/filled).
    """
    assert action in ("URL_UPDATED", "URL_DELETED")
    return {"url": url, "type": action}


def build_indexnow_payload(host: str, key: str, urls: List[str]) -> Dict[str, Any]:
    """POST https://api.indexnow.org/indexnow (Bing, Yandex, Seznam, Naver)."""
    return {
        "host": host,
        "key": key,
        "keyLocation": f"https://{host}/{key}.txt",
        "urlList": urls,
    }


def generate_sitemap_xml(jobs: List[Dict[str, Any]], base_domain: str = "https://www.infracareers.us") -> str:
    urlset = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")

    hubs = set()
    for job in jobs:
        if job["lifecycle"]["status"] in ("EXPIRED_FILLED", "ARCHIVED"):
            continue
        url_el = ET.SubElement(urlset, "url")
        ET.SubElement(url_el, "loc").text = job["seo"]["canonical_url"]
        ET.SubElement(url_el, "lastmod").text = job["verification"]["last_verified_at_utc"][:10]
        ET.SubElement(url_el, "changefreq").text = "daily"
        ET.SubElement(url_el, "priority").text = "0.9" if job["monetization"]["is_featured_sticky"] else "0.7"
        for hub in job["seo"].get("programmatic_hub_paths", []):
            hubs.add(hub)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for hub in sorted(hubs):
        url_el = ET.SubElement(urlset, "url")
        ET.SubElement(url_el, "loc").text = f"{base_domain}{hub}"
        ET.SubElement(url_el, "lastmod").text = today
        ET.SubElement(url_el, "changefreq").text = "daily"
        ET.SubElement(url_el, "priority").text = "0.8"

    return ET.tostring(urlset, encoding="unicode", xml_declaration=True)


def run_expiration_sweep(jobs: List[Dict[str, Any]], now: datetime | None = None) -> Dict[str, Any]:
    """Archive jobs past 30 days and emit URL_DELETED indexing events."""
    now = now or datetime.now(timezone.utc)
    expired_urls: List[str] = []
    for job in jobs:
        exp = datetime.fromisoformat(job["lifecycle"]["expires_at_utc"].replace("Z", "+00:00"))
        if now >= exp and job["lifecycle"]["status"] not in ("EXPIRED_FILLED", "ARCHIVED"):
            job["lifecycle"]["status"] = "EXPIRED_FILLED"
            job["lifecycle"]["index_status"] = "URL_DELETED_SENT"
            expired_urls.append(job["seo"]["canonical_url"])
    return {
        "expired_count": len(expired_urls),
        "google_url_deleted_requests": [build_google_indexing_payload(u, "URL_DELETED") for u in expired_urls],
    }


def run_self_test() -> int:
    if not DATA_JOBS_PATH.exists():
        print(f"Missing {DATA_JOBS_PATH}. Run ats_scraper.py --self-test first.", file=sys.stderr)
        return 1
    jobs = json.loads(DATA_JOBS_PATH.read_text(encoding="utf-8"))
    payload = build_webflow_v2_payload(jobs[0], is_live=True)
    OUT_PAYLOAD_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    sitemap = generate_sitemap_xml(jobs)
    OUT_SITEMAP_PATH.write_text(sitemap, encoding="utf-8")

    # Simulate day 31 expiration sweep on a deep copy
    future_now = datetime.now(timezone.utc) + timedelta(days=31)
    sweep_result = run_expiration_sweep(json.loads(json.dumps(jobs)), now=future_now)
    assert sweep_result["expired_count"] == len(jobs)

    print(f"[PASS] Wrote Webflow v2 payload -> {OUT_PAYLOAD_PATH}")
    print(f"[PASS] Wrote XML sitemap ({len(sitemap)} bytes) -> {OUT_SITEMAP_PATH}")
    print(f"[PASS] Expiration sweep simulation archived {sweep_result['expired_count']} jobs cleanly")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="CMS Publisher & Indexing Generator")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    print("Run with --self-test to generate Webflow v2 payload and sitemap.xml from enriched jobs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
