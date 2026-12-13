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

@stats
gain_loss_local_1hz Gain minus loss, local screening
gain_loss_local_01hz Same trials, continuous 0.1 Hz
gain_loss_local_native Same trials, acquisition reference
gain_loss_local_seven Same trials, include Fp1 in reference
gain_loss_local_both Require both ocular screens
post_pre_local_1hz Paired change in gain minus loss
post_pre_local_both Paired change with both ocular screens
local_1hz_baseline_rms F3 waveform baseline RMS
local_1hz_theta_gain_loss F3 theta power, gain minus loss
response_locked_go Correct-go voltage relative to baseline
pre_response_behavior Pre gain minus loss and accuracy
pre_theta_behavior Pre theta contrast and accuracy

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

@registration

## Handoff and decision order

These are proposed owners. Share the minimum records through approved restricted storage. Send no re-identification list, individual results, clinical export, assignment key or operator notes through the repository.

**David**  Confirm the enrolled cohort, freeze the separate randomized and delivery analyses, and resolve protocol deviations with the study team before unblinding. Keep the behavioral outcomes primary. Carry forward group band power as exploratory and defer individual targeting.

**Jacob**  Reconcile the 29 configuration differences and seven extra NIC records using archived program hashes, run order and interruption notes. Verify the deployed executable provenance. Obtain vendor guidance on zero stimulation counts, step types and sham ramps. Preserve unverifiable deliveries as unknown.

**Avi**  Supply the dated acquisition log, deployed executable hashes, actual loaded program identifiers and any separate NIC delivery or interruption exports. Confirm the timing of any hardware changes and the ports, cheek and ear-clip wiring. Identify existing blink-calibration files and clarify missing or restarted task blocks. No participant rerun or executable rebuild is requested.

**Jamie**  Check the four shorter-window and two longer-window batch discrepancies against original input hashes and selected restarts. Review uncertain clocks and repeated baselines. For the next study validate specificity on matched noise and known signals, and repeat baselines independently before pooling visits.

**Katie**  Reconcile the recorded ID namespaces, the duplicate dated visit and visit disposition against the approved de-identified enrollment roster. Request the original allocation record from its custodian with participant, visit, assignment version and date. Keep the lookup separate from analysis until authorization.

**Rebecca**  Check baseline, immediate post and hourly PANAS availability with timestamps and form versions. Request authorized scored GSAS, SOGS, BBGS, recent gambling involvement, CUDIT-R, depression, anhedonia and SPSRQ measures, including missingness and assessment dates. Confirm which file represents each scheduled time point.

**Next scientific decision**  First lock identity and visit eligibility. Then reconcile planned versus documented exposure and deviations. Only then run the independently eligible treatment pairs under the registered models. For subsequent studies prioritize immutable acquisition and delivery logs, synchronized onset verification, separate calibration and enough independent events to validate the intended mechanism.
