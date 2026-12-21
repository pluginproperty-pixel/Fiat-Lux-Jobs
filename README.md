# Programmatic US Niche Job Board Enterprise (South Africa → USA)

Autonomous operating blueprint and runnable starter codebase covering **Modules 1–6**.

## Directory Structure

```text
jobboard-enterprise/
├── schema/
│   └── job_board_schema.json       # Complete Draft 2020-12 JSON schema (8 entities)
├── scrapers/
│   └── ats_scraper.py              # Module 1 & 2: ATS/Reddit scrapers, backoff, enrichment, SEO
├── pipeline/
│   └── cms_publisher.py            # Module 3: Webflow v2 payload, JobPosting JSON-LD, XML sitemap, 30-day expiry
├── outreach/
│   └── email_sequences.md          # Module 4 & 5: Exact 3-step CAN-SPAM sequence + Sunday newsletter template
└── ops/
    └── scorecard_template.json     # Week 0 baseline scorecard + 90-day illustrative targets + retry SLA
```

## Quick Verification

```bash
python3 scrapers/ats_scraper.py --self-test
python3 pipeline/cms_publisher.py --self-test
```

## Cross-Border Operations Summary (Module 6: South Africa → USA)

### 1. Payment & Financial Rails
- **Important 2026 Stripe Constraint:** Direct native Stripe merchant onboarding is **not** available to standalone South African entities (South Africa appears under Stripe's *Extended network*, linking to Paystack).
- **Recommended Routes for USD Pricing:**
  1. **Stripe Atlas (Primary Option for Native Stripe):** Form a US Delaware LLC or C-Corp ($500 one-time setup + $100/yr registered agent; note US IRS/tax filing duties apply). Pair with a US business bank account (e.g., Mercury/Relay) + native Stripe Checkout displaying prices strictly in USD.
  2. **Merchant of Record Alternative (Lower Legal Overhead):** Paddle or Lemon Squeezy (~5% + $0.50/txn) handle US sales tax and accept South African sellers directly.
  3. **Repatriation to ZAR (SARB Compliance):** Wire net USD profits via Wise Business or Payoneer into a South African Authorized Dealer bank account (FNB/Standard Bank/Nedbank/Investec) with proper BoP (Balance of Payments) category codes for exported digital services under South African Reserve Bank Exchange Control rules.

### 2. Timezone Optimization (Accounting for US DST!)
| Operational Job | US Eastern Target | Winter SAST (EST = UTC-5, +7h) | Summer SAST (EDT = UTC-4, +6h) |
|---|---|---|---|
| Daily ATS Scrape + Enrich | 04:00 AM | 11:00 SAST | 10:00 SAST |
| Outbound Cold Email Window | 09:00–11:30 AM | 16:00–18:30 SAST | 15:00–17:30 SAST |
| Sunday Top 10 Newsletter | Sun 18:00 PM | Mon 01:00 SAST | Mon 00:00 SAST |
| Expiration & Scorecard Job | Sun 19:00 PM | Mon 02:00 SAST | Mon 01:00 SAST |

### 3. Legal & Privacy Compliance Matrix
- **US CAN-SPAM Act:** Non-deceptive subjects, accurate From header, physical US virtual mailing address in every commercial email, working `List-Unsubscribe` + `List-Unsubscribe-Post: List-Unsubscribe=One-Click`, honor opt-outs within 10 business days (automate instantly).
- **California CCPA/CPRA:** Publish Privacy Policy + "Do Not Sell or Share My Personal Information" link + data deletion request intake.
- **South Africa POPIA:** Lawful processing basis (legitimate interest / consent), Information Officer registration with the Information Regulator, secure encrypted storage, and cross-border transfer safeguards (Section 72).
