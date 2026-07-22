# Take-Home Assignment — Ad Channel Unit Economics (LTV / eCAC)

**Role:** AI Growth Intelligence Engineer
**Est. time:** 3–4 hours
**What we evaluate:** data wrangling, unit-economics reasoning, business judgment, and correct API usage.

---

## 1. Scenario

You are an AI Growth Intelligence Engineer on our User Acquisition team. We buy installs through several paid ad units ("channels") and monetize users via in-app advertising. Leadership wants a **unit-economics review**: for each acquisition channel, is the revenue a user generates worth what we paid to acquire them?

Your job:
1. Pull campaign spend & install data from our **Ad Manager API**.
2. Join it with a **user-level activity & monetization dataset**.
3. Compute **eCAC**, **LTV**, and the **LTV / eCAC** ratio per ad and per campaign.
4. Recommend which channels to **scale, hold, or cut**.
5. **Execute your decisions** through the Ad Manager API.

---

## 2. Data Sources

### 2A. Ad Campaign Management API

- **Base URL:** `https://nb-ad-manager.free.beeceptor.com`
- **Content-Type:** `application/json`  •  **Version:** v1

#### `GET /api/v1/campaigns`
Returns active campaigns with metadata and **daily** granular stats (spend, impressions, clicks, installs) for each ad unit.

Response shape:
```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "campaign_id": "camp_us_ios_01",
      "campaign_name": "US_iOS_Performance_Group",
      "status": "ACTIVE",
      "country": "US",
      "device_os": "iOS",
      "ads": [
        {
          "ad_id": "ad_101",
          "ad_name": "US_iOS_Core_Broad",
          "status": "ACTIVE",
          "total_spend": 650.00,
          "daily_stats": [
            { "date": "2026-07-18", "spend": 200.00, "impressions": 25000, "clicks": 1000, "installs": 150 }
            /* ... */
          ]
        }
      ]
    }
  ]
}
```

#### `PATCH /api/v1/campaigns/{ad_id}`
Applies an automated strategy action to a specific ad unit.

| Field | Type | Req | Description |
|-------|------|-----|-------------|
| `ad_id` (path) | string | ✔ | Target ad id, e.g. `ad_103` |
| `action` | string | ✔ | `PAUSE` \| `SCALE_UP` \| `SCALE_DOWN` |
| `reason` | string | – | Rationale for the decision |
| `adjustment_percentage` | number | – | Scaling amount, e.g. `20` |

Request:
```json
{ "action": "PAUSE", "reason": "CPI spiked and performance fatigued", "adjustment_percentage": 0 }
```
Response: `200` with `data.ad_id`, `data.executed_action`, `data.reason`, `data.timestamp`.

#### `POST /api/v1/campaigns/{campaign_id}/ads`
Creates a new ad unit under a campaign.

| Field | Type | Req | Description |
|-------|------|-----|-------------|
| `campaign_id` (path) | string | ✔ | e.g. `camp_us_ios_01` |
| `name` | string | ✔ | New ad / variant name |
| `budget` | number | ✔ | Initial daily budget |
| `target_country` | string | ✔ | e.g. `"US"` |

Response: `201` with `data.ad_id`, `data.campaign_id`, `data.status`, `data.created_at`.

### 2B. User Activity & Monetization Dataset — `fake_active_users.csv`

One row **per user per active day** (a user appears only on days they were active — this encodes retention).

| Column | Type | Description |
|--------|------|-------------|
| `user_id` | string | Unique user identifier |
| `campaign` | string | Campaign the user was acquired through |
| `ad_id` | string | Ad unit the user was acquired through |
| `pdate` | date | Activity date (`YYYY-MM-DD`) |
| `reg_date` | date | Install / registration date |
| `monetization_value` | float | Ad revenue (USD) this user generated **on that `pdate`** |

- Observation window: **2026-07-18 → 2026-08-21** (35 days).
- Installs occurred on 2026-07-18/19/20; `reg_date` reflects the install day.
- The number of distinct `user_id`s per ad equals that ad's total `installs` from the API.

---

## 3. Tasks

### Task 1 — Ingest & Join
- Call `GET /api/v1/campaigns`; extract per-ad `total_spend` and total `installs`.
- Load `fake_active_users.csv`.
- Produce a clean joined view keyed by `ad_id` (and roll up to `campaign`).

### Task 2 — Compute Unit Economics
For **each `ad_id`** and **each `campaign`**, compute:

| Metric | Definition |
|--------|-----------|
| **eCAC** | `total_spend / installs` |
| **LTV** (windowed) | total `monetization_value` per acquired user = `sum(monetization_value) / installs` |
| **LTV / eCAC** | ratio (the headline number) |
| Avg active days | avg rows per user |
| ARPDAU | avg `monetization_value` per active day |
| Retention Dn | share of users active on day *n* after `reg_date` (report D1, D7, D14, D30) |

### Task 3 — Recommendation (1 page max)
- Rank channels by LTV / eCAC.
- Recommend **Scale / Hold / Cut** for each ad, with justification.
- Note any caveats about the metrics (see the hint below).

### Task 4 — Execute via API
Translate your recommendation into API calls and **include the requests + responses**:
- `PATCH` the ad you would pause (`action: PAUSE`) with a `reason`.
- `PATCH` the ad you would scale (`action: SCALE_UP`) with an `adjustment_percentage`.
- *(Optional)* `POST` a new test ad variant under a promising campaign.

---

## 4. Deliverables

Submit a **link to a Git repository** (GitHub / GitLab) containing:

1. **Project code** — your analysis code / notebook (Python, SQL, R — your choice), plus a short `README` with setup & run instructions.
2. **Metrics table** — unit economics **per ad *and* per campaign** (eCAC, LTV, LTV/eCAC, retention Dn, avg active days, ARPDAU). A notebook output, CSV, or markdown table is fine.
3. **Executed API calls** — the `PATCH` / `POST` requests from Task 4 **with their responses** (a log, script output, or screenshots).
4. **Recommendation** — a concise (≤ 1 page) write-up of your Scale / Hold / Cut decisions and the reasoning behind them.

**Interview round (if you advance):** prepare a short **presentation** (~5–10 slides) to walk us through your approach, the key metrics, and your insights & recommendations.

## 5. Evaluation Criteria
- **Correctness** — metrics computed right at daily granularity; joins correct.
- **Rigor** — handles the activity-table structure (retention) properly.
- **Judgment** — recommendation follows from the numbers; caveats acknowledged.
- **API usage** — actions are correct, parameterized, and verified against responses.

> **Hint (this matters):** The dataset covers only a **35-day window**, so the LTV you compute is a *windowed* LTV, **not** a full lifetime value. Payback often takes 60–180 days. Strong submissions state this explicitly and reason about it (e.g. extrapolating the retention/revenue curve) rather than declaring a channel dead on 35-day data alone.

---
*Base URL is a live mock endpoint — your API calls will return real responses. Be sure your PATCH/POST calls echo back the parameters you sent.*
