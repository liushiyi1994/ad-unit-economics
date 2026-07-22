# Ad Channel Unit Economics

Reproducible take-home submission joining Ad Manager spend/install data to 5,588 user-level active-day records. The pipeline validates attribution and install cohorts, computes ad- and campaign-level unit economics, assigns transparent Scale/Hold/Cut decisions, and records executed API actions.

## Results at a glance

- **Scale `ad_102` by 20%:** 1.240x observed LTV/eCAC, 31.7% D7 retention, and $0.221 ARPDAU.
- **Cut/pause `ad_103`:** 0.074x observed LTV/eCAC, 9.0% D7 retention, $0.051 ARPDAU, and worsening CPI.
- **Hold `ad_101`:** 0.658x early payback with a credible longer-tail case.
- **Hold `ad_104` as a capped test:** only 25 installs, so the weak 0.271x signal is too noisy for a confident cut.

The LTV here is revenue observed during the 35-day calendar window, not full lifetime value. See [the one-page recommendation](outputs/recommendation.md) for decision logic and caveats.

## Interactive UI

The optional interview demo lives in [`ui/`](ui/). It turns the validated snapshot into a desktop-first command center with decision filters, selected-ad rationale, retention and ARPDAU comparisons, a replayable agent workflow, and expandable API request/response evidence.

**Live demo:** [liushiyi1994.github.io/newsbreak-ad-unit-economics](https://liushiyi1994.github.io/newsbreak-ad-unit-economics/)

```bash
cd ui
npm install
npm run dev
```

The replay is intentionally read-only and never sends additional PATCH requests. Run `npm test` inside `ui/` to build and verify the rendered dashboard.

## Run locally

Requires Python 3.10+ and no third-party packages.

```bash
python3 -m unit_economics analyze
python3 -m unittest discover -s tests -v
```

The analysis command calls `GET /api/v1/campaigns` and rewrites the reproducible deliverables in `outputs/`. For an offline run using the committed API snapshot:

```bash
python3 -m unit_economics analyze --campaigns-json outputs/campaigns_response.json
```

API mutations require an explicit confirmation flag:

```bash
python3 -m unit_economics execute-actions --yes
```

This sends one `SCALE_UP` PATCH for `ad_102` and one `PAUSE` PATCH for `ad_103`, then overwrites `outputs/api_actions.json` and `outputs/api_actions.md` with the exact requests and responses. Set `AD_MANAGER_BASE_URL` to target another compatible environment.

## Deliverables

- [Metrics (review-friendly Markdown)](outputs/metrics.md)
- [Per-ad metrics CSV](outputs/metrics_by_ad.csv)
- [Per-campaign metrics CSV](outputs/metrics_by_campaign.csv)
- [Clean API/activity join](outputs/joined_ads.csv)
- [Recommendation (one page)](outputs/recommendation.md)
- [Executed PATCH requests and responses](outputs/api_actions.md)
- [Raw API action log](outputs/api_actions.json)
- [GET response snapshot](outputs/campaigns_response.json)
- [Data-quality reconciliation](outputs/data_quality.json)

## Method

At each aggregation level:

- `eCAC = spend / API installs`
- `windowed LTV = observed monetization revenue / API installs`
- `LTV/eCAC = windowed LTV / eCAC`
- `avg active days = active user-days / acquired users`
- `ARPDAU = observed revenue / active user-days`
- `Dn retention = users active exactly n days after registration / acquired users`

Campaign metrics are recomputed from pooled spend, installs, revenue, and user-days—not averaged across ads. Validation fails on duplicate user-days, attribution changes, ad/campaign key mismatches, total or daily install mismatches, spend mismatches, negative revenue, or incomplete D30 observability.

The decision heuristic is intentionally simple and reviewable: Scale at >=1.0x observed LTV/eCAC with at least 100 installs; Cut below 0.20x with at least 100 installs; otherwise Hold. It stages budget rather than claiming statistical certainty.

## Repository layout

```text
unit_economics/              # API client, calculations, decisions, reporting, CLI
tests/                       # offline regression tests
outputs/                     # committed metrics, recommendation, and API evidence
ui/                          # interactive interview dashboard
fake_active_users.csv        # provided source data
Ad_UnitEconomics_TakeHome.md # provided assignment brief
```
