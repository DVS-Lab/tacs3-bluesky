# BlueSky scientific audit · December 2026

DVS Lab · Data through December 11 · Blinded, offline analysis · Main commit 8d9cfdd506

**Decision**  Continue the behavioral study and verify delivery before estimating treatment effects. The data support task engagement and group-level neural responses. They do not yet support a precise individual stimulation frequency, a claim of efficacy or learning-rate asymmetry.

[Numerical ledger](ledger.csv) · [Reproduction guide](../README.md)

**What changed since November**  The experimental candidate pool grew from 23 to 50 dated visits. Forty-three have all four active runs. After task and identity checks, up to 16 recorded IDs have two usable Bandit visits and 17 have two usable stop-signal visits. The number eligible for any named comparison is unknown. The assignment record and device evidence are the main constraints on the treatment analysis.

**What the data support**  Choices tracked changing reward probabilities. The stop-signal staircase produced roughly equal numbers of successful and unsuccessful stops. Feedback increased frontal theta power and choices suppressed beta power in the better-quality Bandit recordings. The two frequency-validation methods accepted no individualized estimate. The conservative F3 analysis produced no matched pre/post visit. A more permissive analysis recovered 23 paired visits, with a gain-minus-loss change close to zero and substantial residual artifact risk.

**Highest priority**  Reconcile 29 numbered NIC records with divergent settings, including five that match earlier programs. Preserve the as-assigned and as-recorded histories separately. Keep current executables, templates and acquisition code untouched during this review.

## Coverage and data quality

The frozen snapshot contains 3,143 tracked files outside the stimulus image directory. Each source occurrence has a Git blob, SHA-256, path and available recorded identity, visit, date, phase and run. Unresolved fields remain empty. Separate inventories retain repeats, archived copies, programming history, original candidate links and exclusions. A dated visit here means one recorded ID, visit number and date with at least one selected active run. A numbered acquisition denotes the intended during-task period. Actual exposure is unverified.

| Evidence | Available | Interpretation |
|---|---|---|
| Behavioral sources | 687 files, 459 selected across cohorts and phases | The 188 active candidate runs exclude 24 pilot, 9 test and 1 unverified active run. |
| Active candidate file decisions | 295 files | 100 duplicate exports, 4 short attempts, 1 empty file and 2 ambiguous full runs withheld. |
| Candidate coverage | 21 recorded IDs, 50 dated visits, 49 nominal visits | 18 G and 3 unprefixed labels. No confirmed person count. Never join a G, R or legacy ID by numeric suffix. |
| Completion | 47 dates include both tasks, 43 include two runs of each | Three dates lack SST. One nominal visit recurs on two dates. Hold both dates out of longitudinal estimates. |
| After date review | 48 dates | 10 labels with three visits, 7 with two and 4 with one. Two observed intervals were under seven days. Verify dates before interpreting washout. |
| EEG and device | 582 EEG paths, 544 unique byte streams, 562 NIC information files | The recording audit is independent of behavior. Only exact, unique task and date matches enter active-visit summaries. |
| Frequency and programs | 103 frequency reports or diagnostics, 286 current protocol paths, 7 executables | Multiple versions and batch summaries can describe the same recording. No one-to-one relationship is presumed. |
| Impedance | 247 standalone and 226 continuous exports | Empty logs and historical copies remain explicit. |

**Attrition is unknown.** A missing third visit could mean ongoing enrollment, a change in ID, a failed recording or discontinuation. The registration targets are 48 people for Bandit and 42 for SST. Dividing these labels by either target would misstate enrollment. Among QC-eligible visits the three-visit count is nine labels per task. Requiring all three visits would unnecessarily exclude people from a two-condition comparison.

## Behavior and inhibition

![Accuracy by trial relative to reversal and feedback and stopping performance](performance.png)

The better option pays with probability 0.75. Trial zero is the first trial after the better option changes. Participants quickly returned to choosing it more often than chance. The left panel averages valid opportunities within each ID at each offset. In the right panel each ID contributes the mean of its eligible visits or runs. Bands and bars show pointwise 95% bootstrap intervals by recorded ID.

### Replaying the grant report

The November snapshot at e5514a6 and December main share the same behavioral analysis tree. The audit replayed November from its original archived inputs. The following comparison uses the earlier visit-weighted descriptive sample, including the earlier pooled SSRT rule. It isolates the effect of updating the sample. Rows below this table use the updated gates and equal weight per recorded ID.

