# Are the Bandit EEG measures reliable enough?

**December 13, 2026 · Blinded December 11 snapshot**

Use the fixed bands to describe group task responses. Keep comparisons of changes by assignment exploratory. The data offer little support for stable individual rankings across visits. They cannot justify an individual target, a responder label or a mechanism of stimulation.

![Within-file split correlations, paired change consistency and repeat-visit ICC](reliability.png)

## Three questions with different answers

**Does the group show the task response?** Yes. Averaging trials within recordings and then recordings within each of 19 recorded IDs gives feedback theta of +0.73 dB (95% bootstrap interval +0.40 to +1.07) and choice beta of −0.82 dB (−1.08 to −0.55). These values compare each event with a baseline inside the same trial. All 56 retained recordings reproduced the earlier estimates within 0.000001 dB for both events. Removing one ID at a time left theta between +0.64 and +0.81 dB and beta between −0.92 and −0.79 dB. This shows stability of the group direction across these checks. Shared artifacts could still contribute.

**Do the responses change from pre to post?** The 22 complete visits across 14 labels gave mean changes of −0.23 dB for theta (−0.71 to +0.22) and +0.03 dB for beta (−0.18 to +0.26). Both intervals include zero. Removing one label at a time gave −0.34 to −0.08 and −0.03 to +0.07 dB, respectively. A negative theta change means less enhancement. A positive beta change means less suppression. These blinded averages combine any effects of assignment with time, practice and fatigue.

**Do people retain the same rankings?** The trial halves within a recording tend to agree. Repeated pre recordings give little evidence of stable rankings. Only seven labels provided repeat baselines across 16 visits. Within-label and between-label variance estimates in dB² were 0.616 and −0.123 for theta, and 0.320 and 0.062 for beta. The resulting single-measure ICCs were −0.25 and +0.16. The unconstrained negative estimate means the measured between-person component is indistinguishable from noise. Intervals are highly unstable with seven labels. In particular, the upper bound for theta moves across zero with resampling alone. Distinct sessions may differ in state, equipment, signal quality or visit history. Confirm identities before treating these as person-level estimates.

## How trial count and timing matter

We formed 500 balanced random splits without replacement within each recording, dropping one random trial for odd totals. For each split we correlated the two half means across files. For change scores we first subtracted pre from post separately in each half of the same dated visit. The resulting correlations measure internal consistency across files or visits. One file alone cannot supply a correlation between two scalar means.

- Median half-to-half correlations were **0.80 for theta** (0.68 to 0.87) and **0.78 for beta** (0.67 to 0.86). Mean absolute discrepancies were 0.50 and 0.33 dB. Odd/even splits gave 0.80 and 0.79. First versus last halves gave 0.67 and 0.74. The corresponding Spearman–Brown projections for full files are 0.89 and 0.88 under parallel-half assumptions. Repeated trials may share drift, so these are optimistic for independent future measurements.
- For **post minus pre**, median split correlations were 0.68 (0.48 to 0.82) and 0.59 (0.40 to 0.71), with mean absolute discrepancies of 0.70 and 0.47 dB. Chronological halves gave 0.70 and 0.50. A difference between two assigned visits adds another source of error. Its reliability is unknown.
- For fair trial-count comparisons we used the same recordings with at least 100 retained trials throughout each curve. At 20, 60 and 100 total trials, theta correlations were 0.39, 0.66 and 0.77 across 22 files. Beta correlations were 0.33, 0.60 and 0.71 across 24 files. Both sets had 11 labels. Using all 56 files with 60 trials gave 0.72 and 0.70. The curve supports retaining good trials. It does not define a new exclusion threshold.
- A **time sensitivity** deserves follow-up. Theta change was +0.08 dB using the early halves (−0.38 to +0.56) and −0.54 dB using the later halves (−1.08 to −0.06). The latter interval excludes zero in one of many exploratory checks. We did not test a prespecified early-by-late interaction. Keep the full window and investigate time on task, alignment and drift before attributing the pattern to anything else.

## Robustness and usable data

The reference analysis compares feedback 4–8 Hz at 200–800 ms with −800 to −300 ms, and response 13–30 Hz at −400 to +100 ms with −1200 to −700 ms. We held the retained event list fixed except when explicitly testing stricter screening. Alternative baselines were −900 to −400 and −1100 to −600 ms. Narrow windows were 300–600 and −300 to 0 ms. Separate checks moved both windows by ±50 ms, changed the reference or filter, used a median, and required both ocular proxies to pass.

- Across checks, pooled theta ranged from +0.64 to +1.05 dB and beta from −0.95 to −0.56 dB. Changing to the acquisition reference shifted individual pre/post changes by a mean absolute 0.50 and 0.28 dB. Posterior reference shifted them by 0.25 and 0.13 dB. Group direction is more robust than the exact value for an individual.
- Requiring both Fp1 and cheek screens retained 41 theta files and 40 beta files across 16 labels, with 15 and 14 paired visits. The remaining changes correlate about 0.98 with the reference pipeline. This overlapping subset cannot establish artifact accuracy or validate rejected trials.
- Excluding the six unusual F3 files removes two of 56 Bandit recordings and two of 22 pairs for each event. The four others were SST files. Group means remain +0.78 and −0.85 dB. Changes are −0.29 (−0.78 to +0.15) and +0.02 (−0.20 to +0.25). Both removed pairs were the sole complete visits for their recorded IDs. All six multiple-visit labels remain. This is a sensitivity analysis only.

## Decision and reproducibility

Of 14 labels with paired EEG, eight have one usable visit, four have two and two have three. Under unchanged identities and valid distinct periods, each pairwise assignment comparison could include **two to six** labels. The assignment roster and decisions can change those bounds. Prefer individual paired trajectories, the estimated difference and its uncertainty. Do not use the 22 visits as independent participants or report treatment findings from the blinded data.

Intervals use percentile resampling of recorded labels, with 5,000 draws for means, 1,000 for split correlations and 3,000 for repeated-pre ICC. These are pointwise exploratory intervals. Minor differences from the previous ledger reflect Monte Carlo sampling. ICC(1,1) uses the one-way random-effects ANOVA estimate with the unbalanced group-size correction. File-weighted splits also have an ID-averaged check in the output. All analysis choices preceded assignment access. The native 28-clip rating packet with 24 distinct excerpts remains unchanged. Two independent ratings and adjudication are outstanding.

[Split summaries](splits.csv) · [Trial-count curves](trial_curve.csv) · [Baseline variability](baseline.csv) · [Group and leave-one-out summaries](robustness.csv) · [Matched method agreement](method_agreement.csv) · [Visit support](support.csv)
