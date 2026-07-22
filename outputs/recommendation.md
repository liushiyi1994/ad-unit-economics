# Scale / Hold / Cut recommendation

## Executive decision

Shift marginal budget toward **ad_102 (Scale +20%)**, **pause ad_103 (Cut)**, and **Hold ad_101 and ad_104** at current/capped spend. The US iOS campaign leads at 0.784x observed payback versus 0.084x for the global test campaign.

## Ranked actions

1. **ad_102 - SCALE.** 1.240x LTV/eCAC, $1.500 eCAC, $1.860 windowed LTV, 31.7% D7, $0.221 ARPDAU, n=120. It has already paid back within the observed window and leads on monetization and retention. Stage the increase and recheck CPI/retention after each tranche.
2. **ad_101 - HOLD.** 0.658x LTV/eCAC, $1.444 eCAC, $0.950 windowed LTV, 21.1% D7, $0.133 ARPDAU, n=450. Its healthy cohort depth and 0.658x early payback justify waiting for the revenue tail, but not adding spend yet.
3. **ad_104 - HOLD.** 0.271x LTV/eCAC, $1.800 eCAC, $0.488 windowed LTV, 20.0% D7, $0.092 ARPDAU, n=25. The signal is weak but only 25 installs make a hard cut premature; cap the experiment and set a larger-sample checkpoint.
4. **ad_103 - CUT.** 0.074x LTV/eCAC, $2.833 eCAC, $0.209 windowed LTV, 9.0% D7, $0.051 ARPDAU, n=300. It is weak on both retention and monetization, while CPI deteriorated from $1.92 to $3.75; further spend has poor option value.

## Guardrails and caveats

These are **35-day windowed LTVs**, not lifetime forecasts; paid acquisition may take 60-180 days to pay back. I would preserve cohort-age revenue curves and revisit D60/D90 before treating ad_101 as structurally unprofitable. The analysis assumes observed ad revenue is complete and correctly attributed, excludes platform fees/organic lift, and does not establish causal incrementality. D30 is observable for every cohort, but ad_104's n=25 makes its retention especially noisy (including normal non-monotonic point estimates). Scaling ad_102 should therefore be incremental, with stop-loss guardrails on CPI, D7 retention, and marginal LTV/eCAC.

Decision rule used for reproducibility: Scale at >=1.0x windowed LTV/eCAC with >=100 installs; Cut below 0.20x with >=100 installs; otherwise Hold. The rule is a staging heuristic, not a universal business threshold.