| Descriptive measure | November | December |
|---|---|---|
| Dated visits and active runs | 23 and 85 | 50 and 188 |
| Bandit and SST visits | 23 and 21 | 50 and 47 |
| Adjacent valid transitions | 10,137 | 21,697 |
| Accuracy | 69.3% | 68.7% |
| Win-stay and lose-shift | 91.1% and 43.9% | 88.9% and 46.4% |
| Successful stops | 52.9% | 52.9% |
| Pooled SSRT under earlier rules | 238.2 ms across 17 visits | 224.3 ms across 35 visits |

### Outcome definitions and uncertainty

For the estimates below, the audit first averages observations within the exact recorded ID, then gives each ID the same weight. Rows count visits, runs or matched differences as applicable. Intervals resample IDs 4,000 times. Correlations use Spearman ranks of ID means on shared visits. Mixed model intervals are Wald intervals. Estimates are exploratory and unadjusted for multiple comparisons. Incomplete alias resolution can split one person across labels and make intervals too narrow. The ledger includes G-only, full-visit, spacing and date sensitivities.

The 95 Bandit runs lasted 600–603 seconds and contained 216–261 trials each, totaling 22,063. Flowers were scored by identity regardless of side. Only immediately adjacent valid choices in the same run contribute transitions. Of 50 visits, two had median RT below 200 ms. The stricter transition and within-run stimulus checks remove no additional visits. After the separate date hold, 88 runs over 46 visits contribute 20,005 transitions. The blinded mixed model gives a 2.39 log-odds increase in staying after a win versus a loss, with a 95% interval of 2.06 to 2.71, allowing subject slopes and adjusting for run, visit and trial position.

| Measure | IDs | Rows | Mean or effect | 95% interval | Unit |
| --- | --- | --- | --- | --- | --- |
| Chose the more rewarding option | 21 | 46 | 70.2 | 67.4 to 72.9 | % |
| Reward received | 21 | 46 | 59.9 | 58.4 to 61.2 | % |
| Valid choice | 21 | 46 | 99.4 | 98.9 to 99.7 | % |
| Median choice RT | 21 | 46 | 405.91 | 390.19 to 420.88 | ms |
| Stayed after a win | 21 | 46 | 90.6 | 87.1 to 93.7 | % |
| Shifted after a loss | 21 | 46 | 45.5 | 39.3 to 51.7 | % |
| Stay after win minus stay after loss | 21 | 46 | 36.1 | 30.8 to 41.6 | % |
| Five trials before reversal | 21 | 46 | 76.9 | 72.6 to 80.9 | % |
| First five from reversal | 21 | 46 | 50.8 | 47.1 to 54.0 | % |
| Change across reversal | 21 | 46 | -26.1 | -32.5 to -19.7 | % |
| Chose previous better option in first five | 21 | 46 | 49.2 | 46.0 to 52.9 | % |

### Stopping performance

The 93 active SST runs each contain 91 trials over about 601 seconds. The count of stop opportunities varies because stops are sampled probabilistically. Of 2,550 stops, 2,485 had a measured onset delay. For 65 early responses no delay was presented. Those trials count as failed stops and contribute the scheduled, pre-update staircase value to the mean delay. The saved active-task SSD is the next staircase value. The localizer schema stores a current SSD and can fill missing software timestamps. The two schemas are scored separately. The active-task check found no state or delay-tolerance mismatches.

The integration estimator replaces missed go responses with the maximum observed go RT, orders valid go responses including direction errors, takes the ceiling of go count times the failed-stop proportion and subtracts mean delay. The registered minimum of 50 stops applies across available active runs for each recorded ID. Of 93 active runs, 92 pass before the date check. One violated the race check. Holding the conflicting dates removes two runs. Reapplying the 50-stop minimum leaves one ID with 48 usable stops and removes two more runs. The primary estimate therefore includes 88 runs, 45 visits and 19 recorded IDs. The 90-run sensitivity counts all stops before the date check. Recomputing one quantile per visit gives a different quantity. The strict November package retained 35 of 47 pooled visits, while applying the person-level count and registration checks to pooled data retained 47 before the date hold. The strict package also changes other QC gates.

