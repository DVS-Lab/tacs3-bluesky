# December 11 snapshot • Reconciliation still open

## Draft for the study team

@Avi, @Jacob, @Ryan — We checked the original timestamps and protocol versions. Six of seven repeated slots have just one recording overlapping the selected behavioral run. Two other recordings labeled Bandit align with SST. Five of 29 configuration discrepancies fit earlier files. We still need evidence of what actually ran. Please use the restricted visit queue, starting with priority 1.

- @Avi — Please locate the original NIC session exports and interruption logs, loaded protocol copies, installed build hashes and dates. Six recordings had large F3 signals moving opposite to other leads. What changed around November 18 in equipment, reference, leads or which checks were saved?
- @Jacob — Please check the 29 comparisons and seven repeated slots independently, follow up with Neuroelectrics below and oversee the Windows QA rollout.
- @Ryan — Please compare the time candidates, run gaps, repeat dates and short intervals against visit and upload logs. Confirm the legacy ID crosswalk and dispositions with Avi. Please point us to the restricted records below or flag anything never collected.

Record each decision with a dated source in the private case log. Please keep identifiers, clinical records, screenshots and the original assignment key out of GitHub and group chat.

## Draft for Neuroelectrics

For NIC 2.1.4.4 and firmware 4021, what exactly does a zero stimulation-record count mean with a populated configuration, and how does that differ from a missing block or EEG-only mode? Which original file, stream and fields establish actual output by channel with timestamps, step start/end, completion, pause/abort, impedance stop and error codes? Please distinguish commands from measured current, including when recording was disabled. Can these records be retrieved retrospectively?

How do step types 0 and 7 interact with rampSham, rampUp, rampDown and duration in this version? Does the reported sham ramp establish execution or only configuration? How do standalone ImpVal and continuous IMP encode 150000, zero, saturation, open, unused and invalid channels? How are physical indices mapped when locations or roles change? Can changes to mode, export settings or filtering suppress those entries? Can internal referencing or channel processing produce one large opposite-polarity channel and nearly identical waveforms across the others? Which recorded fields identify the actual reference?

## Restricted handoff

Run `python analysis/followup/run.py` after the frozen audit. Open `audit_private/followup/queue.html`, then tracker.html. Filter by category, owner or case ID. Check the exact paths and hashes in tracker.csv against time_intersections.csv, delivery_crosscheck.csv and visit_crosscheck.csv. History findings cite Git objects. Record a single status per case in case_updates.csv with evidence reference, reviewer and review date, then run `python analysis/followup/reconcile.py`. A reviewed status never changes original labels or analytical inclusion. Require a documented mapping and independent approval for any new analysis version. Each source can trigger more than one review.

The blank CSVs in empty_contracts describe the outstanding records. Use separate access-controlled study storage for completed copies. Provide pointers or coded extracts only. Keep the original randomization key with its authorized custodian.

- enrollment and aliases — consent, enrollment, randomization and visit dispositions including missing, stopped, repeated or rescheduled visits, plus the three legacy crosswalks. Keep unlinked IDs separate.
- allocation and acquisition — dated original randomization and amendment history separately from exact loaded XML, build, equipment, operator code, attempt, native execution and verified output evidence. Retain all randomized records for assignment analyses, including uncertain exposure. Report documented delivery separately.
- mood — baseline, immediate post and hours 1–4 with actual times, scale and item coding. Ten-item run records exist for 180/188 runs. Confirm the eight gaps and any documented mapping before requesting duplicate assessments. An upload receipt does not establish a response.
- measures — GSAS, SOGS, BBGS, last-30-day gambling, gambling involvement, CUDIT-R, depression, anhedonia and SPSRQ reward sensitivity where collected. Supply instrument/version, assessment date, scored totals or items needed to score, missingness and scoring key.
- conduct — coded blinding checks, adverse-event and deviation records where collected. Distinguish confirmed none, unassessed and unavailable.

The [manufacturer's format guide](https://supportne.freshdesk.com/support/solutions/articles/35000294937-nic-data-formats) describes recording formats. An EEG waveform or protocol file alone cannot verify output.
