# BlueSky · Final blinded review

**PI handoff · December 13, 2026 · Frozen data through December 11**

**Proceed with the registered behavioral comparisons once the authorized roster arrives. Keep EEG comparisons exploratory. Pause further peak searches and preprocessing changes.** Resolve the mapping, obtain independent artifact ratings and collect the existing operator records. None of the current data establishes a treatment effect or device readiness.

## What we can already say

- **Behavior has the strongest coverage.** Bandit has 46 eligible dated visits across 21 recorded IDs after the disputed dates are held. Sixteen labels have multiple usable visits. SST has 88 eligible runs at 45 visits across 19 labels, including 17 with multiple visits. These counts can change with identity and date adjudication.
- **EEG captures the tasks.** Feedback theta rose by 0.73 dB and choice beta fell by 0.82 dB relative to each trial's own baseline. Blinded post minus pre averaged −0.23 and +0.03 dB respectively, both compatible with zero. A condition comparison asks whether those changes differed between the same person's assigned visits.
- **Only six of 14 EEG labels have multiple complete visits.** There are 22 pre/post visits, but eight labels have one, four have two and two have three. Under unchanged identities and distinct periods that leaves two to six possible people per pairwise comparison. The actual matches are unknown. No key was supplied, inferred or applied. The [coverage counts](support.csv) are separate from assignment.
- **Internal consistency is stronger than repeatability.** Median random split correlations were 0.80 and 0.78 within recordings. Across visits the baseline ICCs were −0.25 and +0.16 from only seven repeat IDs. Use these measures for exploratory group summaries. [Reliability report](RELIABILITY.md)
- **The F3 pattern deserves a specific engineering question.** Six of 234 readable pre/post files have nearly sevenfold, opposite-polarity F3. Two contribute to these Bandit results. Omitting them leaves the group direction and six repeat labels intact. The scalp pattern resembles an unequal shared component. The cheek and channel sums make an exact final eight-lead average an incomplete explanation. Keep originals. [Technical note](F3.md)

## Who needs to do what

1. **The PI and custodian** can agree who is authorized to see the original randomized roster and sign off on the coded visit decisions. Request the original person-period key or the documented letter and schedule, including schedule version and planned periods with no visits. Do not reverse-engineer assignment. [Private import instructions](IMPORT.md)
2. **Ryan** can confirm aliases, repeated dates, excluded attempts, spacing deviations and missing uploads. **Avi** can supply the run and interruption timeline, loaded protocol and build history and available delivery logs. **Jacob** can verify those records independently, clarify reference and export history with Neuroelectrics and complete the [Windows checklist](../lab_qa/JACOB_RELEASE.md). These inputs support different analyses. Missing delivery records do not force removal of otherwise usable randomized observations.
3. **Two independent blinded raters** should score the existing 28-entry native packet, which contains 24 distinct excerpts. Preserve their initial ratings and resolve disagreements separately. No human labels have been supplied. The two rating sheets and clip order remain unchanged.
4. **The measures custodian** can supply harmonized baseline GSAS and CUDIT-R scores, verified task timing and separate baseline, immediate and hourly mood totals. The 180 complete task-end assessments out of 188 are useful for descriptive work only until timing and assignments are confirmed.

The restricted local folder audit_private/final_review contains handoff.html, visits_review.csv, case_map.csv and source_evidence.csv. Start with the 18 priority dates. They cover 75 of 115 priority-one cases. Three extra folders account for five missing-run issues. Three identity decisions and a bulk request covering the other 32 execution records account for the rest. All 367 distinct referenced files matched the recorded hashes. The full 843-case register remains available. Keep the internal F3_dates.html and affected_evidence.csv private. F3_for_review.html is an aggregate standalone draft for review before any external contact. No messages were sent.

## What is ready

- [Study workflow](study.py) and [analysis plan](ANALYSIS_PLAN.md) cover the two planned Bandit comparisons for both previous outcomes, two SST contrasts and specificity checks, PA and NA trajectories, clinical terms and paired EEG comparisons. Individual plots, counts and models stay private. Missing evidence and sensitivity subsets are explicit.
- The assignment and alias workflow was exercised with a fully invented 50-date return. It included repeated attempts, a fragment, an interrupted index and missing outcomes. It reproduced the 56-file, 22-pair, 14-label EEG structure. Simulated model fits exercise the software. Some are singular and some EEG adjustments are deliberately withheld for limited support. There is no evidence of treatment efficacy in these tests. Secondary learning interpretation remains on hold.
- [Lab QA](../lab_qa/JACOB_RELEASE.md) passed [Windows CI](https://github.com/DVS-Lab/tacs3-bluesky/actions/runs/49166779816). All eight historical checks reproduced their earlier metrics and decisions. Four passed active behavior, two required review and two were missing expected behavior. All eight were incomplete with delivery unevaluated. Verify the actual lab machines with the students before rollout.
- [Scientific ledger](ledger.csv) preserves the earlier 1,760 rows byte for byte and adds 38 aggregate entries. Use result, input and code together to distinguish repeated historical diagnostic names. The prior [blinded audit](../followup/results/README.md) remains unchanged.

## Reproduce without opening the key

From the repository root use Python 3.11, the [audit requirements](../december_audit/requirements.txt) and Rscript with lme4. Synthetic model testing runs without the study files. The remaining scientific scripts read the existing December and follow-up private derivatives and require the reviewed Git history and source files. They do not run acquisition software. Routine lab QA has its own much smaller environment.

```sh
python -m pytest -q analysis/final_review/test_study.py
python analysis/final_review/study.py synthetic
python analysis/final_review/study.py blinded
python analysis/final_review/trial_scores.py
python analysis/final_review/reliability.py
python analysis/final_review/f3.py
python analysis/final_review/spatial_report.py
python analysis/final_review/handoff.py
python analysis/final_review/qa_history.py
python analysis/final_review/publish.py
```

The study command defaults to blinded and creates a new neutral package each time. The synthetic mode creates its own dated, labeled test results. Other review scripts regenerate only the new final-review derivatives, with QA runs kept in a separate cumulative index. Use the [import guide](IMPORT.md) for the separate restricted check and release steps. Only include reviewed aggregate products in any future commit.