| Measure | IDs | Rows | Mean or effect | 95% interval | Unit |
| --- | --- | --- | --- | --- | --- |
| Primary run-level SSRT | 19 | 88 | 231.97 | 222.53 to 241.17 | ms |
| Count all stops before date hold | 20 | 90 | 232.97 | 223.87 to 241.56 | ms |
| Recomputed pooled visit SSRT | 19 | 45 | 226.31 | 215.12 to 237.30 | ms |
| Earlier strict pooled SSRT | 19 | 35 | 226.78 | 215.55 to 238.15 | ms |
| Saved SSD estimate minus primary | 19 | 88 | -0.92 | -1.82 to -0.06 | ms |
| Displayed delays only minus primary | 19 | 88 | 1.97 | 0.68 to 3.70 | ms |
| Successful inhibition | 19 | 88 | 52.5 | 51.6 to 53.5 | % |
| Go RT | 19 | 88 | 540.44 | 521.12 to 558.81 | ms |
| Go accuracy | 19 | 88 | 99.2 | 98.9 to 99.5 | % |
| Go omission | 19 | 88 | 0.2 | 0.1 to 0.5 | % |
| Go RT after failed minus successful stops | 19 | 88 | -4.24 | -22.04 to 12.75 | ms |
| Second half minus first half go RT | 19 | 88 | 39.26 | 24.52 to 55.89 | ms |
| Average run bet | 19 | 88 | 5.17 | 3.84 to 6.45 | task units |
| Run 2 minus run 1 bet | 19 | 43 | 0.18 | -1.01 to 1.36 | task units |

### Practice, fatigue and task specificity

Go responses slowed within runs. Accuracy rose by about four percentage points from visit 1 to visit 3 in the small subset with those visits. Faster responding in the short post-task SST runs coincided with fewer successful stops. The task sequence, practice, strategy, case mix and elapsed time can all contribute. There is no untreated time course here. Percentage differences are in percentage points. The shorter pre/post task comparison requires a single recorded run per task and phase on the same date. Short SST blocks do not supply a valid standalone SSRT comparison.

| Measure | IDs | Rows | Mean or effect | 95% interval | Unit |
| --- | --- | --- | --- | --- | --- |
| Accuracy, visit 2 minus 1 | 16 | 16 | 1.5 | -1.3 to 4.9 | % |
| Accuracy, visit 3 minus 1 | 9 | 9 | 3.7 | 1.2 to 5.8 | % |
| SSRT, visit 3 minus 1 | 10 | 10 | -13.07 | -42.19 to 16.53 | ms |
| Accuracy, task second minus first | 14 | 14 | 1.8 | -0.4 to 3.9 | % |
| SSRT, task second minus first | 15 | 15 | -12.58 | -31.56 to 7.78 | ms |
| Win-stay, second versus first run | 20 | 42 | -3.0 | -5.8 to -0.5 | % |
| SSRT, second versus first run | 19 | 43 | -5.38 | -18.85 to 9.57 | ms |
| Short Bandit, post minus pre accuracy | 20 | 42 | 2.1 | -1.4 to 5.9 | % |
| Short SST, post minus pre go RT | 20 | 40 | -38.94 | -67.35 to -10.38 | ms |
| Short SST, post minus pre stopping success | 20 | 40 | -4.6 | -8.1 to -1.5 | % |
| Short SST, post minus pre go accuracy | 20 | 40 | -0.8 | -3.0 to 1.1 | % |

Active trial tables support one schema per task. They contain no deployed build identifier. The October 15 source change added mood upload support and the November 13 main Bandit edit changed a start prompt. The separate November 4 protocol generator edit supplies a calendar sensitivity only. Accuracy averaged 70.2% through that edit and 70.3% afterward. Mean visit-level SSRT averaged 245.9 and 229.2 ms respectively. Restricting to visits where all four sets of comparable programmed and recorded fields agree gives 67.6% and 219.8 ms. Selection into these subsets differs. A version effect cannot be isolated.

### Mood and individual differences

There were 180 complete 10-item assessments on 188 runs, with all four assessments on 41 dates. The eight missing assessments came from the earliest two active collection dates. Each short-form score sums five ratings from 1 to 5 once per run, despite the repeated trial columns. After the date hold, 175 scores remain. There is little indication of a systematic shift from first to fourth assessment. Cross-task estimates remain imprecise. The association between slower responses and lower go accuracy is exploratory, with very little variance near ceiling. None of these associations estimates treatment moderation.

