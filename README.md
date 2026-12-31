# Conversion Experiment Analysis — End-to-End A/B Test Readout

A disciplined end-to-end evaluation of a 6-week randomized conversion experiment (`n = 150,000`), covering data integrity auditing, Sample Ratio Mismatch (SRM), omnibus covariate balance, power/MDE sensitivity, temporal stability, and gated Heterogeneous Treatment Effects (HTE).

---

## Executive Summary & Decision

**Recommendation: Conditional Ship** — roll out Treatment to 100% of traffic paired with post-launch monitoring on downstream business guardrails.

Across **150,000 randomized users** (`75,000` Control / `75,000` Treatment) assigned between `2026-06-01` and `2026-07-12` with a complete 14-day conversion window (tracked through `2026-07-26`), Treatment produced a statistically and practically significant lift in 14-day conversion rate:

| Metric | Control | Treatment | Difference / Result |
| :--- | :---: | :---: | :---: |
| **Assigned Users** | 75,000 | 75,000 | Exact 50/50 split (`SRM p = 1.0000`) |
| **14-Day Conversions** | 6,910 | 7,956 | **+1,046 incremental conversions** |
| **14-Day Conversion Rate** | 9.21% | 10.61% | **+1.39 pp** (`+15.1%` relative) |
| **95% Confidence Interval (Newcombe)** | — | — | **`[+1.09 pp, +1.70 pp]`** |
| **Two-Sided Z-Test (Unpooled)** | — | — | `Z = 9.04`, `p = 1.59e-19` |
| **Projected Scale Impact** | — | — | **~1,390 extra conversions per 100k users** (95% CI: `1,090–1,700`) |

**Why *Conditional* Ship:** The treatment lift is large (`>3x` MDE), consistent across all 6 weeks, and uniform across user segments. However, this schema captures only a binary conversion event—without revenue, average order value (AOV), refund rate, or repeat retention—so full rollout requires post-launch guardrail tracking to verify conversion quality.

---

## 1. Experiment Validation & Sanity Checks (`01_sanity_checks.ipynb`)

Before measuring treatment impact, the assignment logs were audited for integrity, maturation completeness, randomization quality, and statistical sensitivity:

| Validation Check | Method / Scope | Result | Status |
| :--- | :--- | :--- | :---: |
| **User Uniqueness & Contamination** | Duplicate IDs, multi-variant users, null IDs | `0` duplicates, `0` cross-variant users, `0` nulls | Pass |
| **Timestamp & Logic Integrity** | Pre-assignment conversions, flag/date & tenure/session conflicts | `0` violations across all `150,000` rows | Pass |
| **Right-Censoring / Maturation** | Assignment & conversion bounds (`days_to_convert`) | Assignments end `Jul 12`; conversions tracked through `Jul 26` (`max = 14.00d`, median `1.17d`, 99% by `10.58d`) | Pass |
| **Overall SRM** | Chi-Square Goodness-of-Fit (50/50 expected) | `75,000` vs. `75,000` ($\chi^2 = 0.000$, `p = 1.0000`) | Pass |
| **Daily SRM (42 Days)** | Chi-Square Contingency across all assignment dates | $\chi^2_{41} = 45.750$, `p = 0.2814` | Pass |
| **Omnibus Covariate Balance** | Logistic Regression LR test (`T ~ country + os + is_existing_user + prior_30d_sessions`) | `n = 150,000`, $\chi^2_9 = 3.903$, `p = 0.9177` | Pass |
| **MDE Sensitivity** | Two-sided power calculation ($\alpha = 0.05$, $80\%$ power, `9.21%` baseline) | **`+0.42 pp`** absolute (`+4.59%` relative) | Pass (`+1.39 pp` is `>3x` MDE) |

* **Why Omnibus Logistic Regression for Balance:** Testing all four pre-treatment features (`country`, `os`, `is_existing_user` including `1,837` `'Missing'` rows, and `prior_30d_sessions`) inside a single regression model (`T ~ covariates`) eliminates multiple-testing inflation and accounts for correlation between user tenure and prior session activity in one global Likelihood Ratio test (`df = 9`).

---

## 2. Primary Lift, Temporal Stability & Conversion Pace (`02_interpretation.ipynb`)

![Headline Conversion Rate and Weekly Lift Stability](figures/fig1_headline_and_weekly_lift.png)

