# UI Design Brief - Ad Unit Economics Command Center

## Project

Design a polished, interview-ready web UI that demonstrates how a growth intelligence agent pulls paid-ad data, joins it to user monetization and retention data, calculates unit economics, recommends budget actions, and shows evidence of executed API calls.

The baseline data pipeline is complete and tested. The UI is a bonus presentation layer for a hiring interview, not a replacement for the analysis.

## Audience and goal

**Primary audience:** User Acquisition leadership and an interview panel.

**Core question:** Which ads should we scale, hold, or cut, and why?

The interface should let a viewer understand the answer in under 30 seconds, then inspect the calculation and execution evidence in 2-3 minutes.

## Product concept

Working title: **Unit Economics Command Center**

Prefer a focused single-page dashboard over a generic admin application. It should feel decisive, credible, and analytical. The first viewport should lead with the business outcome, not navigation or decorative charts.

## Real data to display

Observation window: **2026-07-18 to 2026-08-21**. LTV is revenue observed in this window, not full lifetime value.

| Ad | Spend | Installs | eCAC | Windowed LTV | LTV/eCAC | Avg active days | ARPDAU | D1 | D7 | D14 | D30 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| ad_102 | $180 | 120 | $1.500 | $1.860 | 1.240x | 8.43 | $0.221 | 50.0% | 31.7% | 18.3% | 21.7% | Scale +20% |
| ad_101 | $650 | 450 | $1.444 | $0.950 | 0.658x | 7.14 | $0.133 | 42.0% | 21.1% | 16.4% | 11.3% | Hold |
| ad_104 | $45 | 25 | $1.800 | $0.488 | 0.271x | 5.28 | $0.092 | 32.0% | 20.0% | 16.0% | 12.0% | Hold / capped test |
| ad_103 | $850 | 300 | $2.833 | $0.209 | 0.074x | 4.10 | $0.051 | 29.0% | 9.0% | 7.7% | 6.0% | Cut / pause |

Campaign context:

- `camp_us_ios_01`: 0.784x LTV/eCAC, $1.456 eCAC, 23.3% D7 retention.
- `camp_global_test_02`: 0.084x LTV/eCAC, $2.754 eCAC, 9.8% D7 retention.

Portfolio totals: **$1,725 spend, 895 installs, $725.54 observed revenue, 0.421x observed payback**.

## Decisions the UI must communicate

1. **Scale ad_102 by 20%.** It is the only ad above 1.0x observed payback and leads on retention and ARPDAU.
2. **Pause ad_103.** It has 0.074x payback, the weakest retention/monetization, and CPI worsened from approximately $1.92 to $3.75.
3. **Hold ad_101.** It has not paid back by day 35, but its cohort quality supports waiting for the longer revenue tail.
4. **Hold ad_104 as a capped test.** Its result is weak, but 25 installs are too few for a confident cut.

Decision rule shown in the product:

- Scale at `LTV/eCAC >= 1.0x` with at least 100 installs.
- Cut below `0.20x` with at least 100 installs.
- Otherwise Hold.

## Required UI sections

### 1. Executive overview

- Headline summarizing the portfolio decision.
- Four portfolio KPIs: spend, installs, observed revenue, and LTV/eCAC.
- Prominent Scale and Cut callouts.
- Clear 35-day/windowed-LTV label.

### 2. Ad performance comparison

- Rank all four ads by LTV/eCAC.
- Show the core metrics and decision status.
- Allow filtering by All / Scale / Hold / Cut.
- Selecting an ad should reveal its rationale, campaign, sample size, and retention profile.

### 3. Retention and monetization

- Compare D1, D7, D14, and D30 retention across ads.
- Make it clear that retention is measured at exact cohort age.
- Avoid implying that point estimates must be monotonic; ad_102 and the small ad_104 cohort are noisy.

### 4. Agent decision workflow

Show these five stages as a transparent, replayable sequence:

1. Pull campaign spend and daily installs from the Ad Manager API.
2. Attribute 895 users and 5,588 active user-days by `ad_id`.
3. Calculate eCAC, windowed LTV, LTV/eCAC, ARPDAU, and retention.
4. Apply the sample-aware Scale/Hold/Cut rule.
5. Execute and verify API actions.

A “Replay analysis” interaction may animate these stages, but it must be labeled as a replay from a validated snapshot rather than a new production mutation.

### 5. API execution evidence

Display the two successful actions with HTTP 200 status and expandable request/response details:

- `PATCH /api/v1/campaigns/ad_102` - `SCALE_UP`, `adjustment_percentage: 20`.
- `PATCH /api/v1/campaigns/ad_103` - `PAUSE`, `adjustment_percentage: 0`.

The UI should not send additional live PATCH requests by default.

### 6. Caveats / methodology

- Windowed LTV is not full lifetime value; payback may take 60-180 days.
- Attribution and observed ad revenue are assumed complete.
- Results do not establish causal incrementality.
- ad_104 has only 25 installs and should be treated as directional.

## Interaction and responsive requirements

- Desktop target: 1440 px wide interview/presentation view.
- No separate mobile design is required. Include a basic responsive fallback so the dashboard remains usable on narrower screens.
- Keyboard-accessible filters and detail controls.
- Do not rely on color alone for Scale/Hold/Cut meaning.
- Respect reduced-motion preferences.
- Charts must retain labels and values without hover-only disclosure.

## Desired design output

Please provide:

1. One desktop dashboard design optimized for a 1440 px presentation viewport.
2. Component states for All/Scale/Hold/Cut filters and selected-ad details.
3. The replayable workflow state: idle, running, and completed.
4. Expand/collapse treatment for API request and response evidence.
5. Color, typography, spacing, radius, and chart-style tokens suitable for implementation.

## Source material

- Full metrics: [`outputs/metrics.md`](outputs/metrics.md)
- Recommendation: [`outputs/recommendation.md`](outputs/recommendation.md)
- API evidence: [`outputs/api_actions.md`](outputs/api_actions.md)
- Data-quality checks: [`outputs/data_quality.json`](outputs/data_quality.json)
- Existing implementation README: [`README.md`](README.md)