| Measure | IDs | Rows | Mean or effect | 95% interval | Unit |
| --- | --- | --- | --- | --- | --- |
| Positive affect | 21 | 175 | 12.41 | 10.91 to 13.89 | sum |
| Negative affect | 21 | 175 | 6.26 | 5.73 to 6.89 | sum |
| Fourth minus first positive affect | 20 | 40 | 0.53 | -1.04 to 2.33 | points |
| Fourth minus first negative affect | 20 | 40 | 0.12 | -0.57 to 0.92 | points |
| Accuracy and SSRT | 19 | 19 | 0.37 | -0.15 to 0.72 | Spearman rho |
| Win-stay and SSRT | 19 | 19 | 0.20 | -0.28 to 0.61 | Spearman rho |
| Lose-shift and SSRT | 19 | 19 | -0.21 | -0.64 to 0.28 | Spearman rho |
| Go RT and go accuracy | 19 | 19 | -0.55 | -0.77 to -0.19 | Spearman rho |
| Positive affect and accuracy | 21 | 21 | 0.10 | -0.44 to 0.56 | Spearman rho |
| Negative affect and SSRT | 19 | 19 | -0.04 | -0.53 to 0.48 | Spearman rho |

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

| Measure | IDs | Rows | Mean or effect | 95% interval | Unit |
| --- | --- | --- | --- | --- | --- |
| Dual versus single with κ, PSIS | 21 | 88 | 5.49 | -6.81 to 20.87 | total log score |
| Dual versus single with κ, held out | 20 | 42 | 4.70 | -4.90 to 14.88 | total log score |
| Adding κ to single, held out | 20 | 42 | 165.83 | 50.31 to 294.90 | total log score |
| Adding κ to dual, held out | 20 | 42 | 159.91 | 51.01 to 281.44 | total log score |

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

| Measure | IDs | Rows | Mean or effect | 95% interval | Unit |
| --- | --- | --- | --- | --- | --- |
| Bandit feedback theta | 19 | 56 | 0.73 | 0.40 to 1.07 | dB |
| Bandit choice beta | 19 | 56 | -0.82 | -1.07 to -0.55 | dB |
| SST correct-go beta | 6 | 7 | -1.03 | -1.50 to -0.56 | dB |
| Paired change in feedback theta | 14 | 22 | -0.23 | -0.70 to 0.23 | dB |
| Paired change in choice beta | 14 | 22 | 0.03 | -0.17 to 0.25 | dB |
| Baseline feedback theta and accuracy | 16 | 16 | -0.06 | -0.59 to 0.58 | Spearman rho |
| Baseline choice beta and accuracy | 16 | 16 | -0.08 | -0.61 to 0.45 | Spearman rho |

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

| Measure | IDs | Rows | Mean or effect | 95% interval | Unit |
| --- | --- | --- | --- | --- | --- |
| Bandit absolute beta difference | 14 | 21 | 2.66 | 1.71 to 3.77 | Hz |
| SST absolute beta difference | 14 | 23 | 2.71 | 1.51 to 4.25 | Hz |
| Bandit other-ID error minus within-ID error | 14 | 21 | 1.61 | 0.16 to 2.90 | Hz |
| SST other-ID error minus within-ID error | 14 | 23 | 1.74 | 0.54 to 2.81 | Hz |
| Periodic versus interior choice beta | 15 | 24 | 4.61 | 2.92 to 6.47 | Hz |
| Periodic versus interior stimulus beta | 10 | 14 | 6.72 | 4.50 to 9.14 | Hz |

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

## Waveforms and the cost of artifact screening

The earlier single-record and group scripts used channel position and a late post-feedback reference interval. The reconstruction uses the channel named F3, a six-channel scalp average excluding Fp1 and the cheek, and a −200 to 0 ms baseline. The display covers −500 to +1,000 ms. Feedback events are typically 2.57 seconds apart, but the decision can fall in the displayed pre-period. The principal gain-minus-loss score is the mean from 200 to 400 ms. The response-locked SST baseline can contain preparation. In both tasks software event times and the absence of independent onset verification limit interpretation.

