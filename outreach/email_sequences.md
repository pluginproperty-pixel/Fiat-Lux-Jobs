# Module 4 & 5: B2B Outreach Sequences, Lead Intelligence & Newsletter Templates

> **Compliance Notice:** Replace every `[BRACKETED PLACEHOLDER]` before activating outbound campaigns. Never claim a community size (e.g., "5,000 specialists") unless your actual verified database/subscriber count meets or exceeds that figure (FTC deceptive-claims & CAN-SPAM compliance).

---

## 1. Lead Intelligence & Verification Waterfall (Module 5.1)

1. **Trigger:** Newly verified US job posted within 48h (`lifecycle.status == "LIVE_PUBLIC"` or `"EARLY_ACCESS_PAID"`).
2. **Enrichment Priority:**
   - Primary: **Apollo.io People Search API** filtered by company domain + title keywords:
     - Priority 1: `VP of Engineering`, `Head of Infrastructure`, `Head of AI`, `CISO`
     - Priority 2: `Head of Talent`, `Director of Talent Acquisition`, `Technical Recruiting Lead`
     - Priority 3 (Seed/Series A < 40 employees): `Founder`, `Co-Founder`, `CTO`, `CEO`
   - Secondary Fallback: **Hunter.io Domain Search API** (if Apollo returns 0 verified contacts).
3. **Deliverability Gate (ZeroBounce API):**
   - `valid` → Enqueue to Smartlead / Instantly.
   - `catch-all` → Hold unless verified via secondary SMTP/domain check (limit to <15% of daily sends).
   - `invalid`, `spamtrap`, `abuse`, `do_not_mail` → Auto-suppress (`lead_contacts.suppressed = true`).

---

## 2. Sending Window & Infrastructure (SAST → EST/PST)

- **Dedicated Outbound Domain:** Warmed secondary domain (e.g., `talent-dispatch.example.com`), SPF/DKIM/DMARC configured, never send cold mail from primary web domain.
- **Daily Send Window:** **09:00 – 11:30 AM US Eastern**
  - **Standard Time (EST, UTC-5, Nov–Mar):** `16:00 – 18:30 SAST`
  - **Daylight Saving Time (EDT, UTC-4, Mar–Nov):** `15:00 – 17:30 SAST`
- **CAN-SPAM Required Headers & Footer:**
  - `List-Unsubscribe: <https://yourdomain.com/unsubscribe?id={{lead_id}}>, <mailto:unsubscribe@yourdomain.com?subject=unsubscribe>`
  - `List-Unsubscribe-Post: List-Unsubscribe=One-Click`
  - Physical US virtual mailing address in every email footer (CMRA Form 1583 compliant, e.g., Anytime Mailbox / Earth Class Mail / Registered Agent address).
  - Accurate `From:` name and non-deceptive `Subject:` line.

---

## 3. Exact 3-Step Cold Email Sales Sequence (Smartlead / Instantly)

### Step 1 — Day 0 (09:00–11:30 AM EST/EDT)
**Subject:** `Featured your {{job_title}} role on Fiat Lux Living`

```text
Hi {{first_name}},

We noticed {{company_name}} is hiring for a {{job_title}} ({{salary_display}}).

We've proactively featured your position to our private US AI/ML Infrastructure community of {{verified_community_size}} vetted specialists this week for free. You can view the live listing and candidate tracking page here:

{{direct_listing_url}}

No account or login needed—applicants go straight to your {{ats_platform}} application link.

If you'd like to pin this role to the top of our board, feature it in this Sunday's newsletter digest (sent at 18:00 EST), and receive direct candidate introductions, you can upgrade to a 30-Day Featured Listing for $149 USD:

{{stripe_checkout_url_149}}

Best,
{{sender_name}}
Fiat Lux Living

--
Fiat Lux Living | {{us_physical_mailing_address}}
Don't want updates about your open roles? One-click unsubscribe: {{unsubscribe_url}}
```

---

### Step 2 — Day 3 (+72 hours, same thread, 09:00–11:30 AM EST/EDT)
**Subject:** `Re: Featured your {{job_title}} role on Fiat Lux Living`

```text
Hi {{first_name}},

Quick update on your {{job_title}} listing at Fiat Lux Living:

So far this week it has received {{listing_impressions}} views and {{apply_clicks}} direct clicks to your {{ats_platform}} page from US-based AI/ML Infrastructure candidates.

Our Sunday 18:00 EST "Top 10 Hidden US AI/ML Infrastructure Roles" digest locks tomorrow at 15:00 EST. Right now we have {{featured_slots_remaining}} pinned slots left:

- $149 USD — 30-Day Featured Sticky Listing + Sunday Newsletter Feature: {{stripe_checkout_url_149}}
- $299 USD — Dedicated Solo Blast to matching US AI/ML Infrastructure candidates: {{stripe_checkout_url_299}}

Happy to swap in updated salary bands, equity details, or a hiring manager note if anything has changed.

Best,
{{sender_name}}

--
Fiat Lux Living | {{us_physical_mailing_address}}
Unsubscribe: {{unsubscribe_url}}
```

