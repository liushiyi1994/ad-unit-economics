# Unit economics metrics

LTV is realized revenue in the 2026-07-18 to 2026-08-21 observation window, not full lifetime value. Retention is exact-age cohort retention.

## Per ad

| Ad | Spend | Installs | eCAC | Windowed LTV | LTV/eCAC | Avg active days | ARPDAU | D1 | D7 | D14 | D30 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ad_102 | $180.000 | 120 | $1.500 | $1.860 | 1.240x | 8.43 | $0.221 | 50.0% | 31.7% | 18.3% | 21.7% |
| ad_101 | $650.000 | 450 | $1.444 | $0.950 | 0.658x | 7.14 | $0.133 | 42.0% | 21.1% | 16.4% | 11.3% |
| ad_104 | $45.000 | 25 | $1.800 | $0.488 | 0.271x | 5.28 | $0.092 | 32.0% | 20.0% | 16.0% | 12.0% |
| ad_103 | $850.000 | 300 | $2.833 | $0.209 | 0.074x | 4.10 | $0.051 | 29.0% | 9.0% | 7.7% | 6.0% |

## Per campaign

| Campaign | Spend | Installs | eCAC | Windowed LTV | LTV/eCAC | Avg active days | ARPDAU | D1 | D7 | D14 | D30 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| camp_us_ios_01 | $830.000 | 570 | $1.456 | $1.142 | 0.784x | 7.41 | $0.154 | 43.7% | 23.3% | 16.8% | 13.5% |
| camp_global_test_02 | $895.000 | 325 | $2.754 | $0.230 | 0.084x | 4.19 | $0.055 | 29.2% | 9.8% | 8.3% | 6.5% |

Definitions: eCAC = spend / installs; windowed LTV = observed revenue / installs; ARPDAU = observed revenue / active user-days. Campaign metrics are recomputed from pooled totals (not averages of ad metrics).
