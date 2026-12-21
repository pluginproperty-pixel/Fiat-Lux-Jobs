#!/usr/bin/env python3
"""
Fiat Lux Living — Zero-Cost Static Job Board & Programmatic SEO Builder
Generates a complete GitHub Pages / Cloudflare Pages / Netlify deployable bundle in `site/`:
  - site/index.html                Interactive job board (search, tier, work model filters)
  - site/jobs/<slug>/index.html    Dedicated SEO page per role with JobPosting JSON-LD
  - site/sitemap.xml               Accurate XML sitemap (<lastmod>)
  - site/robots.txt                Crawler directives + Sitemap line
  - site/feed.xml                  RSS 2.0 feed for Beehiiv / newsletter automation
  - site/jobs.json                 Public JSON feed of active roles
  - site/.nojekyll                 Clean static hosting on GitHub Pages

Uses relative navigation links so it works on root domains AND GitHub Pages subpaths.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "pipeline"))

from cms_publisher import build_job_posting_jsonld  # noqa: E402

CONFIG_PATH = BASE_DIR / "config" / "brand_config.json"
JOBS_PATH = BASE_DIR / "data" / "enriched_jobs.json"
SITE_DIR = BASE_DIR / "site"


def active_jobs_only(jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [j for j in jobs if j.get("lifecycle", {}).get("status") not in ("EXPIRED_FILLED", "ARCHIVED")]


def render_job_detail_page(job: Dict[str, Any], brand: str, site_url: str) -> str:
    title = html.escape(job["title"])
    company = html.escape(job["company_name"])
    loc = html.escape(job["location"].get("raw_location_string", "Remote - United States"))
    sal = html.escape(job["salary"]["display_label"])
    tier = html.escape(job["experience_tier"])
    platform = html.escape(job["source"]["platform"])
    apply_url = html.escape(job["application_url"])
    meta_title = html.escape(job["seo"]["meta_title"])
    meta_desc = html.escape(job["seo"]["meta_description"])
    slug = job["seo"]["slug"]
    canonical = html.escape(f"{site_url}/jobs/{slug}/")
    skills = "".join(f'<span class="skill">{html.escape(s)}</span>' for s in job.get("required_skills", []))
    desc_html = "".join(
        f"<p>{html.escape(line)}</p>" for line in job.get("description_markdown", "").splitlines() if line.strip()
    )
    est_note = (
        '<div class="est-note">Salary marked <strong>Estimated Market Rate</strong> — modeled from 2026 US AI/ML Infrastructure benchmarks because the original posting did not disclose a band.</div>'
        if job["salary"].get("is_estimated")
        else ""
    )
    jsonld = json.dumps(build_job_posting_jsonld(job)).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{meta_title}</title>
  <meta name="description" content="{meta_desc}" />
  <link rel="canonical" href="{canonical}" />
  <script type="application/ld+json">{jsonld}</script>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif; background: #f6f7f9; color: #111827; line-height: 1.6; }}
    header {{ background: #0f172a; color: #fff; padding: 20px; }}
    .wrap {{ max-width: 820px; margin: 0 auto; }}
    a.back {{ color: #fcd34d; text-decoration: none; font-size: 14px; font-weight: 600; }}
    main {{ padding: 28px 20px 60px; }}
    .card {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 28px; }}
    h1 {{ margin: 0 0 8px; font-size: clamp(24px, 3.5vw, 32px); line-height: 1.2; }}
    .meta {{ color: #5b6472; font-size: 15px; margin-bottom: 14px; }}
    .salary {{ display: inline-block; background: #ecfdf5; color: #065f46; font-weight: 700; font-size: 15px; padding: 5px 12px; border-radius: 6px; margin-bottom: 14px; }}
    .est-note {{ background: #fffbeb; border: 1px solid #fde68a; color: #92400e; padding: 10px 14px; border-radius: 8px; font-size: 13px; margin-bottom: 16px; }}
    .skills {{ display: flex; gap: 6px; flex-wrap: wrap; margin: 14px 0 22px; }}
    .skill {{ font-size: 12px; background: #f3f4f6; color: #374151; padding: 4px 10px; border-radius: 6px; }}
    .btn {{ display: inline-block; background: #0f172a; color: #fff; text-decoration: none; padding: 12px 22px; border-radius: 8px; font-weight: 600; font-size: 15px; }}
    .btn:hover {{ opacity: 0.9; }}
    .body {{ margin-top: 24px; padding-top: 20px; border-top: 1px solid #e5e7eb; font-size: 15px; color: #1f2937; }}
    .employer-box {{ margin-top: 28px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px 18px; font-size: 13px; color: #475569; }}
    footer {{ text-align: center; font-size: 12px; color: #6b7280; padding: 20px; }}
  </style>
</head>
<body>
  <header>
    <div class="wrap">
      <a class="back" href="../../index.html">&larr; All {html.escape(brand)} AI/ML Infrastructure Jobs</a>
    </div>
  </header>
  <main>
    <div class="wrap">
      <article class="card">
        <h1>{title}</h1>
        <div class="meta"><strong>{company}</strong> &middot; {loc} &middot; {tier} &middot; Source: {platform}</div>
        <div class="salary">{sal}</div>
        {est_note}
        <div class="skills">{skills}</div>
        <a class="btn" href="{apply_url}" target="_blank" rel="noopener nofollow">Apply Directly at {company} &rarr;</a>
        <div class="body">{desc_html}</div>
        <div class="employer-box">
          <strong>Hiring at {company}?</strong> This role is featured free for 30 days on {html.escape(brand)}. Upgrade to a 30-day sticky pin + Sunday 18:00 EST newsletter inclusion ($149 USD) or a Dedicated Candidate Blast ($299 USD) once Stripe Checkout links are configured.
        </div>
      </article>
    </div>
  </main>
  <footer>{html.escape(brand)} &middot; Verified active within 48h &middot; Auto-expires after 30 days.</footer>
</body>
</html>
"""