**Retention depends strongly on the analysis.** There were 9,321 eligible gain or loss events in 81 uniquely linked feedback recordings passing input checks. Each summarized file requires ten trials of each outcome. Comparisons average trials per outcome, recordings within ID and then IDs. Every screen keeps both outcomes on the same recording.

| F3 analysis | Gain and loss trials | Files | Recorded IDs | Paired visits |
|---|---|---|---|---|
| Conservative segmented 0.1–30 Hz | 63 and 29 | 2 | 2 | 0 |
| Exploratory local 1–30 Hz, cheek first | 2,805 and 1,923 | 63 | 19 | 23 |
| Exploratory local, both ocular screens | 1,565 and 1,071 | 37 | 16 | 11 |

The segmented analysis ports November’s protected filtering, including the 30-second source edge guard, native discontinuity and drift cuts, 10-second internal guards and three padding continuations. It adds cheek-first screening to the slower Fp1 screen. Losses concentrate in stretches too short for independent filtering. November’s cross-fitted regression and independent component correction were reviewed separately. They had no qualifying paired endpoint and independent tests exposed possible neural distortion. This audit did not promote their candidate recoveries.

**The larger sample is a sensitivity analysis.** It retains the recording gate, source edges, local amplitude, step and flat checks. It filters continuously at 1–30 Hz and shortens the ocular buffer to 0.5 seconds, omitting the extra slow ocular screen and segment protection. It cannot establish that a recovered epoch contains undistorted neural activity.

![Exploratory F3 gain and loss waveforms before and after, with uncertainty](feedback.png)

The gray region marks 200–400 ms. Colored bands show pointwise 95% bootstrap intervals over IDs. The two panels include all usable files per period. The separate difference plot below restricts to paired visits. Neither graph separates assignments. Differences at isolated time points are unsuitable for inference.

![Paired F3 difference waves and response-locked correct go activity](paired.png)

The left panel uses 23 paired visits in 15 recorded IDs. The right shows 56 correct-go recordings from 19 IDs with at least ten responses. Only 11 linked recordings retained ten successful stops, and only one retained ten failed stops under local screening. We withheld a stop-success versus failure estimate. Stop events that could be reconstructed from scheduled delays, implausible delays and pre-display errors are kept out of stop-locked waveforms. Correct-go responses may still be logged or derived software times.

| Measure | IDs | Rows | Mean or effect | 95% interval | Unit |
| --- | --- | --- | --- | --- | --- |
| Gain minus loss, local screening | 19 | 63 | 0.11 | -0.19 to 0.38 | µV |
| Same trials, continuous 0.1 Hz | 19 | 63 | 0.30 | -0.35 to 1.00 | µV |
| Same trials, acquisition reference | 19 | 63 | -0.17 | -1.23 to 0.64 | µV |
| Same trials, include Fp1 in reference | 19 | 63 | -0.03 | -0.12 to 0.06 | µV |
| Require both ocular screens | 16 | 37 | 0.11 | -0.12 to 0.37 | µV |
| Paired change in gain minus loss | 15 | 23 | 0.07 | -0.40 to 0.49 | µV |
| Paired change with both ocular screens | 8 | 11 | 0.23 | -0.45 to 0.71 | µV |
| F3 waveform baseline RMS | 19 | 63 | 0.58 | 0.44 to 0.73 | µV |
| F3 theta power, gain minus loss | 19 | 63 | 0.34 | 0.04 to 0.71 | dB |
| Correct-go voltage relative to baseline | 19 | 56 | 1.40 | 0.75 to 2.15 | µV |
| Pre gain minus loss and accuracy | 17 | 17 | 0.32 | -0.17 to 0.76 | Spearman rho |
| Pre theta contrast and accuracy | 17 | 17 | -0.37 | -0.76 to 0.17 | Spearman rho |

The gain-minus-loss voltage is small compared with baseline noise and changes sign under other references. The exploratory F3 theta difference uses 4–8 Hz Hilbert power at 200–500 ms relative to −450 to −150 ms, measured on the continuous signal. Its interval excludes zero in the larger analysis, but residual artifacts, smoothing across the event, selection, multiple comparisons and absence of conservative paired data limit the claim. Do not treat the positive correct-go voltage as evidence of stopping.

### Independent challenges before filtering

