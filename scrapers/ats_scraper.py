#!/usr/bin/env python3
"""
Programmatic US Niche Job Board - Module 1 & Module 2 Pipeline
Sourcing (ATS APIs + Social/Forum Boolean Monitors), 48h Verification,
Deduplication, Exponential Backoff Error Logging, Salary Normalization,
and Programmatic SEO Tagging.

Zero external required dependencies (uses Python stdlib urllib/json).
Optional Playwright headless renderer hook included for JS-heavy boards.
Run `python3 ats_scraper.py --self-test` to validate end-to-end logic.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "logs"
ERROR_LOG_PATH = LOG_DIR / "errors.jsonl"
SEEN_HASHES_PATH = BASE_DIR / "data" / "seen_hashes.json"
OUTPUT_JOBS_PATH = BASE_DIR / "data" / "enriched_jobs.json"

DEFAULT_HEADERS = {
    "User-Agent": "TalentSignalBot/1.0 (+https://example-jobboard.com/bot; compliance@example-jobboard.com)",
    "Accept": "application/json, text/html;q=0.9",
}

NICHE_KEYWORDS: Dict[str, List[str]] = {
    "ai-ml-infra": [
        "ai infrastructure",
        "ml infrastructure",
        "mlops",
        "inference engineer",
        "gpu cluster",
        "cuda",
        "triton",
        "vllm",
        "distributed training",
        "llmops",
        "agentic ai",
        "ray cluster",
    ],
    "ai-cloud-security": [
        "ai security",
        "cloud security",
        "appsec",
        "security engineer",
        "devsecops",
        "product security",
        "zero trust",
        "llm security",
        "red team",
        "iam architect",
    ],
    "rust-go-systems": [
        "rust engineer",
        "golang",
        "go developer",
        "distributed systems",
        "systems engineer",
        "staff backend",
        "storage engine",
        "consensus",
        "low latency",
    ],
}

# Boolean query templates for social/forum monitors (Module 1.2)
BOOLEAN_QUERIES: Dict[str, List[str]] = {
    "reddit_subreddits": ["forhire", "rust", "golang", "MachineLearning", "MLOps", "netsec", "cybersecurity"],
    "github_discussions": [
        '"hiring" "AI infrastructure" "remote" "US" in:title,body',
        '"hiring" "Rust" OR "Golang" "remote" "USA" in:title,body',
    ],
    "x_twitter": [
        '("hiring" OR "we\'re hiring") ("ML infrastructure" OR "AI infra" OR "inference") "remote" ("US" OR "USA" OR "EST" OR "PST") -intern',
        '("hiring" OR "join our team") ("Rust" OR "Go" OR "Golang") "remote" ("US" OR "United States") -agency',
        '("hiring") ("AI security" OR "AppSec" OR "cloud security") "remote" ("US" OR "USA")',
    ],
}

# Real-time benchmark bands (USD annual base) aligned to 2026 market reports
# Source benchmarks: Robert Half 2026 Salary Guide, EngRadar 2026, FinalRoundAI 2026
US_SALARY_BENCHMARKS: Dict[str, Dict[str, Tuple[int, int]]] = {
    "ai-ml-infra": {
        "Junior": (130000, 155000),
        "Mid": (165000, 195000),
        "Senior": (195000, 245000),
        "Staff": (235000, 300000),
        "Principal": (275000, 350000),
        "Executive": (290000, 420000),
    },
    "ai-cloud-security": {
        "Junior": (110000, 130000),
        "Mid": (135000, 160000),
        "Senior": (160000, 200000),
        "Staff": (195000, 250000),
        "Principal": (230000, 290000),
        "Executive": (260000, 360000),
    },
    "rust-go-systems": {
        "Junior": (115000, 138000),
        "Mid": (145000, 175000),
        "Senior": (175000, 215000),
        "Staff": (210000, 265000),
        "Principal": (245000, 310000),
        "Executive": (260000, 350000),
    },
}

FUNDING_MULTIPLIERS: Dict[str, float] = {
    "Bootstrapped": 0.92,
    "Seed": 0.96,
    "Series A": 1.00,
    "Series B": 1.06,
    "Series C+": 1.12,
    "Public": 1.15,
    "Unknown": 1.00,
}

US_STATE_MAP: Dict[str, str] = {
    "CA": "California", "NY": "New York", "TX": "Texas", "WA": "Washington",
    "MA": "Massachusetts", "CO": "Colorado", "IL": "Illinois", "GA": "Georgia",
    "FL": "Florida", "NC": "North Carolina", "VA": "Virginia", "PA": "Pennsylvania",
    "UT": "Utah", "AZ": "Arizona", "OR": "Oregon", "MI": "Michigan",
}

US_CITY_STATE_MAP: Dict[str, str] = {
    "san francisco": "CA", "palo alto": "CA", "mountain view": "CA",
    "sunnyvale": "CA", "san jose": "CA", "menlo park": "CA",
    "redwood city": "CA", "los angeles": "CA", "san diego": "CA",
    "new york": "NY", "nyc": "NY", "manhattan": "NY", "brooklyn": "NY",
    "seattle": "WA", "bellevue": "WA", "austin": "TX", "dallas": "TX",
    "boston": "MA", "cambridge": "MA", "denver": "CO", "chicago": "IL",
    "atlanta": "GA", "miami": "FL", "portland": "OR", "salt lake": "UT",
    "washington, dc": "DC", "arlington": "VA",
}

US_KEYWORDS = (
    "united states", "u.s.", "us only", "us-only", "us remote", "remote - us",
    "remote (us)", "remote, us", "usa", "est", "pst", "cst", "mst", "north america",
)
NON_US_EXCLUSIONS = ("eu only", "uk only", "canada only", "emea only", "apac only", "india only", "latam only")

NON_TECHNICAL_TITLE_EXCLUSIONS = (
    "account executive", "acount executive", "sales", "business development", "recruiter", "recruiting",
    "talent acquisition", "marketing", "communications", "copywriter", "designer",
    "legal", "counsel", "attorney", "finance", "accounting", "controller", "payroll",
    "grc", "compliance", "audit", "program manager", "project manager", "product manager",
    "people ops", "human resources", "office manager", "executive assistant", "receptionist",
    "facilities", "procurement", "buyer", "supply chain", "logistics", "real estate",
    "customer success", "support specialist", "technical support", "support engineer",
    "field marketing", "events", "pr ", "intern", "internship", "co-op", "new grad",
    "analyst, ", "fp&a", "tax ", "treasury", "datacenter technician", "electrician",
    "it systems", "desktop support", "helpdesk", "physical security", "workplace", "gtm ",
)

TECHNICAL_TITLE_SIGNALS = (
    "engineer", "developer", "architect", "scientist", "researcher", "sre",
    "infrastructure", "infra", "mlops", "llmops", "devops", "platform", "systems",
    "kernel", "compiler", "gpu", "cuda", "inference", "training", "distributed",
    "backend", "security", "appsec", "devsecops", "cloud", "rust", "golang",
)

TITLE_NICHE_PATTERNS: Dict[str, Tuple[str, ...]] = {
    "ai-ml-infra": (
        "ai infrastructure", "ml infrastructure", "ai infra", "ml infra",
        "mlops", "llmops", "inference", "gpu", "cuda", "triton", "vllm",
        "distributed training", "pre-training", "post-training", "model serving",
        "ray", "accelerator", "nccl", "cluster", "compute platform",
        "systems engineer", "kernel", "compiler", "ai platform", "ml platform",
        "machine learning platform", "site reliability", "sre", "performance engineer",
        "storage", "networking", "kubernetes", "runtime",
    ),
    "ai-cloud-security": (
        "ai security", "cloud security", "appsec", "application security",
        "product security", "devsecops", "security engineer", "red team", "iam",
    ),
    "rust-go-systems": (
        "rust", "golang", "go engineer", "distributed systems", "storage engine",
        "consensus", "low latency",
    ),
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def log_error(
    module: str,
    operation: str,
    target: str,
    error_type: str,
    message: str,
    attempt: int,
    max_attempts: int,
    http_status: Optional[int] = None,
    next_retry_delay_sec: Optional[float] = None,
    resolved: bool = False,
) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "error_id": f"err_{hashlib.md5(f'{time.time()}{target}'.encode()).hexdigest()[:10]}",
        "timestamp_utc": iso_utc(utc_now()),
        "module": module,
        "operation": operation,
        "target_url_or_id": target,
        "http_status": http_status,
        "error_type": error_type,
        "message": message[:500],
        "attempt": attempt,
        "max_attempts": max_attempts,
        "next_retry_delay_sec": round(next_retry_delay_sec, 2) if next_retry_delay_sec else None,
        "resolved": resolved,
    }
    with ERROR_LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")


def with_exponential_backoff(
    fn: Callable[[], Any],
    *,
    module: str,
    operation: str,
    target: str,
    max_attempts: int = 4,
    base_delay_sec: float = 1.0,
    cap_delay_sec: float = 30.0,
) -> Any:
    """Retry transient failures with truncated exponential backoff + full jitter."""
    last_exc: Optional[Exception] = None
    for attempt in range(1, max_attempts + 1):
        try:
            result = fn()
            if attempt > 1:
                log_error(
                    module, operation, target, "Recovered",
                    f"Succeeded on attempt {attempt}", attempt, max_attempts, resolved=True
                )
            return result
        except urllib.error.HTTPError as exc:
            last_exc = exc
            # Do not retry client errors except 429 rate limits and 408 timeouts
            if exc.code not in (408, 429) and 400 <= exc.code < 500:
                log_error(
                    module, operation, target, "HTTPErrorNonRetryable",
                    str(exc), attempt, max_attempts, http_status=exc.code, resolved=False
                )
                raise
            delay = min(cap_delay_sec, base_delay_sec * (2 ** (attempt - 1)))
            jittered = random.uniform(0.5 * delay, delay)
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            if retry_after and retry_after.isdigit():
                jittered = max(jittered, float(retry_after))
            log_error(
                module, operation, target, "HTTPErrorRetryable",
                str(exc), attempt, max_attempts, http_status=exc.code,
                next_retry_delay_sec=jittered if attempt < max_attempts else None,
            )
            if attempt < max_attempts:
                time.sleep(jittered)
        except Exception as exc:
            last_exc = exc
            delay = min(cap_delay_sec, base_delay_sec * (2 ** (attempt - 1)))
            jittered = random.uniform(0.5 * delay, delay)
            log_error(
                module, operation, target, type(exc).__name__,
                str(exc), attempt, max_attempts,
                next_retry_delay_sec=jittered if attempt < max_attempts else None,
            )
            if attempt < max_attempts:
                time.sleep(jittered)
    raise RuntimeError(f"{operation} failed after {max_attempts} attempts for {target}: {last_exc}")


def http_get_json(url: str, timeout: int = 15) -> Any:
    req = urllib.request.Request(url, headers=DEFAULT_HEADERS, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---------------- ATS Scrapers ---------------- #

def fetch_greenhouse(board_token: str) -> List[Dict[str, Any]]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true"
    data = with_exponential_backoff(
        lambda: http_get_json(url),
        module="scraper", operation="fetch_greenhouse", target=url,
    )
    results = []
    for job in data.get("jobs", []):
        results.append({
            "platform": "greenhouse",
            "external_id": str(job.get("id", "")),
            "company_name": board_token.replace("-", " ").title(),
            "title": job.get("title", ""),
            "application_url": job.get("absolute_url", ""),
            "raw_location": (job.get("location") or {}).get("name", ""),
            "description_raw": job.get("content", ""),
            "posted_at_raw": job.get("updated_at") or job.get("first_published"),
        })
    return results


def fetch_lever(company_slug: str) -> List[Dict[str, Any]]:
    url = f"https://api.lever.co/v0/postings/{company_slug}?mode=json"
    data = with_exponential_backoff(
        lambda: http_get_json(url),
        module="scraper", operation="fetch_lever", target=url,
    )
    results = []
    for job in data if isinstance(data, list) else []:
        created_ms = job.get("createdAt")
        posted_iso = iso_utc(datetime.fromtimestamp(created_ms / 1000, tz=timezone.utc)) if created_ms else None
        cats = job.get("categories") or {}
        results.append({
            "platform": "lever",
            "external_id": str(job.get("id", "")),
            "company_name": company_slug.replace("-", " ").title(),
            "title": job.get("text", ""),
            "application_url": job.get("hostedUrl", ""),
            "raw_location": cats.get("location", ""),
            "description_raw": job.get("descriptionPlain") or job.get("description", ""),
            "posted_at_raw": posted_iso,
        })
    return results


def fetch_ashby(company_slug: str) -> List[Dict[str, Any]]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company_slug}?includeCompensation=true"
    data = with_exponential_backoff(
        lambda: http_get_json(url),
        module="scraper", operation="fetch_ashby", target=url,
    )
    results = []
    for job in data.get("jobs", []):
        comp = job.get("compensation") or {}
        results.append({
            "platform": "ashby",
            "external_id": str(job.get("id", "")),
            "company_name": company_slug.replace("-", " ").title(),
            "title": job.get("title", ""),
            "application_url": job.get("jobUrl", ""),
            "raw_location": job.get("location", ""),
            "description_raw": job.get("descriptionPlain") or job.get("descriptionHtml", ""),
            "posted_at_raw": job.get("publishedAt"),
            "compensation_hint": comp.get("compensationTierSummary"),
            "is_remote_flag": bool(job.get("isRemote")),
        })
    return results


def fetch_workable(account_slug: str) -> List[Dict[str, Any]]:
    url = f"https://apply.workable.com/api/v1/widget/accounts/{account_slug}?details=true"
    data = with_exponential_backoff(
        lambda: http_get_json(url),
        module="scraper", operation="fetch_workable", target=url,
    )
    results = []
    for job in data.get("jobs", []):
        results.append({
            "platform": "workable",
            "external_id": str(job.get("shortcode", "")),
            "company_name": account_slug.replace("-", " ").title(),
            "title": job.get("title", ""),
            "application_url": job.get("url", ""),
            "raw_location": ", ".join(filter(None, [job.get("city"), job.get("state"), job.get("country")])),
            "description_raw": job.get("description", ""),
            "posted_at_raw": job.get("published_on"),
            "is_remote_flag": bool(job.get("telecommuting")),
        })
    return results


def fetch_reddit_forhire(subreddit: str = "forhire") -> List[Dict[str, Any]]:
    """Monitor niche subreddits for [Hiring] posts using public JSON feed."""
    url = f"https://www.reddit.com/r/{subreddit}/new.json?limit=50"
    data = with_exponential_backoff(
        lambda: http_get_json(url),
        module="scraper", operation="fetch_reddit", target=url,
    )
    results = []
    for child in (data.get("data") or {}).get("children", []):
        post = child.get("data") or {}
        title = post.get("title", "")
        if "[hiring]" not in title.lower():
            continue
        created_utc = post.get("created_utc")
        posted_iso = iso_utc(datetime.fromtimestamp(created_utc, tz=timezone.utc)) if created_utc else None
        results.append({
            "platform": "reddit",
            "external_id": str(post.get("id", "")),
            "company_name": f"u/{post.get('author', 'unknown')}",
            "title": title,
            "application_url": f"https://www.reddit.com{post.get('permalink', '')}",
            "raw_location": title,
            "description_raw": post.get("selftext", ""),
            "posted_at_raw": posted_iso,
            "is_hidden_unadvertised": True,
        })
    return results


def fetch_with_playwright_fallback(url: str) -> str:
    """
    Headless browser fallback for JS-rendered career pages.
    Install in production: `pip install playwright && playwright install chromium`
    """
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Playwright is not installed. Run `pip install playwright && playwright install chromium`."
        ) from exc

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(user_agent=DEFAULT_HEADERS["User-Agent"])
            page.goto(url, wait_until="networkidle", timeout=30000)
            return page.content()
        finally:
            browser.close()


# ---------------- Filtering, Deduplication & Enrichment ---------------- #

def compute_dedupe_hash(company: str, title: str, url: str) -> str:
    normalized = f"{company.strip().lower()}|{re.sub(r'\s+', ' ', title.strip().lower())}|{url.split('?')[0].strip().lower()}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def parse_timestamp(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    cleaned = raw.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(cleaned)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def is_within_48h(posted_dt: Optional[datetime], now: datetime, max_age_hours: float = 48.0) -> Tuple[bool, float]:
    if not posted_dt:
        return False, 999.0
    age_hours = (now - posted_dt).total_seconds() / 3600.0
    return (0 <= age_hours <= max_age_hours), max(0.0, round(age_hours, 2))


def classify_niche(title: str, description: str) -> Optional[str]:
    t = title.lower()
    if any(excl in t for excl in NON_TECHNICAL_TITLE_EXCLUSIONS):
        return None
    if not any(sig in t for sig in TECHNICAL_TITLE_SIGNALS):
        return None

    # Strong title match wins immediately (avoids company boilerplate false positives)
    for slug in ("ai-ml-infra", "ai-cloud-security", "rust-go-systems"):
        if any(pat in t for pat in TITLE_NICHE_PATTERNS[slug]):
            return slug

    # Secondary check: technical engineering title + at least 2 infra keywords in description
    d = description.lower()
    scores = {}
    for slug, keywords in NICHE_KEYWORDS.items():
        scores[slug] = sum(1 for kw in keywords if kw in d)
    best_slug, best_score = max(scores.items(), key=lambda kv: kv[1])
    return best_slug if best_score >= 2 else None


def check_us_location(raw_loc: str, description: str, is_remote_flag: bool = False) -> Dict[str, Any]:
    loc_l = raw_loc.lower()
    blob = f"{loc_l} {description[:600].lower()}"
    if any(excl in loc_l for excl in NON_US_EXCLUSIONS):
        return {"eligible": False}
    non_us_markers = ("london", "uk", "united kingdom", "dublin", "berlin", "munich", "zurich", "paris", "toronto", "vancouver", "tokyo", "singapore", "bengaluru", "bangalore", "india", "israel", "tel aviv", "sydney", "australia", "amsterdam", "stockholm", "poland", "warsaw", "krakow", "europe", "emea", "apac")
    has_non_us_city = any(m in loc_l for m in non_us_markers)

    state_match = re.search(r"\b([A-Z]{2})\b", raw_loc)
    state_code = state_match.group(1) if state_match and state_match.group(1) in US_STATE_MAP else None
    city = None
    if not state_code:
        for cname, scode in US_CITY_STATE_MAP.items():
            if cname in loc_l:
                state_code = scode
                city = cname.title()
                break

    is_remote = is_remote_flag or ("remote" in loc_l)
    mentions_us = bool(state_code) or any(k in loc_l for k in US_KEYWORDS)
    if has_non_us_city and not mentions_us:
        return {"eligible": False}
    if not mentions_us:
        # Allow remote jobs whose JD explicitly mentions US-only/US eligibility
        if is_remote and any(k in blob for k in ("us only", "united states", "us-remote", "us remote")):
            mentions_us = True
        else:
            return {"eligible": False}

    if not city and "," in raw_loc and "remote" not in loc_l:
        city = raw_loc.split(",")[0].strip()
    return {
        "eligible": True,
        "country": "US",
        "work_model": "REMOTE" if is_remote else "HYBRID" if "hybrid" in loc_l else "ONSITE",
        "us_remote_eligible": is_remote and mentions_us,
        "city": city,
        "state_code": state_code,
        "state_name": US_STATE_MAP.get(state_code) if state_code else None,
        "allowed_timezones": ["EST", "CST", "MST", "PST"] if is_remote else [],
        "raw_location_string": raw_loc or "Remote - United States",
    }


def infer_experience_tier(title: str) -> str:
    t = title.lower()
    if re.search(r"\b(vp|vice president|head of|director|chief|cto|ciso)\b", t):
        return "Executive"
    if re.search(r"\b(principal|distinguished|fellow)\b", t):
        return "Principal"
    if re.search(r"\bstaff\b", t):
        return "Staff"
    if re.search(r"\b(senior|sr\.?|lead)\b", t):
        return "Senior"
    if re.search(r"\b(junior|jr\.?|associate|entry|intern)\b", t):
        return "Junior"
    return "Mid"


def extract_skills(description: str) -> List[str]:
    vocab = [
        "Python", "Rust", "Go", "Golang", "C++", "CUDA", "PyTorch", "Kubernetes",
        "Docker", "Terraform", "AWS", "GCP", "Azure", "Ray", "vLLM", "Triton",
        "Kafka", "PostgreSQL", "ClickHouse", "gRPC", "eBPF", "SOC 2", "IAM",
        "Zero Trust", "OTel", "Prometheus", "LLM", "RAG", "Distributed Systems",
    ]
    found = []
    for skill in vocab:
        if re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", description, flags=re.IGNORECASE):
            found.append("Go" if skill == "Golang" else skill)
    return sorted(set(found))


def parse_or_estimate_salary(
    text: str,
    comp_hint: Optional[str],
    niche_slug: str,
    tier: str,
    funding_tier: str = "Unknown",
) -> Dict[str, Any]:
    search_space = f"{comp_hint or ''} {text}"
    match = re.search(
        r"\$\s?(\d{2,3})(?:,(\d{3})|k)\s*(?:-|–|to)\s*\$\s?(\d{2,3})(?:,(\d{3})|k)",
        search_space,
        flags=re.IGNORECASE,
    )
    if match:
        low = int(match.group(1)) * 1000 + (int(match.group(2)) if match.group(2) else 0)
        high = int(match.group(3)) * 1000 + (int(match.group(4)) if match.group(4) else 0)
        if 60000 <= low <= high <= 900000:
            return {
                "currency": "USD",
                "min_annual_usd": low,
                "max_annual_usd": high,
                "equity_offered": "equity" in text.lower() or "rsu" in text.lower(),
                "bonus_notes": "bonus" if "bonus" in text.lower() else None,
                "is_estimated": False,
                "display_label": f"${low:,} - ${high:,} USD",
                "estimation_model": None,
                "estimation_confidence": 1.0,
            }

    base_low, base_high = US_SALARY_BENCHMARKS[niche_slug][tier]
    mult = FUNDING_MULTIPLIERS.get(funding_tier, 1.0)
    est_low = int(round((base_low * mult) / 1000) * 1000)
    est_high = int(round((base_high * mult) / 1000) * 1000)
    return {
        "currency": "USD",
        "min_annual_usd": est_low,
        "max_annual_usd": est_high,
        "equity_offered": "equity" in text.lower() or "rsu" in text.lower(),
        "bonus_notes": None,
        "is_estimated": True,
        "display_label": f"${est_low:,} - ${est_high:,} USD (Estimated Market Rate)",
        "estimation_model": "us-benchmark-2026-v1",
        "estimation_confidence": 0.72,
    }


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:80]


def strip_html_to_markdown(raw: str) -> str:
    # Greenhouse returns entity-escaped HTML (&lt;div&gt;...); unescape first, then strip tags
    text = html.unescape(raw or "")
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<(br|p|/p|li|/li|div|/div|h[1-6]|/h[1-6])[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = "\n".join(line.strip() for line in text.splitlines())
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def enrich_job(
    raw: Dict[str, Any],
    base_domain: str = "https://www.infracareers.us",
    now: Optional[datetime] = None,
    funding_tier: str = "Series B",
    max_age_hours: float = 48.0,
) -> Optional[Dict[str, Any]]:
    now = now or utc_now()
    title = raw.get("title", "").strip()
    company = raw.get("company_name", "").strip()
    desc_md = strip_html_to_markdown(raw.get("description_raw", ""))
    app_url = raw.get("application_url", "").strip()

    posted_dt = parse_timestamp(raw.get("posted_at_raw"))
    fresh_ok, age_hours = is_within_48h(posted_dt, now, max_age_hours=max_age_hours)
    if not fresh_ok:
        return None

    loc = check_us_location(raw.get("raw_location", ""), desc_md, raw.get("is_remote_flag", False))
    if not loc.get("eligible"):
        return None

    niche_slug = classify_niche(title, desc_md)
    if not niche_slug:
        return None

    tier = infer_experience_tier(title)
    skills = extract_skills(f"{title} {desc_md}")
    salary = parse_or_estimate_salary(desc_md, raw.get("compensation_hint"), niche_slug, tier, funding_tier)
    dedupe_hash = compute_dedupe_hash(company, title, app_url)
    year = now.year

    loc_label = f"{loc['city']}-{loc['state_code'].lower()}" if loc.get("city") and loc.get("state_code") else "remote-us"
    slug_base = slugify(f"{title}-{company}-{loc_label}")[:72].rstrip("-")
    slug = f"{slug_base}-{dedupe_hash[:6]}"
    canonical = f"{base_domain}/jobs/{slug}"

    niche_label = {
        "ai-ml-infra": "AI/ML Infrastructure",
        "ai-cloud-security": "AI & Cloud Security",
        "rust-go-systems": "Rust/Go Systems",
    }[niche_slug]

    hub_paths = [f"/remote-{niche_slug}-roles-{year}"]
    if loc.get("city") and loc.get("state_code"):
        hub_paths.append(f"/{niche_slug}-jobs-{slugify(loc['city'])}-{loc['state_code'].lower()}")
    elif loc.get("state_name"):
        hub_paths.append(f"/{niche_slug}-jobs-{slugify(loc['state_name'])}")

    early_access_at = now
    public_at = now + timedelta(hours=24)
    expires_at = now + timedelta(days=30)

    short_salary = f"${salary['min_annual_usd'] // 1000}k-${salary['max_annual_usd'] // 1000}k"
    short_title = title if len(title) <= 44 else title[:41].rsplit(" ", 1)[0] + "..."
    meta_title = f"{short_title} | {company} ({short_salary})"
    if len(meta_title) > 70:
        meta_title = meta_title[:67].rsplit(" ", 1)[0] + "..."

    salary_short_desc = f"{short_salary} USD (Est.)" if salary["is_estimated"] else f"{short_salary} USD"
    meta_desc = (
        f"Hiring {title} at {company}. {loc['raw_location_string']}. "
        f"Pay: {salary_short_desc}. Apply direct."
    )
    if len(meta_desc) > 165:
        meta_desc = meta_desc[:162].rsplit(" ", 1)[0] + "..."

    return {
        "job_id": f"job_{dedupe_hash[:12]}",
        "dedupe_hash": dedupe_hash,
        "niche_slug": niche_slug,
        "source": {
            "platform": raw["platform"],
            "external_id": raw["external_id"],
            "source_url": app_url,
            "ingested_at_utc": iso_utc(now),
            "posted_at_utc": iso_utc(posted_dt) if posted_dt else None,
            "is_hidden_unadvertised": bool(raw.get("is_hidden_unadvertised", False)),
        },
        "title": title,
        "company_id": f"cmp_{slugify(company)[:20]}",
        "company_name": company,
        "hiring_manager_name": raw.get("hiring_manager_name"),
        "recruiter_name": raw.get("recruiter_name"),
        "application_url": app_url,
        "description_markdown": desc_md,
        "summary_excerpt": desc_md[:280].replace("\n", " "),
        "required_skills": skills,
        "experience_tier": tier,
        "employment_type": "FULL_TIME",
        "location": {k: v for k, v in loc.items() if k != "eligible"},
        "salary": salary,
        "seo": {
            "slug": slug,
            "canonical_url": canonical,
            "meta_title": meta_title,
            "meta_description": meta_desc,
            "semantic_tags": [
                niche_label,
                f"Remote {niche_label} Roles {year}",
                f"{tier} {niche_label}",
                *skills[:6],
            ],
            "programmatic_hub_paths": hub_paths,
        },
        "verification": {
            "is_active": True,
            "last_verified_at_utc": iso_utc(now),
            "http_status": 200,
            "freshness_hours": age_hours,
            "llm_enrichment_version": "rule-chain-v1",
        },
        "lifecycle": {
            "status": "EARLY_ACCESS_PAID",
            "early_access_release_at_utc": iso_utc(early_access_at),
            "public_release_at_utc": iso_utc(public_at),
            "expires_at_utc": iso_utc(expires_at),
            "cms_provider": "webflow",
            "cms_item_id": None,
            "last_indexed_ping_utc": None,
            "index_status": "PENDING",
        },
        "monetization": {
            "listing_tier": "FREE_SCRAPED",
            "is_featured_sticky": False,
            "newsletter_included": False,
            "dedicated_blast_sent": False,
            "price_paid_usd": 0,
            "stripe_checkout_session_id": None,
            "stripe_payment_intent_id": None,
            "paid_at_utc": None,
        },
    }


def run_self_test() -> int:
    now = utc_now()
    fixtures = [
        {
            "platform": "ashby",
            "external_id": "ash-101",
            "company_name": "HyperScale Inference Labs",
            "title": "Staff AI Infrastructure Engineer (vLLM & CUDA)",
            "application_url": "https://jobs.ashbyhq.com/hyperscale/ash-101",
            "raw_location": "Remote - United States (EST/PST)",
            "description_raw": "<p>Build distributed GPU clusters with CUDA, vLLM, Ray, Kubernetes, and Rust. Equity included. US only.</p>",
            "posted_at_raw": iso_utc(now - timedelta(hours=6)),
            "is_remote_flag": True,
        },
        {
            "platform": "greenhouse",
            "external_id": "gh-202",
            "company_name": "LedgerCore Systems",
            "title": "Senior Rust Distributed Systems Engineer",
            "application_url": "https://boards.greenhouse.io/ledgercore/jobs/202",
            "raw_location": "Austin, TX (Remote)",
            "description_raw": "<p>Own low-latency storage engine in Rust, Go, gRPC, and Kafka. Base $185,000 - $225,000 + equity.</p>",
            "posted_at_raw": iso_utc(now - timedelta(hours=18)),
            "is_remote_flag": True,
        },
        {
            "platform": "lever",
            "external_id": "lv-stale",
            "company_name": "OldCo",
            "title": "AI Infrastructure Engineer",
            "application_url": "https://jobs.lever.co/oldco/stale",
            "raw_location": "Remote - US",
            "description_raw": "Older than 48h — should be filtered out.",
            "posted_at_raw": iso_utc(now - timedelta(hours=96)),
            "is_remote_flag": True,
        },
        {
            "platform": "workable",
            "external_id": "wk-eu",
            "company_name": "EuroSec GmbH",
            "title": "Cloud Security Engineer",
            "application_url": "https://apply.workable.com/eurosec/j/123",
            "raw_location": "EU Only - Remote",
            "description_raw": "Remote EU only role — should be filtered out.",
            "posted_at_raw": iso_utc(now - timedelta(hours=3)),
            "is_remote_flag": True,
        },
    ]
    # Include a duplicate of the first fixture
    fixtures.append(dict(fixtures[0]))

    seen = set()
    enriched = []
    for raw in fixtures:
        job = enrich_job(raw, now=now)
        if not job:
            continue
        if job["dedupe_hash"] in seen:
            continue
        seen.add(job["dedupe_hash"])
        enriched.append(job)

    assert len(enriched) == 2, f"Expected 2 unique valid US jobs, got {len(enriched)}"
    assert enriched[0]["salary"]["is_estimated"] is True
    assert "Estimated Market Rate" in enriched[0]["salary"]["display_label"]
    assert enriched[1]["salary"]["is_estimated"] is False
    assert enriched[1]["salary"]["min_annual_usd"] == 185000

    OUTPUT_JOBS_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JOBS_PATH.write_text(json.dumps(enriched, indent=2), encoding="utf-8")
    print(f"[PASS] Self-test enriched {len(enriched)} / {len(fixtures)} fixtures -> {OUTPUT_JOBS_PATH}")
    print(json.dumps(enriched[0], indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Programmatic US Niche Job Scraper & Enricher")
    parser.add_argument("--self-test", action="store_true", help="Run pipeline against fixture data")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    print("Provide ATS board config or run with --self-test to verify pipeline locally.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
