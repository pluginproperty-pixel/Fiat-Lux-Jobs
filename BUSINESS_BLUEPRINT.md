# Fiat Lux Living — Complete Autonomous Business Blueprint
**Niche:** US AI/ML Infrastructure Engineers *(CUDA, vLLM, Ray, Distributed Training, GPU Clusters)*  
**Hosting:** GitHub Pages + GitHub Actions (**$0/month**)  
**Operator Base:** South Africa (`SAST`, UTC+2) → **Target Market:** United States (`EST/EDT` & `PST/PDT`, USD pricing)

---

## 1. End-to-End Business Workflow (How Money Flows)

```text
  [1] DAILY INGESTION (09:00 UTC / 11:00 SAST / 04:00 AM EST)
      GitHub Actions runs scrapers/run_daily_pipeline.py --live
      Pulls 12 verified Ashby + Greenhouse ATS boards (2,644+ raw jobs)
                    │
                    ▼
  [2] FILTER, DEDUPE & ENRICH (Automated)
      • Title-weighted AI/ML Infra filter (drops Sales/PM/GRC/Interns)
      • US / US-remote location verifier (city + state mapping)
      • Freshness check (≤48h daily; 30-day auto-expiry)
      • SHA-256 deduplication against data/seen_hashes.json
      • USD salary parser + 2026 Estimated Market Rate model
      • SEO slug, meta tags & schema.org/JobPosting JSON-LD
                    │
                    ▼
  [3] PUBLISH & INDEX (GitHub Pages — $0/mo)
      pipeline/site_builder.py --live-banner generates:
      • site/index.html               (live searchable job board)
      • site/jobs/<slug>/index.html   (1 dedicated SEO page per role)
      • site/sitemap.xml & robots.txt (Google Search Console)
      • site/feed.xml                 (RSS 2.0 -> Beehiiv newsletter)
      • site/jobs.json                (JSON API for alerts/integrations)
                    │
        ┌───────────┴──────────────┐
        ▼                          ▼
  [4A] CANDIDATE ENGINE       [4B] EMPLOYER B2B SALES ENGINE
  (Audience & Recurring MRR)  (High-Ticket Cashflow)
  • Organic SEO (Google Jobs) • Apollo.io / Hunter.io finds
  • Sunday 18:00 EST Top 10     VP Eng / Talent Lead / Founder
    Newsletter via Beehiiv    • ZeroBounce verifies email
  • Free: weekly digest       • Smartlead/Instantly sends 3-step
  • Paid: $19/mo early alerts   CAN-SPAM sequence (09:00–11:30 EST)
    (24h before public board)   with direct link to their live role
  • Referral loop (3 = 1 mo)  • Upsells: $149 / $299 / $499/mo
        │                          │
        └───────────┬──────────────┘
                    ▼
  [5] CHECKOUT & CROSS-BORDER SA → USA TREASURY
      • All prices in USD ($) via Stripe Atlas (US LLC/C-Corp)
        OR Merchant of Record (Paddle / Lemon Squeezy)
      • Net USD repatriated via Wise Business / Payoneer
        → South African Authorized Dealer ZAR bank account
        (SARB Balance of Payments export code)
                    │
                    ▼
  [6] WEEKLY CEO SCORECARD (Sunday 19:00 EST / Monday 02:00 SAST)
      • Track Jobs Scraped, Emails Sent, Open/Click/Reply %,
        Listings Sold ($149/$299/$499), $19/mo Subs, Net MRR USD
      • Review logs/errors.jsonl for any dead-letter scraper failures
```

---

## 2. Current Build Status: What Works Today vs What Connects Next

| Module | Component | Status | Action Required |
|---|---|---|---|
| **1. Sourcing** | 12 live Ashby & Greenhouse ATS boards (`run_daily_pipeline.py`) | **BUILT & TESTED** (101 real roles, 0 errors) | Add GitHub Actions once uploaded |
| **1b. Social Sourcing** | Reddit / GitHub Discussions / X boolean monitors | **STARTER CODE** (`ats_scraper.py`) | Add X/GitHub API keys when scaling |
| **2. Enrichment** | US filter, dedupe, USD salary normalizer, SEO tags | **BUILT & TESTED** | Optional: add LLM API call for richer summaries |
| **3. Hosting & SEO** | Static site + 101 SEO pages + `JobPosting` JSON-LD + `sitemap.xml` + `feed.xml` | **BUILT & TESTED** ($0/mo GitHub Pages) | Submit `/sitemap.xml` to Google Search Console |
| **4. Newsletter** | Sunday 18:00 EST Top 10 Markdown template + RSS feed | **TEMPLATE & RSS READY** | Create free Beehiiv / Kit account & connect `/feed.xml` |
| **5. Lead Intel** | Apollo.io / Hunter.io → ZeroBounce waterfall spec | **DESIGNED** (`outreach/email_sequences.md`) | Connect Apollo/Hunter + ZeroBounce API keys |
| **5b. Cold Email** | 3-step CAN-SPAM sequence (Day 0 / Day 3 / Day 7) | **READY TO COPY** | Buy dedicated outbound domain + Smartlead/Instantly + US virtual address |
| **6. Payments (USD)** | $19/mo, $149, $299, $499/mo offer ladder | **PRICING & COPY READY** | Set up Stripe Atlas (or Paddle/Lemon Squeezy) + link buttons |
| **6b. Tracking** | `ops/scorecard_template.json` + `logs/errors.jsonl` | **BUILT** | Review weekly every Monday morning SAST |

