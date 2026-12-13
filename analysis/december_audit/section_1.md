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

@stats
bandit_accuracy Chose the more rewarding option
bandit_reward Reward received
bandit_valid_rate Valid choice
bandit_rt_ms Median choice RT
bandit_p_win Stayed after a win
bandit_p_loss Shifted after a loss
bandit_choice_difference Stay after win minus stay after loss
bandit_pre_reversal_accuracy Five trials before reversal
bandit_post_reversal_accuracy First five from reversal
bandit_reversal_drop Change across reversal
bandit_perseverative_choice_rate Chose previous better option in first five

### Stopping performance

The 93 active SST runs each contain 91 trials over about 601 seconds. The count of stop opportunities varies because stops are sampled probabilistically. Of 2,550 stops, 2,485 had a measured onset delay. For 65 early responses no delay was presented. Those trials count as failed stops and contribute the scheduled, pre-update staircase value to the mean delay. The saved active-task SSD is the next staircase value. The localizer schema stores a current SSD and can fill missing software timestamps. The two schemas are scored separately. The active-task check found no state or delay-tolerance mismatches.

The integration estimator replaces missed go responses with the maximum observed go RT, orders valid go responses including direction errors, takes the ceiling of go count times the failed-stop proportion and subtracts mean delay. The registered minimum of 50 stops applies across available active runs for each recorded ID. Of 93 active runs, 92 pass before the date check. One violated the race check. Holding the conflicting dates removes two runs. Reapplying the 50-stop minimum leaves one ID with 48 usable stops and removes two more runs. The primary estimate therefore includes 88 runs, 45 visits and 19 recorded IDs. The 90-run sensitivity counts all stops before the date check. Recomputing one quantile per visit gives a different quantity. The strict November package retained 35 of 47 pooled visits, while applying the person-level count and registration checks to pooled data retained 47 before the date hold. The strict package also changes other QC gates.

@stats
sst_ssrt_ms Primary run-level SSRT
all_stops_sensitivity Count all stops before date hold
pooled_ssrt Recomputed pooled visit SSRT
strict_pooled_ssrt Earlier strict pooled SSRT
sst_saved_bias Saved SSD estimate minus primary
sst_displayed_bias Displayed delays only minus primary
sst_p_success Successful inhibition
sst_go_rt_ms Go RT
sst_go_accuracy Go accuracy
sst_omission_rate Go omission
sst_pes_ms Go RT after failed minus successful stops
sst_go_rt_half_change_ms Second half minus first half go RT
sst_bet Average run bet
run2_minus_1_bet Run 2 minus run 1 bet

### Practice, fatigue and task specificity

Go responses slowed within runs. Accuracy rose by about four percentage points from visit 1 to visit 3 in the small subset with those visits. Faster responding in the short post-task SST runs coincided with fewer successful stops. The task sequence, practice, strategy, case mix and elapsed time can all contribute. There is no untreated time course here. Percentage differences are in percentage points. The shorter pre/post task comparison requires a single recorded run per task and phase on the same date. Short SST blocks do not supply a valid standalone SSRT comparison.

@stats
visit2_minus_1_accuracy Accuracy, visit 2 minus 1
visit3_minus_1_accuracy Accuracy, visit 3 minus 1
visit3_minus_1_ssrt_ms SSRT, visit 3 minus 1
second_task_minus_first_accuracy Accuracy, task second minus first
second_task_minus_first_ssrt_ms SSRT, task second minus first
run2_minus_1_p_stay_win Win-stay, second versus first run
run2_minus_1_ssrt_ms SSRT, second versus first run
brief_post_pre_choice_accuracy Short Bandit, post minus pre accuracy
brief_post_pre_go_rt_mean_ms Short SST, post minus pre go RT
brief_post_pre_stop_success_rate Short SST, post minus pre stopping success
brief_post_pre_go_accuracy Short SST, post minus pre go accuracy

Active trial tables support one schema per task. They contain no deployed build identifier. The October 15 source change added mood upload support and the November 13 main Bandit edit changed a start prompt. The separate November 4 protocol generator edit supplies a calendar sensitivity only. Accuracy averaged 70.2% through that edit and 70.3% afterward. Mean visit-level SSRT averaged 245.9 and 229.2 ms respectively. Restricting to visits where all four sets of comparable programmed and recorded fields agree gives 67.6% and 219.8 ms. Selection into these subsets differs. A version effect cannot be isolated.

### Mood and individual differences

There were 180 complete 10-item assessments on 188 runs, with all four assessments on 41 dates. The eight missing assessments came from the earliest two active collection dates. Each short-form score sums five ratings from 1 to 5 once per run, despite the repeated trial columns. After the date hold, 175 scores remain. There is little indication of a systematic shift from first to fourth assessment. Cross-task estimates remain imprecise. The association between slower responses and lower go accuracy is exploratory, with very little variance near ceiling. None of these associations estimates treatment moderation.

@stats
mood_pa Positive affect
mood_na Negative affect
last_first_pa Fourth minus first positive affect
last_first_na Fourth minus first negative affect
accuracy_vs_ssrt_ms Accuracy and SSRT
p_win_vs_ssrt_ms Win-stay and SSRT
p_loss_vs_ssrt_ms Lose-shift and SSRT
go_rt_ms_vs_go_accuracy Go RT and go accuracy
pa_vs_accuracy Positive affect and accuracy
na_vs_ssrt_ms Negative affect and SSRT