* **Primary Effect:** Treatment increased 14-day conversion from `9.21%` to `10.61%` (`+1.39 pp`, 95% Newcombe CI `[+1.09 pp, +1.70 pp]`, `Z = 9.04`, `p = 1.59e-19`). Even at the lower bound of the 95% CI (`+1.09 pp`), the lift remains more than `2.5x` the `+0.42 pp` MDE.
* **6-Week Stability:** Grouping cohorts by assignment week (`2026-06-01` through `2026-07-06`), Treatment outperformed Control in every single week—with weekly lifts ranging from **`+1.04 pp` to `+1.97 pp`** and every weekly 95% CI overlapping the `+1.39 pp` overall lift. This rules out mid-test instrumentation breakage or single-week outliers.
* **Conversion Speed (`days_to_convert`):** Among converters, time-to-convert distributions were nearly identical between Control (`6,910` converters) and Treatment (`7,956` converters):
  * **Median:** `1.16` days (Control) vs. `1.17` days (Treatment)
  * **Mean:** `1.82` days (Control) vs. `1.79` days (Treatment)
  * **75th / 95th Percentile:** `2.19` / `5.66` days vs. `2.20` / `5.37` days
  * This confirms Treatment generated genuinely incremental conversions on the same natural decision timeline rather than simply pulling forward conversions that would have happened anyway.

---

## 3. Heterogeneous Treatment Effects (HTE) — Gated Segment Check

To test whether Treatment impact varied across segments without p-hacking individual slices, all pre-treatment dimensions were evaluated simultaneously in a single OLS interaction model with `HC1` heteroskedasticity-robust standard errors across all `150,000` users:

```text
is_converted ~ T * (C(country) + C(os) + C(is_existing_user) + prior_30d_sessions)
```

*(Missing `prior_30d_sessions` values on the `1,837` users lacking history were filled with `0` while the `'Missing'` level of `is_existing_user` explicitly absorbed that cohort, preserving full rank across all 9 interaction terms.)*

* **Gate 1 — Global Joint Wald Test (All 9 Interaction Terms):** $\chi^2_9 = 11.133$, **`p = 0.2667`**.
* **Methodological Decision:** Because the omnibus test failed to reject uniform lift (`p >= 0.05`), post-hoc bucket-by-bucket hypothesis testing was deliberately halted to prevent false positives from multiple comparisons. The forest plot below is presented strictly as a descriptive visual confirmation that observed segment lifts cluster consistently around the `+1.39 pp` global average.

![Descriptive Segment Lifts vs. Global Lift](figures/fig2_segment_lift_overview.png)

---

## 4. Limitations & Post-Launch Monitoring Plan

* **Missing Downstream Guardrails:** The experiment logs only a binary 14-day conversion flag. No revenue, AOV, refund/cancellation, or customer support metrics exist in the schema. Post-launch dashboards should verify that incremental conversions maintain healthy unit economics.
* **Underpowered Minor Slices:** `os = 'other'` (`3,196` users, `2.1%` of traffic) and `Missing History` (`1,837` users, `1.2%`) exhibit wide confidence intervals and lack statistical power to rule out subtle regressions—monitor `os = 'other'` closely during rollout.
* **Single-Conversion Horizon:** Each user appears once with a single 14-day conversion outcome; evaluating long-term within-user novelty decay or repeat retention requires post-rollout cohort tracking.

---

## Repository Structure

```text
├── 01_sanity_checks.ipynb               # Data integrity, maturation, SRM, omnibus logit balance, MDE sensitivity
├── 02_interpretation.ipynb              # Z-test, Newcombe CI, 6-week stability, conversion pace, gated HTE
├── viz.py                               # Modular Matplotlib plotting functions (exports figures/)
├── data_dictionary.csv                  # Schema & column definitions
├── figures/
│   ├── fig1_headline_and_weekly_lift.png
│   └── fig2_segment_lift_overview.png
├── .gitignore
└── README.md
```

## How to Reproduce

1. Place `ab_test_dataset.csv` in the project root directory.
2. Run `01_sanity_checks.ipynb` top-to-bottom to execute all validation checks and export `ab_test_cleaned.csv`.
3. Run `02_interpretation.ipynb` top-to-bottom to reproduce all statistical tests and regenerate the PNG figures in `figures/`.

## Tech Stack

Python 3.13 · `pandas` · `numpy` · `scipy` · `statsmodels` · `matplotlib`