---

## 3. Your Weekly Operating Rhythm (South Africa Time vs US Time)

| Day & Time (SAST) | US Eastern Time | Owner | Task |
|---|---|---|---|
| **Daily, 11:00 SAST** *(10:00 in US summer)* | 04:00 AM EST *(05:00 EDT)* | **Automated** | GitHub Actions scrapes 12 ATS boards, expires >30d roles, rebuilds live site + RSS |
| **Mon–Fri, 16:00–18:30 SAST** *(15:00–17:30 summer)* | 09:00–11:30 AM EST | **Automated (Smartlead)** | Send Step 1/2/3 cold outreach emails to verified hiring managers |
| **Mon–Fri, 18:30 SAST** *(15 min/day)* | 11:30 AM EST | **You (CEO)** | Reply to warm employer leads, confirm Featured placements, check `logs/errors.jsonl` |
| **Sun 23:00–00:00 SAST** *(Mon 01:00 winter)* | Sun 18:00 PM EST | **Automated (Beehiiv)** | Send **"Top 10 Hidden US AI/ML Infrastructure Roles"** newsletter digest |
| **Mon 08:00 SAST** *(20 min/week)* | Sun 01:00 AM EST | **You (CEO)** | Update `ops/scorecard_template.json` + check paid conversions & open rates |

---

## 4. Revenue Model & Illustrative Scenarios (USD)

*(Illustrative planning math — NOT actual revenue yet. Current actual baseline = **$0**.)*

| Product | Price (USD) | Type | Role in Funnel |
|---|---:|---|---|
| Free Listing | $0 | Acquisition | Drives SEO + gives you a genuine "we featured you free" cold email hook |
| Candidate Insider Alerts | **$19/mo** | Recurring | 24h early access before jobs hit the public board + weekly digest |
| Featured Sticky Listing | **$149** | One-time | 30-day pinned top slot + Sunday 18:00 EST newsletter inclusion |
| Dedicated Candidate Blast | **$299** | One-time | Solo email send to matching US AI/ML Infrastructure segment |
| Enterprise Recruiter Pass | **$499/mo** | Recurring | Unlimited programmatic listings + auto-sync + priority placement |

**Illustrative Monthly Milestones (before payment/software fees):**
- **Month 1 Target (First Traction):** 3 × $149 listings + 10 × $19/mo subs = **$637/mo USD**
- **Month 3 Target (Break-even + Profit):** 8 × $149 + 2 × $299 + 2 × $499/mo + 50 × $19/mo = **$3,738/mo USD**
- **Month 6 Target (Scale):** 15 × $149 + 4 × $299 + 5 × $499/mo + 150 × $19/mo = **$8,776/mo USD**

*Typical lean monthly software costs when scaling outbound (not required on Day 1):*
- GitHub Pages + Actions: **$0**
- Custom domain (`fiatluxliving.com`): **~$1/mo** ($10–$15/yr)
- Secondary outbound domain + mailbox + Smartlead/Instantly: **~$45–$75/mo**
- Beehiiv Free tier (up to 2,500 subs): **$0**
- US virtual mailing address (CMRA Form 1583 for CAN-SPAM): **~$10–$20/mo**
- Apollo/ZeroBounce starter credits: **~$0–$49/mo**

---

## 5. Exact Next-Steps Checklist (In Order — Do NOT Skip Step 1)

1. **Confirm your site is live on GitHub Pages** (`Actions` tab shows a green checkmark → copy your `https://<username>.github.io/<repo>/` URL).
2. **Submit your sitemap to Google Search Console** (free — paste `https://<your-site>/sitemap.xml` so Google starts indexing all 101 job pages).
3. **Create a free Beehiiv account** and connect your RSS feed (`https://<your-site>/feed.xml`) + put a signup form on your site to start collecting US AI/ML Infra engineers.
4. **Set up payments in USD** *(note: direct native Stripe isn't available to standalone South African entities in 2026)*:
   - **Fastest / lowest legal friction:** **Paddle** or **Lemon Squeezy** (Merchant of Record, accepts South African founders, handles US sales tax, ~5% + $0.50/txn).
   - **Native Stripe:** **Stripe Atlas** (US Delaware LLC/C-Corp, $500 setup + $100/yr registered agent; comes with US IRS filing duties).
   - Create 4 payment links: `$19/mo`, `$149`, `$299`, `$499/mo`.
5. **Turn on CAN-SPAM-compliant B2B outreach:**
   - Register a **separate outbound domain** (never cold-email from your primary website domain).
   - Rent a **US virtual mailing address** (Form 1583 compliant) for the email footer.
   - Connect **Apollo.io / Hunter.io → ZeroBounce → Smartlead/Instantly** and load the 3-step sequence from `outreach/email_sequences.md`.
   - Warm up the sending inbox for ~14 days before ramping to 30–50 emails/day between **09:00–11:30 AM EST** (`16:00–18:30 SAST` winter).
6. **Legal basics before collecting money/emails:**
   - Publish a simple **Privacy Policy** covering US **CAN-SPAM**, California **CCPA**, and South Africa **POPIA**.
   - Register as an Information Officer with SA's Information Regulator (required under POPIA) and use proper SARB Balance of Payments codes when converting USD→ZAR via Wise/Payoneer into your South African bank account.