The audit selected 18 recordings by content hash after the global reference gate. At fixed times it added known neural-like pulses, proxy-specific blink spread or slow drift before preprocessing. Of 53 otherwise eligible local windows, all retained an isolated F3 pulse. The expected score after referencing was 3.71 µV and the local filter preserved 2.42 µV. Cheek-first screening retained 6 of 53 contaminated cheek-dominant windows and 47 of 53 contaminated Fp1-dominant windows. The latter would leave roughly 13 µV of spurious response. Of 20 previously eligible windows requiring both proxies, none of the Fp1-dominant challenges survived but six cheek-dominant challenges did. Background and morphology matter.

No native injection windows passed the full conservative gate before injection in this small sample. A clean synthetic control passed the preservation check. Neither detector has a validated real-world sensitivity or specificity. Obtain separate calibration or independent manual labels, and test recovery on held-out individuals before presenting the local series as a neural endpoint.

## Delivery evidence and impedance

**Hold treatment interpretation.** The 50 dated visits yielded 194 numbered NIC records, including seven extra records within nominal task/run groups. Of those records, 121 include stimulation metadata and 73 lack a stimulation block. All 121 report zero stimulation samples. The files document configurations and acquisition activity. They do not establish whether participants received current, completed the intended waveform, experienced an interruption or received no current.

| Visit evidence | Dates | Decision |
|---|---|---|
| Four comparable programs and NIC configurations agree | 18 | Preserve as configuration agreement only |
| Program and NIC fields differ without a restart flag | 5 | Review the exact deployed file and logs |
| Visit conflict or repeated numbered recording | 8 | Reconcile chronology before matching |
| Partial evidence or no stimulation block | 19 | Obtain independent execution evidence |

Across individual records, 92 comparable blocks agree and 29 differ. Five discrepancies can be reproduced by earlier XML at the same path. Differences involve programmed frequencies, ramps, duration and sometimes roles, phase, amplitude or location. An older match is a lead for review. It cannot identify the program actually loaded. The private visit and run tables link current, historical and observed evidence without assigning treatment.

### The generator cannot serve as the deployment record

The history includes 368 distinct protocol path-and-blob combinations, with 286 paths at the frozen commit and 262 under generated. The audit retained step type, ramps, duration, electrode index and role, location, AC and DC amplitude, frequency, phase and random-noise amplitude. These are private fields. The current regular and sham templates use different step types. The November 4 change at e7a76b7 unconditionally rewrites step type to 7, both ramps to 30 and the sham ramp to 0 in the shared replacement function. Both template branches call it. The October 22 source revision had described an EEG-only sham. The XML history contains multiple role and ramp patterns.

The committed generator executable last changed October 22 and the frequency executable October 20. Among 140 current generated path versions introduced after November 4, 88 retain type 0 and the other 52 have type 7 with a nonzero sham ramp. None match the combined type and sham-ramp rewrite. Git dates describe when content appeared. They cannot show which binary ran or interpret NIC’s step semantics. Do not rebuild the executable from this source on the strength of this review. Compare hashes to the deployed computer and request manufacturer interpretation and the acquisition-side execution or current record.

### Channel 1 over time

![Channel 1 exact 150000 flags by month and mode](impedance.png)

A flag means an exact reading of 150000. The graph counts exports with at least one flag and includes repeated checks. Of 226 continuous files, 50 contain no usable rows. Of 176 usable continuous exports only one had a channel 1 flag, four readings in October. None did in November or December. A continuous reading is conditional on having progressed to recording and is a different measurement context.

Standalone flags occurred on 13/60 October checks and 32/92 November checks. In November 31 of 32 were isolated to channel 1 and the flags spanned nine days. December had 0/44 through December 11 across seven days, including three other high non-sentinel readings. The last exact flag was November 18, followed by 78 standalone checks without one. Deduplicating bytes within month gives 32/91 in November and 0/44 in December. Eight older standalone path versions remain separate, including six flagged records. Adding them indiscriminately would inflate historical counts.

The October pattern included frequent flags on channels 5–8. In November these channels rarely flagged. Multiple channels, disconnected positions, changes in monitoring, successful retries before recording and different hardware paths are plausible explanations. Zeros, high readings and exact flags are counted separately. Standalone files have no verified wiring map. Of 176 usable continuous logs, 164 have a single same-name, same-visit NIC record within two seconds. Only these receive a provisional configured location and role. The remaining 12 lack a unique link.