def build_index_html(jobs: List[Dict[str, Any]], brand: str, niche: str, site_url: str, contact_email: str, live_banner: bool, updated_utc: str) -> str:
    jobs_json_safe = json.dumps(jobs).replace("</", "<\\/")
    if live_banner:
        banner_html = (
            f'<strong>Live Automated Feed:</strong> Last synced <code>{html.escape(updated_utc)}</code> '
            f'from public Ashby &amp; Greenhouse ATS endpoints. Auto-expires roles after 30 days.'
        )
    else:
        banner_html = (
            '<strong>Preview Mode:</strong> Displaying local fixture records from <code>data/enriched_jobs.json</code>. '
            'Run <code>python3 scrapers/run_daily_pipeline.py --live</code> then '
            '<code>python3 pipeline/site_builder.py --live-banner</code> to publish real ATS postings.'
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(brand)} — Remote US {html.escape(niche)} Jobs</title>
  <meta name="description" content="Verified US-remote {html.escape(niche)} roles refreshed daily with normalized USD compensation bands." />
  <link rel="canonical" href="{html.escape(site_url)}/" />
  <link rel="alternate" type="application/rss+xml" title="{html.escape(brand)} RSS" href="./feed.xml" />
  <style>
    :root {{
      --bg: #f6f7f9; --card: #ffffff; --ink: #111827; --muted: #5b6472;
      --line: #e5e7eb; --accent: #0f172a; --gold: #b45309; --gold-bg: #fef3c7;
      --green: #065f46; --green-bg: #ecfdf5;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif; background: var(--bg); color: var(--ink); line-height: 1.5; }}
    header {{ background: var(--accent); color: #fff; padding: 44px 20px 38px; }}
    .wrap {{ max-width: 960px; margin: 0 auto; }}
    .eyebrow {{ display: inline-block; font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase; color: #fcd34d; font-weight: 600; margin-bottom: 10px; }}
    h1 {{ margin: 0 0 10px; font-size: clamp(28px, 4vw, 40px); line-height: 1.15; }}
    header p {{ margin: 0; color: #cbd5e1; max-width: 640px; font-size: 16px; }}
    .banner {{ background: {'#ecfdf5' if live_banner else '#fffbeb'}; border-bottom: 1px solid {'#a7f3d0' if live_banner else '#fde68a'}; color: {'#065f46' if live_banner else '#92400e'}; font-size: 13px; padding: 10px 20px; }}
    main {{ padding: 26px 20px 60px; }}
    .toolbar {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 20px; }}
    input, select {{ padding: 10px 14px; border: 1px solid var(--line); border-radius: 8px; background: #fff; color: var(--ink); font-size: 14px; }}
    input {{ flex: 1; min-width: 220px; }}
    .stats {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 18px; font-size: 13px; color: var(--muted); }}
    .jobs {{ display: grid; gap: 14px; }}
    .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 20px; display: flex; justify-content: space-between; align-items: flex-start; gap: 18px; flex-wrap: wrap; box-shadow: 0 1px 2px rgba(0,0,0,0.03); }}
    .card.featured {{ border: 2px solid #d97706; }}
    .badge {{ display: inline-block; font-size: 11px; font-weight: 700; text-transform: uppercase; padding: 2px 8px; border-radius: 999px; margin-right: 6px; background: var(--gold-bg); color: var(--gold); }}
    .job-title {{ margin: 0 0 4px; font-size: 19px; font-weight: 700; }}
    .job-title a {{ color: var(--ink); text-decoration: none; }}
    .job-title a:hover {{ text-decoration: underline; }}
    .meta {{ color: var(--muted); font-size: 14px; margin-bottom: 8px; }}
    .salary {{ display: inline-block; background: var(--green-bg); color: var(--green); font-weight: 600; font-size: 13px; padding: 3px 10px; border-radius: 6px; margin-bottom: 10px; }}
    .desc {{ margin: 0 0 10px; font-size: 14px; color: #374151; max-width: 640px; }}
    .skills {{ display: flex; gap: 6px; flex-wrap: wrap; }}
    .skill {{ font-size: 12px; background: #f3f4f6; color: #374151; padding: 2px 8px; border-radius: 6px; }}
    .actions {{ display: flex; flex-direction: column; gap: 8px; min-width: 140px; }}
    .btn {{ background: var(--accent); color: #fff; text-decoration: none; padding: 10px 16px; border-radius: 8px; font-weight: 600; font-size: 14px; text-align: center; white-space: nowrap; display: inline-block; }}
    .btn-ghost {{ background: #fff; color: var(--ink); border: 1px solid var(--line); }}
    .btn:hover {{ opacity: 0.9; }}
    .cta-grid {{ margin-top: 34px; display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }}
    .cta-card {{ background: #fff; border: 1px solid var(--line); border-radius: 12px; padding: 18px; }}
    .cta-card h3 {{ margin: 0 0 6px; font-size: 16px; }}
    .price {{ font-size: 24px; font-weight: 800; margin: 6px 0; }}
    .cta-card p {{ margin: 0; font-size: 13px; color: var(--muted); }}
    footer {{ text-align: center; font-size: 12px; color: var(--muted); padding: 24px 20px 40px; }}
    footer a {{ color: var(--muted); }}
  </style>
</head>
<body>
  <header>
    <div class="wrap">
      <div class="eyebrow">{html.escape(brand)} &middot; US Remote Talent Board</div>
      <h1>{html.escape(niche)} Jobs</h1>
      <p>Verified active within 48 hours from direct ATS feeds. Normalized USD salary bands on every role. Operated for US hiring teams &amp; specialists.</p>
    </div>
  </header>
  <div class="banner"><div class="wrap">{banner_html}</div></div>
  <main>
    <div class="wrap">
      <div class="toolbar">
        <input id="q" type="search" placeholder="Search title, company, or skill (e.g. CUDA, vLLM, Rust)..." />
        <select id="tier">
          <option value="">All Experience Tiers</option>
          <option>Junior</option><option>Mid</option><option>Senior</option><option>Staff</option><option>Principal</option><option>Executive</option>
        </select>
        <select id="model">
          <option value="">All Work Models</option>
          <option value="REMOTE">Remote (US)</option><option value="HYBRID">Hybrid</option><option value="ONSITE">Onsite</option>
        </select>
      </div>
      <div class="stats" id="stats"></div>
      <div class="jobs" id="jobs"></div>
      <section class="cta-grid" aria-label="Employer & Candidate Plans">
        <div class="cta-card"><h3>Candidate Insider Alerts</h3><div class="price">$19 <span style="font-size:13px;font-weight:500;">USD/mo</span></div><p>Get newly verified AI/ML Infrastructure roles 24 hours before they hit the public board + Sunday digest.</p><p style="margin-top:10px;"><a href="mailto:{html.escape(contact_email)}?subject=Candidate%20Insider%20Alerts%20(%2419%2Fmo)" style="font-weight:600;color:#0f172a;">Join waitlist &rarr;</a></p></div>
        <div class="cta-card"><h3>Featured Sticky Listing</h3><div class="price">$149 <span style="font-size:13px;font-weight:500;">USD</span></div><p>30-day pinned placement at the top of this board + inclusion in Sunday's 18:00 EST newsletter digest.</p><p style="margin-top:10px;"><a href="mailto:{html.escape(contact_email)}?subject=Feature%20a%20Role%20(%24149%20USD)" style="font-weight:600;color:#0f172a;">Feature a role &rarr;</a></p></div>
        <div class="cta-card"><h3>Dedicated Candidate Blast</h3><div class="price">$299 <span style="font-size:13px;font-weight:500;">USD</span></div><p>Solo email send highlighting your role directly to matching US AI/ML Infrastructure specialists.</p><p style="margin-top:10px;"><a href="mailto:{html.escape(contact_email)}?subject=Dedicated%20Blast%20(%24299%20USD)" style="font-weight:600;color:#0f172a;">Book a blast &rarr;</a></p></div>
        <div class="cta-card"><h3>Enterprise Recruiter Pass</h3><div class="price">$499 <span style="font-size:13px;font-weight:500;">USD/mo</span></div><p>Unlimited programmatic listings, automated ATS syncing, and priority newsletter placement.</p><p style="margin-top:10px;"><a href="mailto:{html.escape(contact_email)}?subject=Enterprise%20Recruiter%20Pass%20(%24499%2Fmo)" style="font-weight:600;color:#0f172a;">Request access &rarr;</a></p></div>
      </section>
    </div>
  </main>
  <footer>
    {html.escape(brand)} &middot; All prices in USD &middot;
    <a href="mailto:{html.escape(contact_email)}">{html.escape(contact_email)}</a> &middot;
    <a href="./feed.xml">RSS Feed</a> &middot;
    <a href="./sitemap.xml">Sitemap</a> &middot;
    <a href="./jobs.json">JSON API</a> &middot;
    <a href="./privacy.html">Privacy Policy</a>
  </footer>
  <script>
    const JOBS = {jobs_json_safe};
    function esc(s) {{ return String(s ?? "").replace(/[&<>"']/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c])); }}
    function render() {{
      const q = document.getElementById("q").value.trim().toLowerCase();
      const tier = document.getElementById("tier").value;
      const model = document.getElementById("model").value;
      const filtered = JOBS
        .filter(j => {{
          const hay = [j.title, j.company_name, ...(j.required_skills || []), j.location?.raw_location_string].join(" ").toLowerCase();
          if (q && !hay.includes(q)) return false;
          if (tier && j.experience_tier !== tier) return false;
          if (model && j.location?.work_model !== model) return false;
          return true;
        }})
        .sort((a, b) => Number(!!b.monetization?.is_featured_sticky) - Number(!!a.monetization?.is_featured_sticky));
      document.getElementById("stats").innerHTML =
        `<span><strong>${{filtered.length}}</strong> matching roles</span>` +
        `<span><strong>${{JOBS.length}}</strong> active (&le;30 days)</span>` +
        `<span><strong>${{JOBS.filter(j => j.salary?.is_estimated).length}}</strong> with Estimated Market Rate</span>`;
      const container = document.getElementById("jobs");
      if (!filtered.length) {{
        container.innerHTML = `<div class="card"><div>No roles match your filters yet. Try clearing the search box.</div></div>`;
        return;
      }}
      container.innerHTML = filtered.map(j => {{
        const featured = j.monetization?.is_featured_sticky;
        const badge = featured ? `<span class="badge">Featured</span>` : "";
        const skills = (j.required_skills || []).map(s => `<span class="skill">${{esc(s)}}</span>`).join("");
        const detailHref = `./jobs/${{esc(j.seo?.slug)}}/index.html`;
        return `
          <article class="card ${{featured ? "featured" : ""}}">
            <div style="flex:1;min-width:260px;">
              <h2 class="job-title">${{badge}}<a href="${{detailHref}}">${{esc(j.title)}}</a></h2>
              <div class="meta"><strong>${{esc(j.company_name)}}</strong> &middot; ${{esc(j.location?.raw_location_string || "Remote - US")}} &middot; ${{esc(j.experience_tier)}} &middot; via ${{esc(j.source?.platform)}}</div>
              <div class="salary">${{esc(j.salary?.display_label)}}</div>
              <p class="desc">${{esc(j.summary_excerpt)}}</p>
              <div class="skills">${{skills}}</div>
            </div>
            <div class="actions">
              <a class="btn" href="${{esc(j.application_url)}}" target="_blank" rel="noopener nofollow">Apply Direct &rarr;</a>
              <a class="btn btn-ghost" href="${{detailHref}}">Role Details</a>
            </div>
          </article>`;
      }}).join("");
    }}
    ["q", "tier", "model"].forEach(id => document.getElementById(id).addEventListener("input", render));
    render();
  </script>
</body>
</html>
"""


def build_privacy_html(brand: str, site_url: str, contact_email: str) -> str:
    mail = html.escape(contact_email)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Privacy Policy — {html.escape(brand)}</title>
  <style>
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f6f7f9; color: #111827; line-height: 1.65; }}
    header {{ background: #0f172a; color: #fff; padding: 20px; }}
    .wrap {{ max-width: 760px; margin: 0 auto; padding: 0 20px; }}
    a.back {{ color: #fcd34d; text-decoration: none; font-size: 14px; font-weight: 600; }}
    main {{ padding: 28px 0 60px; }}
    .card {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 28px; }}
    h1 {{ margin-top: 0; }}
    h2 {{ margin-top: 24px; font-size: 18px; }}
  </style>
</head>
<body>
  <header><div class="wrap"><a class="back" href="./index.html">&larr; Back to {html.escape(brand)} Jobs</a></div></header>
  <main><div class="wrap"><article class="card">
    <h1>Privacy Policy &amp; Terms</h1>
    <p><em>Effective Date: December 21, 2026</em></p>
    <h2>1. Information We Collect</h2>
    <p>{html.escape(brand)} aggregates publicly available US job postings from employer applicant tracking systems (e.g., Ashby, Greenhouse) and displays direct application links to employers. When you subscribe to our newsletter or contact us, we collect only the email address you provide.</p>
    <h2>2. US CAN-SPAM Compliance</h2>
    <p>Every commercial email includes a working one-click unsubscribe option and accurate sender identification. Opt-outs are honored promptly and never sold or reused.</p>
    <h2>3. California Privacy Rights (CCPA/CPRA)</h2>
    <p>We do not sell personal information. California residents may request access to or deletion of any personal data we hold by emailing <a href="mailto:{mail}">{mail}</a>.</p>
    <h2>4. South Africa POPIA Compliance</h2>
    <p>Operated from South Africa in accordance with the Protection of Personal Information Act (POPIA). You may request correction or deletion of your personal information or withdraw consent at any time by contacting our Information Officer at <a href="mailto:{mail}">{mail}</a>.</p>
    <h2>5. Removal &amp; Featured Listing Requests for Employers</h2>
    <p>Employers wishing to update, feature, or remove a listing early (for example, when a role is filled) may email <a href="mailto:{mail}">{mail}</a> and we will respond within 24 hours.</p>
    <p><small>Contact: <a href="mailto:{mail}">{mail}</a> &middot; Postal Address: [add physical mailing address before automated cold email] &middot; Website: {html.escape(site_url)}</small></p>
  </article></div></main>
</body>
</html>
"""


def build_sitemap(jobs: List[Dict[str, Any]], site_url: str, today: str) -> str:
    urlset = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    home = ET.SubElement(urlset, "url")
    ET.SubElement(home, "loc").text = f"{site_url}/"
    ET.SubElement(home, "lastmod").text = today
    ET.SubElement(home, "changefreq").text = "daily"
    ET.SubElement(home, "priority").text = "1.0"
    for job in jobs:
        u = ET.SubElement(urlset, "url")
        ET.SubElement(u, "loc").text = f"{site_url}/jobs/{job['seo']['slug']}/"
        ET.SubElement(u, "lastmod").text = job["verification"]["last_verified_at_utc"][:10]
        ET.SubElement(u, "changefreq").text = "daily"
        ET.SubElement(u, "priority").text = "0.9" if job["monetization"]["is_featured_sticky"] else "0.7"
    return ET.tostring(urlset, encoding="unicode", xml_declaration=True)


def build_rss_feed(jobs: List[Dict[str, Any]], brand: str, niche: str, site_url: str) -> str:
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = f"{brand} — {niche} Jobs"
    ET.SubElement(channel, "link").text = f"{site_url}/"
    ET.SubElement(channel, "description").text = f"Verified US-remote {niche} roles refreshed daily with USD salary bands."
    ET.SubElement(channel, "lastBuildDate").text = format_datetime(datetime.now(timezone.utc))
    for job in jobs[:30]:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = f"{job['title']} — {job['company_name']} ({job['salary']['display_label']})"
        link = f"{site_url}/jobs/{job['seo']['slug']}/"
        ET.SubElement(item, "link").text = link
        ET.SubElement(item, "guid").text = job["job_id"]
        ET.SubElement(item, "description").text = f"{job['location']['raw_location_string']} | {job['summary_excerpt']} | Apply: {job['application_url']}"
        posted = job["source"].get("posted_at_utc") or job["lifecycle"]["early_access_release_at_utc"]
        dt = datetime.fromisoformat(posted.replace("Z", "+00:00"))
        ET.SubElement(item, "pubDate").text = format_datetime(dt)
    return ET.tostring(rss, encoding="unicode", xml_declaration=True)


def build_static_site(live_banner: bool = False) -> int:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    raw_jobs: List[Dict[str, Any]] = json.loads(JOBS_PATH.read_text(encoding="utf-8")) if JOBS_PATH.exists() else []
    jobs = active_jobs_only(raw_jobs)
    brand = config["brand_name"]
    niche = config["niche_label"]
    contact_email = config.get("contact_email", "pluginproperty@gmail.com")
    site_url = os.environ.get("SITE_URL", config["default_placeholder_domain"]).rstrip("/")
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    updated_utc = now.replace(microsecond=0).isoformat().replace("+00:00", "Z")

    # Clean old job detail pages so expired jobs vanish cleanly from GitHub Pages
    jobs_out_dir = SITE_DIR / "jobs"
    if jobs_out_dir.exists():
        shutil.rmtree(jobs_out_dir)
    jobs_out_dir.mkdir(parents=True, exist_ok=True)

    for job in jobs:
        page_dir = jobs_out_dir / job["seo"]["slug"]
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(render_job_detail_page(job, brand, site_url), encoding="utf-8")

    (SITE_DIR / "index.html").write_text(
        build_index_html(jobs, brand, niche, site_url, contact_email=contact_email, live_banner=live_banner, updated_utc=updated_utc),
        encoding="utf-8",
    )
    (SITE_DIR / "sitemap.xml").write_text(build_sitemap(jobs, site_url, today), encoding="utf-8")
    (SITE_DIR / "feed.xml").write_text(build_rss_feed(jobs, brand, niche, site_url), encoding="utf-8")
    (SITE_DIR / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site_url}/sitemap.xml\n", encoding="utf-8")
    (SITE_DIR / "jobs.json").write_text(json.dumps(jobs, indent=2), encoding="utf-8")
    (SITE_DIR / "privacy.html").write_text(build_privacy_html(brand, site_url, contact_email=contact_email), encoding="utf-8")
    (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")

    print(f"[PASS] Built complete static site bundle ({len(jobs)} active roles + SEO pages + RSS + sitemap) -> {SITE_DIR}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Fiat Lux Living static GitHub Pages bundle")
    parser.add_argument("--live-banner", action="store_true", help="Show live automated feed banner instead of preview notice")
    args = parser.parse_args()
    return build_static_site(live_banner=args.live_banner)


if __name__ == "__main__":
    sys.exit(main())