---

### Step 3 — Day 7 (Final Break-Up / High-Volume Option, 09:00–11:30 AM EST/EDT)
**Subject:** `Closing your free spotlight slot — {{job_title}}`

```text
Hi {{first_name}},

I'll keep this brief—your complimentary spotlight for {{job_title}} remains active on Fiat Lux Living for the full 30-day cycle unless you'd like it removed or marked filled (just reply "filled").

If {{company_name}} hires across multiple AI/ML Infrastructure roles each quarter, we also run a flat $499/mo Enterprise Recruiter Pass with unlimited programmatic listings, automatic ATS syncing, and priority newsletter placement:

{{stripe_checkout_url_499}}

If this role is already covered or you'd prefer not to hear from us, click unsubscribe below and I won't follow up again.

Wishing your team a great hire,
{{sender_name}}

--
Fiat Lux Living | {{us_physical_mailing_address}}
Unsubscribe: {{unsubscribe_url}}
```

---

## 4. Monetization Upsell Ladder (All Displayed in USD)

| Tier | Price (USD) | Deliverable | Stripe Product Mode |
|---|---|---|---|
| Free Scraped | $0 | Public listing (after 24h paid subscriber delay), 30-day expiry | N/A |
| **Candidate Early Access** | **$19 / month** | Instant real-time alerts 24h before public board + weekly digest | Subscription |
| **Primary: Featured Listing** | **$149 one-time** | 30-day sticky pin + Sunday newsletter inclusion + direct tracking | Payment Link |
| **Secondary: Dedicated Blast** | **$299 one-time** | Dedicated email blast to matching candidate segment | Payment Link |
| **Enterprise Recruiter Pass** | **$499 / month** | Unlimited programmatic listings + ATS auto-sync + priority placement | Subscription |

---

## 5. Module 4: Sunday 18:00 EST Newsletter Markdown Template

**Beehiiv / Kit API Trigger:** Every Sunday at `18:00 EST` (`01:00 SAST Monday` in winter / `00:00 SAST Monday` in summer)

```markdown
# Top 10 Hidden US {{niche_label}} Roles — Week of {{week_date}}

*Hand-picked from direct ATS feeds, founder threads, and niche engineering communities. Every role verified active within the last 48 hours and US-remote eligible.*

---

## Featured Sponsor Spotlight
1. **{{featured_title}}** — *{{featured_company}}*  
   **Comp:** {{featured_salary}} | **Stack:** {{featured_skills}}  
   [Apply Direct →]({{featured_url}})

---

## This Week's Top Hidden / Unadvertised Roles
2. **{{role_2_title}}** — *{{role_2_company}}* ({{role_2_salary}}) · [Apply]({{role_2_url}})
3. **{{role_3_title}}** — *{{role_3_company}}* ({{role_3_salary}}) · [Apply]({{role_3_url}})
...
10. **{{role_10_title}}** — *{{role_10_company}}* ({{role_10_salary}}) · [Apply]({{role_10_url}})

---

### Want these roles 24 hours BEFORE they hit the public board?
Upgrade to **Insider Alerts ($19/month USD)** to receive instant Slack/email alerts the minute we verify a role from Greenhouse, Lever, or Ashby.  
→ [Unlock 24h Early Access]({{paid_sub_url}})

### Share & Earn Free Access
Refer 3 peers with your unique link and get **1 month of Insider Alerts free**: `{{referral_url}}`

---
*{{platform_name}} | {{us_physical_mailing_address}} | [Unsubscribe]({{unsubscribe_url}})*
```

### Beehiiv API Dispatch Payload (POST `/v2/publications/{publication_id}/posts`)
```json
{
  "title": "Top 10 Hidden US AI/ML Infrastructure Roles — Week of Dec 21, 2026",
  "subtitle": "All US-remote eligible, verified active in the last 48 hours.",
  "content_tags": ["ai-ml-infra", "weekly-digest", "us-remote"],
  "audience": "all",
  "status": "confirmed",
  "scheduled_at": "2026-12-27T23:00:00Z"
}
```
*(Note: `18:00 EST` = `23:00 UTC` during winter Standard Time; `22:00 UTC` during summer EDT.)*
