# BlueSky follow-up • December 11, 2026 snapshot

**The EEG responses were present before the active task. We see no clear average shift from pre to post. The effect of stimulation remains unknown.** This is an earlier, blinded snapshot. Identity, delivery and independent EEG review remain incomplete.

## Three different comparisons

**Within trials.** In the Bandit task, 4–8 Hz power rose after feedback (200–800 ms versus 800–300 ms before feedback). Power at 13–30 Hz fell around the choice (400 ms before to 100 ms after versus 1,200–700 ms before). We averaged trials within recordings, then recordings within recorded IDs. Pooling both phases gives +0.73 and −0.82 dB across 56 recordings and 19 IDs. These are event responses, measured relative to each trial's own baseline.

**Within visits.** Restricting to the 22 visits with both phases across 14 IDs, theta went from +0.97 to +0.74 dB. Post minus pre was −0.23 dB (95% interval −0.70 to +0.23). Beta went from −0.74 to −0.71 dB, a difference of +0.03 dB (−0.17 to +0.25). The values describe event responses in each recording. A small positive difference for beta means slightly weaker suppression. The data allow changes in either direction. All eight alternate analyses per band also include zero for post minus pre.

![Paired task responses and post minus pre](prepost.png)

**Across assignments.** A stimulation test needs the randomized condition for each visit. Compare within-visit changes under each active condition against sham within participants, accounting for visit order. A pooled result can conceal opposing effects. Retain randomized observations with uncertain exposure and report verified delivery separately. Do not use frequency values, filenames or counterbalance guesses to infer treatment.

## EEG quality

Group directions survived changing reference, filter, event timing and ocular screening. Both-proxy screening retained 41 theta and 40 beta recordings from 16 IDs. The stricter clock check retained 52 and 50 recordings. Early versus late half correlations were 0.68 and 0.74 across recordings. Neither verifies individual peaks. Timestamps matched samples within 1 ms after selection. Physical display latency remains unknown.

![Within-trial EEG responses across processing choices](bands.png)

Of 178 pre/post recordings linked to a single recorded visit and task, 17 had median filtered scalp correlation above 0.90. In 11, subtracting the scalp average left a median 1.1% of variance. In six, F3 was about seven times larger than the other leads and strongly anticorrelated with them (median r −0.98). Subtracting the average still left 98.5% of variance in this second pattern. Both patterns merit review. Excluding the high-correlation files left theta +0.78 and beta −0.85 dB.

![Correlation and variance after subtracting the scalp mean](reference.png)

The F3 pattern appeared on 4 of 10 ID dates with a same-day channel-1 flag and 1 of 34 with checks but no flag. Two dates lacked matching checks. It appeared on 5 of 24 dates through November 18 and 0 of 22 later. All-channel standalone flags ceased after the last one on November 18. For channel 1 there were 45 flagged checks in 118 from October to that point and 0 in 78 afterward. Fourteen flags came from one day and label. Same-day checks cannot identify a physical lead or establish a repair.

## Reward learning

The two-rate model predicted 65.9% accuracy, 88.2% win-stay and 41.6% lose-shift. Observed values were 70.1%, 90.6% and 45.4%. It tracked the first reversal trial but underestimated recovery 3–5 trials later (57.5% versus 69.4%). The gap was already present early and persisted late. After two losses on the same flower, 15 of 21 IDs fell outside their predictive intervals. Treat switching as a strategy clue. The [Bandit registration](https://osf.io/wcbu3/overview) has no consecutive-loss exclusion.

![Observed and predicted behavior](learning.png)

Retain choice repetition. Direct refitting reduced the two-rate advantage from 8.3 to 4.9 log units (95% interval −9.5 to +21.4). Across 42 held-out second runs, the advantage was 2.3 (−6.4 to +10.4). A separate two-loss switch term improved holdout scores for 13 of 20 IDs. Two IDs supplied most of the gain, and its interval included zero. Lapse recovery was weak. Keep both extensions exploratory.

## Stopping

Mean eligible stopping latency was 232 ms across 88 runs and 19 IDs. Go responses slowed by 39 ms within runs. Median slowing was 44 ms and the fast end also slowed by 21 ms. Removing responses immediately after stop trials left 37 ms of slowing. After adjustment, slowing was 23 ms smaller in run two. Practice or initial pacing is plausible. A simple accumulating fatigue explanation fits poorly. Task order and the change in stopping latency across visits remain uncertain.

![Within-run and paired stopping results](stopping.png)

In the short assessments, go responses sped up by 39 ms and stopping success declined 4.6 percentage points. Both occurred together in 19 of 40 visit pairs. Signal delay also shortened by 38 ms, leaving only a 1 ms shift in the difference between go time and delay. The staircase adapts to performance. These data cannot separate strategy, practice and changes in inhibition. See the [SST registration](https://osf.io/dg6yt/overview).

## Collection and delivery

There are 50 dated visits under 21 recorded labels, with four selected runs on 43 dates. All seven incomplete dates were in November. Of 194 numbered NIC records, 73 specify EEG-only mode. The other 121 have zero stimulation samples. Recorded settings match 92 current files and differ in 29. Five match older files. Four discrepancies also involve sham ramp. No execution was verified. Start with the [team handoff](../HANDOFF.md).

[Updated cumulative ledger](ledger.csv) · [Follow-up estimates](followup.csv) · [Methods and reproduction](../README.md) · [Frozen audit](../../december_audit/results/README.md)
