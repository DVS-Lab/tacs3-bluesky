## Learning models and recovery

**Retain choice repetition in the model. Leave positive versus negative learning differences unresolved.** Across the four prespecified models, the largest predictive gain came from allowing people to repeat a choice independently of reward. A second learning rate added only a few log-score units with intervals spanning zero. The models also systematically underpredicted accuracy and the dependence of a new choice on feedback.

The implementation adapts the [within-person Bandit model](https://github.com/DVS-Lab/tacs_bandit/tree/0d254c5a56ac93f0fb02b541da5873bec7d2a3fc) to this task. Values reset to 0.5 each run. Only the chosen flower updates, with trial omissions breaking the choice repetition term. Each model uses hierarchical Gaussian participant effects on logit learning rates, log inverse temperature and, where included, a signed repetition coefficient κ. The reference’s softplus temperature and noncentered two-condition model are replaced by log temperature, explicit subject updates and count-independent condition offsets in the synthetic crossover. Real choices enter a condition-blind fit only.

| Model | Run-level PSIS-LOO | Runs with Pareto k above 0.7 | Held-out run 2 score | Maximum R-hat | Generator recovered |
|---|---|---|---|---|---|
| Single rate | −9,126.9 | 20 | −4,546.3 | 1.004 | 4/4 |
| Dual rate | −9,090.4 | 14 | −4,535.6 | 1.012 | 4/4 |
| Single rate + κ | −8,758.9 | 18 | −4,380.4 | 1.012 | 3/4 |
| Dual rate + κ | −8,753.4 | 14 | −4,375.7 | 1.020 | 4/4 |

Higher scores indicate better predictive performance. PSIS-LOO leaves out whole runs because trials share a value history. The large Pareto values flag unstable importance sampling. The independent refit trains on first runs and predicts 42 second runs from 20 labels, conditional on their evolving histories. It assesses new runs from known labels. It cannot establish transport to a new participant. Three chains retained 8,500 draws each after 3,000 warmup steps. Some R-hat values exceed 1.01. Point differences are too fragile to unlock a mechanistic inference.

@stats
psis_dual_k_minus_single_k Dual versus single with κ, PSIS
held_dual_k_minus_single_k Dual versus single with κ, held out
held_single_k_minus_single Adding κ to single, held out
held_dual_k_minus_dual Adding κ to dual, held out

The intervals above resample entire IDs and hold the predictive fits fixed. They omit refit uncertainty. In 16 stress tests with the observed trial lengths, reversals and missing-response masks, 15 generating models won. Four replicates per generator and deliberately distinct parameters give a feasibility check only. In the dual model with κ, median recovery ranks were 0.55 and 0.75 for the two learning rates, 0.88 for inverse temperature and 0.94 for κ. Corresponding median mean absolute errors were 0.073, 0.038, 0.71 and 0.12.

**Predictive failure matters.** In the dual model with κ, the middle 95% of simulated pooled accuracy was 64.4–66.7%, versus 69.1% observed. Win-stay was 87.3–89.0% versus 90.6%, and lose-shift was 40.1–42.8% versus 45.6%. These trial-weighted checks use the actual reversal schedule and a 75/25 reward process. Future simulations should vary strategy changes, trial position and lapse behavior before interpreting parameters.

**Simulation only.** A single joint three-condition recovery exercise with synthetic choices used the observed availability pattern. For one simulated comparison with 11 paired labels, true shifts of −0.121 and +0.107 were recovered as −0.141 [−0.227, −0.064] and +0.116 [0.057, 0.168]. For the other with 12, shifts of −0.122 and +0.105 gave −0.110 [−0.202, −0.024] and +0.120 [0.064, 0.179]. These are posterior means and 95% credible intervals for deliberately injected effects. They provide no estimate of real stimulation or of power for small effects. The 27 mixed-model tests also use synthetic participants for every treatment and symptom term.

## EEG coverage and timing

**Extreme shared signal is recurrent.** Of 544 unique recordings, 510 had matching units, start time, length and a supported layout for channel diagnostics. Seven lacked a unique usable sibling and 27 were too short or had unsupported metadata. Among the 234 checked pre/post files, median pairwise scalp correlation reached 0.95 in 119 raw files and 17 after 1–45 Hz filtering. Median correlation fell from 0.952 to 0.709. Median effective rank was only 2.33 of six, with 75.5% of standardized variance in the first component. Six-channel average referencing gave a median correlation of −0.31. The reference mathematically changes the covariance structure. This cannot establish independent neural sources or diagnose a particular broken lead.

![Distribution of correlations and blinded changes in fixed-band power](signals.png)

For the pre/post sample the metadata support 500 Hz, nV converted to µV and eight exported channels. Use the sidecar labels each time, including two unusual F3/P4 layouts in the wider inventory. The operator reports that channel 8 is on the cheek under EXT or EOG1, with separate ear-clip leads outside those eight. The current files do not independently verify CMS/DRL placement, wiring or an ear signal available for offline subtraction. The cheek is a proxy, without dedicated blink calibration.

Two-second screens marked windows with range above 150 µV, steps above 75 µV or SD below 0.1 µV. More than 20% were bad in 15 F3, 124 Fp1 and 37 cheek recordings. Median absolute F3 drift was 5.3 µV per second by successive raw window means. No pre/post channel met the persistent flat or repeated-extreme screens. Repeated extrema are a clipping proxy only. Pre/post files contained no 255 markers or reported packet losses. The 201 checked numbered recordings included 191 declaring only four EEG channels. Their eight exported columns cannot be treated as eight scalp measurements. Marker 255 occurs in these records even with zero reported packet loss. Confirm its meaning separately before using numbered recordings for physiology.

### Event eligibility

There were 241 task-phase recording candidates. A clock-only audit resolved eight restarts where every candidate had a clock, only one overlapped at least 80%, every competitor had zero overlap and identity agreed. It applied no time shifts. Of the candidates, 178 linked uniquely to an active ID, visit, date, task and phase. Another 49 lacked the exact dated visit, six had conflicting visit numbers, and eight belonged to repeated recording groups. The 178 are links before signal and event QC.

Each carrier version evaluated 604 recording-by-event opportunities including pilots and unmatched data. Of these, 124 failed input checks. Failures include 26 with inadequate event overlap and 20 with discrepancies between the Unix and LSL clocks. Median overlap among the former was 14.3%. Median maximum clock residual among the latter was 283 ms against a 50 ms tolerance. Inspection found both truncated event coverage and events wholly outside their recordings. Software timestamps cannot verify display-to-device or response latency. The private clock review retains first and last event distances, jumps, residuals and all competing files.

### Fixed-band responses

Estimates average event-minus-baseline log power across frontal channels, trials and frequency bins, using v1.4 adequate-yield recordings without requiring a localized peak. Feedback theta covers 4–8 Hz at 200–800 ms relative to −800 to −300 ms. Choice and correct-go beta cover 13–30 Hz at −400 to +100 ms relative to −1,200 to −700 ms around the response. Positive values indicate increased power. Rows are recordings or paired visits. Time periods may include anticipation or motor activity. The SST response analysis is particularly sparse.

@stats
power_bandit_feedback_theta_enhancement Bandit feedback theta
power_bandit_response_beta_erd Bandit choice beta
power_sst_response_beta_erd SST correct-go beta
power_post_pre_bandit_feedback_theta_enhancement Paired change in feedback theta
power_post_pre_bandit_response_beta_erd Paired change in choice beta
pre_bandit_feedback_theta_enhancement_behavior Baseline feedback theta and accuracy
pre_bandit_response_beta_erd_behavior Baseline choice beta and accuracy

A group response can recur over a broad frequency range even if the best frequency for an individual is unstable. There is little evidence here that stronger pre-task responses predict higher accuracy. The paired changes combine assignments and remain consistent with no change.

## Frequencies and reliability

**Do not use the present analysis to select individualized targets.** Each approach measures a different feature. We kept the task, trigger and time period fixed within each comparison. The registration specifies the largest frontal periodic peak including FCz but leaves some preprocessing and baseline choices open. The reconstruction uses separate pre-task recordings, six scalp contributors to the reference, F3/FCz/F4 mean power, at least ten clean four-second windows and a fixed aperiodic fit over 2–40 Hz. Fit settings are 1–8 Hz widths, at most six peaks and a minimum height of 0.05. An edge is never accepted as a measured center. Only the pre runs inform baseline estimates.

| Baseline task | Fitted records | Theta detected | Theta split consistency | Beta detected | Beta split consistency |
|---|---|---|---|---|---|
| Bandit | 41 | 10 | 2 | 41 | 28 |
| SST | 43 | 5 | 2 | 43 | 23 |

Consistency requires a peak in both chronological halves and agreement with each other and the whole within 1 Hz for theta or 3 Hz for beta. These are diagnostics, without a claim of validity. Among missing theta peaks, the recorded route would use posterior alpha in 24 Bandit and 35 SST baselines and the fixed fallback in 7 and 3. A registration fallback does not demonstrate an individual rhythm.

**A stringent negative control changes the conclusion.** Adding known 6 and 21 Hz oscillations to 24 synthetic backgrounds recovered both bands and consistent halves in all 24. Pink noise alone produced one theta peak and 24 beta peaks. Seven of those noise-only beta estimates even met the split criterion. These counts apply to this implementation, background and sample duration. They rule out treating the high beta yield as validation.

Across adjacent pre runs, measurable theta pairs were scarce. Only 3 of 21 Bandit opportunities and 0 of 23 SST opportunities had two estimates. For beta, 15 of 21 and 16 of 23 were within 3 Hz. The mean absolute within-ID errors were still about 2.7 Hz. Earlier beta estimates were somewhat closer to the same ID’s next estimate than to another ID’s. This is a reason to test repeatability prospectively with matched null controls. Reference, muscle or common spectral structure can also recur.

@stats
repeat_bandit_error Bandit absolute beta difference
repeat_sst_error SST absolute beta difference
repeat_bandit_advantage Bandit other-ID error minus within-ID error
repeat_sst_advantage SST other-ID error minus within-ID error
distance_bandit_beta Periodic versus interior choice beta
distance_sst_beta Periodic versus interior stimulus beta

### Historical estimates on common inputs

Avi’s seven-scalp-reference method averages Morlet power before baseline correction and returns a smoothed extremum. Its Bandit feedback window ends at 1.3 seconds. Jamie’s 1.5-second version requires 20 retained epochs and pools retained pre and post powers by epoch count before the baseline ratio. We reused Jamie’s vectorized wavelets with the same five-cycle kernel. The pinned Specparam release needs a different peak accessor. This compatibility change is confined to the audit. Of comparable batch TFR cells, the 1.3-second replay agreed in 144/148 and the longer-window comparison agreed in 96/98. The older CSVs lack source hashes. The disagreements occurred at baseline. Both windows differed on a Bandit theta and a Bandit beta estimate. Two further discrepancies involved SST beta. Matching recorded labels cannot verify that the historical inputs were identical.

| Linked pre analysis | Avi boundary extrema | Jamie boundary extrema |
|---|---|---|
| Bandit feedback theta | 30/38 | 28/38 |
| Bandit response beta | 14/38 | 14/38 |
| SST stimulus beta | 25/39 | No matching Jamie event estimate |

Avi’s SST event is stimulus onset. The response and stop carriers use other events. Jamie’s pooled Bandit analysis had 26 theta and 12 beta boundaries among 36 linked visits. Combining pre with post changed the raw extremum by a mean 0.59 Hz for theta and 3.00 Hz for beta, including boundaries. Pooling also changes the time period and includes events after treatment. A pooled answer cannot retrospectively validate baseline individualization.

### Carrier estimators

[PR 1](https://github.com/DVS-Lab/tacs3-bluesky/pull/1) and the [December update to PR 2](https://github.com/DVS-Lab/tacs3-bluesky/pull/2) were loaded from frozen commits against common input checks. Both require a signed, frequency-localized modulation, absolute-power evidence and reliability checks. The newer screening prefers a usable cheek channel with Fp1 fallback. It uses trial-level mean log power differences, avoiding bias from taking the log after averaging the baseline. Historical extrema and carrier centers remain different estimands.

| Screening stage | v1.2 | v1.4 |
|---|---|---|
| Input or timing failure | 124 | 124 |
| Fewer than 40 eligible events | 215 | 215 |
| Additional quality or yield failure | 100 | 112 |
| Adequate yield, no stable localized estimate | 165 | 153 |
| Accepted individualized frequencies | 0 | 0 |

For v1.4 only nine event analyses achieved detection in at least 80% of bootstrap resamples. No estimate passed every check. The archived locked challenge recovered all 54 known signals within tolerance and accepted none of 81 unsuitable controls. This is a replay of the earlier synthetic benchmark. It establishes that the estimator can work under those assumptions. It cannot distinguish a missing narrow neural feature from limited signal quality on any particular real recording. Many SST stop-event categories cannot reach 40 events even before artifact rejection. Collect independent repeated baselines and enough events per category in a future validation cohort before choosing a frequency rule.