The check-only XML has eight type-2 electrodes, some zero amplitudes and a nonzero 300-second step with ramps. The operator reports using only the impedance function, replacing components and swapping labels, and a successful test-head check on two leads. There is no dated intervention record or verified lead-to-port map. Neither the XML nor the decline in flags demonstrates what ran or proves a fix. Obtain the device channel, physical lead, scalp position, displayed label and connection state together in the existing quality logs. Ask Neuroelectrics to interpret the sentinel, channel roles, reference configuration and sample-counter behavior.

## Registration and status

The audit used the public [SST registration](https://osf.io/dg6yt/overview) and [Bandit registration](https://osf.io/wcbu3/overview). Full response digests are pinned in the code. The mapping is downloadable as [preregistration.csv](preregistration.csv). All models that use actual treatment or clinical information remain blocked. No condition key was imputed from any protocol, frequency, ID, sequence or measured signal.

| Plan | Outcome and decision | Implementation | Status |
| --- | --- | --- | --- |
| Both | Use counterbalanced within-person contrasts. Each contrast requires both relevant conditions. Do not require all three. Check the SST minimum one-week interval. | behavior.py keeps dates separate. models.R pair() uses only each pair. | Two short observed gaps need review. No authorized assignment, verified identities or delivered exposure. Pair counts by arm unknown. |
| Both | Baseline frontal spectral parameterization including FCz. Largest periodic center in 4–8 or 13–30 Hz. If no theta peak use IAF minus 5, then 6 Hz. Beta fallback is 20 Hz. Record method. | spectra.py uses separate pre tasks and labels fallback routes. F3, FCz and F4, P3/P4 alpha. Baseline task and fit settings are audit choices. | Reconstructed offline. Fallback is never counted as a measured peak. Cannot verify selection or delivery from this result. |
| Bandit · wcbu3 | Within-person study, target 48. Session needs ≥80% valid, scorable feedback and sufficient adjacent win and loss transitions. Exclude >95% one side or stimulus or median RT <200 ms. Poor learning alone is allowed. | behavior.py bandit_visit checks mappings and contingencies, at least one of each transition, sensitivity ≥10 of each and within-run stimulus check. No cross-run transitions. | 48 of 50 pass, 46 after conflicting dates. Computational failure does not remove behavioral data. |
| Bandit H1 | Lower stay after win and higher shift after loss under theta versus sham and theta versus beta. | Separate Bernoulli logit mixed models after wins and losses, participant intercept. models.R bandit_h1_* runs each contrast. | Simulated only. Blinded history effect is a separate check. |
| Bandit H1 secondary | Single or dual learning rates with or without perseveration, hierarchical, joint condition effects, posterior means and 95% credible intervals. Interpret asymmetry only after dual plus perseveration beats single plus perseveration by PSIS-LOO. | learning.py choice models, grouped predictive scores, recovery, posterior simulations and joint synthetic condition contrasts. | Blinded models fitted. Diagnostic and predictive uncertainty preclude an asymmetry claim. Arm comparisons blocked. |
| Bandit H2 within | PA and NA separately after each 10-minute run, categorical time by condition with task order and elapsed time. | behavior.py scores the 10-item form once per run. models.R contains a separate synthetic trajectory for each valence. | 180 complete run assessments. Descriptive time course only. Obtain actual stimulation and questionnaire times. |
| Bandit H2 post | Immediate post and hours 1 through 4, condition by categorical time, adjusting for the corresponding pre score. | Separate baseline-adjusted PA and NA mixed models in models.R on generated outcomes only. | Baseline and follow-up responses unavailable. A task-end rating cannot stand in for either. |
| Bandit H3 | Centered CUDIT-R by condition on win and loss behavior and conditional learning outcomes. Report contrast interactions and intervals. | Simulated centered severity by treatment in models.R. Do not add an unsupported learning-rate moderator. | Blocked by scores and assignment. RL moderation also requires a defensible model comparison. |
| Bandit exploratory | Depression, anhedonia, gambling involvement and reward-learning changes associated with inhibition. | integrate.py uses matched behavioral visits for correlations without treatment. | Blinded association only. Symptom and treatment-change analyses blocked. |
| SST · dg6yt | Target 42. Exclude fewer than 50 stop trials across available runs for an ID, >25% go omissions, failed-stop RT ≥ correct go RT, stop-response probability outside 0.25–0.75, go accuracy <60%, negative SSRT. | behavior.py sst_run checks active candidate runs, finite timings, staircase and race ordering. Run-level integration uses maximum observed go RT for misses and ceiling rank. | 92 of 93 runs pass initially. 88 remain after the date hold and recount. Pooled visit estimates are sensitivities. |
| SST H1 | Shorter run-level SSRT under beta versus sham and beta versus theta. Participant intercept, session order if applicable. | models.R sst_h1_* includes visit order. Blinded session, task order and run checks are separate. | Synthetic arm comparisons only. |
| SST secondary | Probability of successful inhibition, go RT and accuracy as specificity checks. Exploratory post-error slowing after failed versus successful stops. | behavior.py and integrate.py summarize task performance. models.R tests binomial stop probability on simulated contrasts. | Blinded estimates available. No treatment comparisons. |
| SST H2 | Longer SSRT with continuous GSAS, controlling for condition. | models.R sst_h2_* tests the continuous term with participant intercept on each synthetic pair. | No authorized scores or condition. A joint three-level model is also checked on simulated rows. |
| SST H3 | Larger SSRT benefit at higher GSAS. Test GSAS by stimulation for both beta contrasts. | models.R sst_h3_* uses continuous interaction and participant intercept. | Synthetic only. No clinical inference. |
| SST exploratory | Depression and anhedonia associations and moderation. Gambling involvement, average bets and change across runs, SPSRQ reward sensitivity. Beta and rule maintenance. | integrate.py gives bets, changes, reversal adaptation and perseverative choices. | Clinical scales, verified group and arm comparisons unavailable. |
| Both · recruitment | For the secondary gambling group require SOGS ≥1, BBGS ≥1 and gambling in the last 30 days. The comparison group requires zero on both and no recent gambling. The cannabis grouping uses CUDIT-R ≥13. | Keep mixed gambling profiles unresolved pending adjudication. Continuous GSAS and centered CUDIT-R remain distinct from screening groups. | No authorized measures. Recruitment letters cannot establish symptom status. |

## Handoff and decision order

These are proposed owners. Share the minimum records through approved restricted storage. Send no re-identification list, individual results, clinical export, assignment key or operator notes through the repository.

**David**  Confirm the enrolled cohort, freeze the separate randomized and delivery analyses, and resolve protocol deviations with the study team before unblinding. Keep the behavioral outcomes primary. Carry forward group band power as exploratory and defer individual targeting.

**Jacob**  Reconcile the 29 configuration differences and seven extra NIC records using archived program hashes, run order and interruption notes. Verify the deployed executable provenance. Obtain vendor guidance on zero stimulation counts, step types and sham ramps. Preserve unverifiable deliveries as unknown.

**Avi**  Supply the dated acquisition log, deployed executable hashes, actual loaded program identifiers and any separate NIC delivery or interruption exports. Confirm the timing of any hardware changes and the ports, cheek and ear-clip wiring. Identify existing blink-calibration files and clarify missing or restarted task blocks. No participant rerun or executable rebuild is requested.

**Jamie**  Check the four shorter-window and two longer-window batch discrepancies against original input hashes and selected restarts. Review uncertain clocks and repeated baselines. For the next study validate specificity on matched noise and known signals, and repeat baselines independently before pooling visits.

**Katie**  Reconcile the recorded ID namespaces, the duplicate dated visit and visit disposition against the approved de-identified enrollment roster. Request the original allocation record from its custodian with participant, visit, assignment version and date. Keep the lookup separate from analysis until authorization.

**Rebecca**  Check baseline, immediate post and hourly PANAS availability with timestamps and form versions. Request authorized scored GSAS, SOGS, BBGS, recent gambling involvement, CUDIT-R, depression, anhedonia and SPSRQ measures, including missingness and assessment dates. Confirm which file represents each scheduled time point.

**Next scientific decision**  First lock identity and visit eligibility. Then reconcile planned versus documented exposure and deviations. Only then run the independently eligible treatment pairs under the registered models. For subsequent studies prioritize immutable acquisition and delivery logs, synchronized onset verification, separate calibration and enough independent events to validate the intended mechanism.
