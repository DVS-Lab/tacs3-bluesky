# One private return for both studies

Use this with the [analysis plan](ANALYSIS_PLAN.md). The coordinator or authorized analyst handles the return. Students continue to use the existing blinded QA guides. Keep all real forms, source logs, approvals and linked plots in approved restricted storage. A Git ignore rule only reduces the risk of accidental staging.

## What changed after independent review

The previous local builder correctly protects existing forms, freezes the 50 dated keys and checks the 22 complete EEG pairs against their component recordings. Its validator checks basic uniqueness, period order and letter consistency. It can read partial returns. The previous release test nevertheless requires every paired date to be an index. That would block a properly documented repeat, and it does not check the rest of the randomized roster. Its optional switch trusts the repository sequence table without a dated schedule version. Its outputs cover EEG only. The original package, forms, tests, review packet and December snapshot remain unchanged.

The study importer uses the **same neutral keys**, a versioned decision per attempt and a separate original randomized roster. It has no fallback to the repository letter convention. No signal, frequency, protocol, file timestamp or device log can supply an assignment. A recorded visit number is distinct from the original period. Absent planned periods remain in the denominator. Settings and device evidence stay separate even if they agree.

## Collect the minimum once

1. Ask the **custodian** for the full coded randomized roster and original assignment period for each person, including people with no observed visits. Accept explicit arms or the original letter with the applicable versioned schedule. Obtain authorization for the designated analyst. Do not put the key into the lab QA checkout, a Git issue or chat.
2. Ask **Ryan** for exact coded aliases, dates and the documented disposition of each attempt. **Avi** supplies interruption and attempt evidence. The cohort reviewer records the decision and reason before examining results by arm. Keep the attempt source and decision history separate from the outcomes. Same suffix, shared timing or a likely restart is insufficient evidence.
3. **Avi and Jacob** can supply verified execution evidence independently. Delay of those records does not block the intended-assignment analysis. The measures custodian can separately supply baseline severity totals, task timing and post-session mood. Leave unavailable optional files header-only.

## Formats

Run from the repository root in the scientific environment.

```sh
python analysis/final_review/study.py blinded
```

This verifies the old neutral worksheet, frozen source hashes, trial adjacency, run estimates and EEG pairs. It creates a new dated folder under audit_private/final_review/neutral. Keep it untouched. Copy it into a new restricted revision under audit_private/final_review/returns. Preserve scope.json and all CSV headers. Keep the original submissions separately. Import IDs as text with prefixes and leading zeros intact. Use ISO local dates and coded source references. The templates are machine-readable CSV files.

- **visits.csv** accepts the original worksheet columns. Preserve recorded_id, recorded_visit and collection_date. Add study_id and allocation_visit from the original records, disposition and source_ref. Leave sequence_letter and assigned_condition blank unless the custodian provided them. They are cross-checks only. A partial return can contain only reviewed rows or blank or pending rows. For release give each date a disposition. Use index for the selected attempt, repeat or fragment for non-index records, interrupted for an abandoned attempt and out_of_scope for a documented exclusion. A usable interrupted index remains index with interrupted set to yes in decisions.csv. An out-of-scope row needs a source and decision but no allocated period, letter or condition.
- **decisions.csv** uses the same three recorded keys plus attempt, interrupted (yes, no or unknown), reason, reviewer and cohort_version. Use a distinct attempt token within a person-period. A revised date choice replaces the earlier index only in a new approved revision. A completely unusable period can have zero indices. No reason to certify an invalid visit as an index. Keep unresolved dates pending. The program will not merge two competing exports or infer a file-specific identity. A correction inside a dated visit or a date outside the frozen 50 requires a separate versioned source reconstruction before use.
- **allocation.csv** follows the original allocation contract. Use a stable allocation_id for the randomized person, participant for the canonical study_id, randomization_date, sequence, visit (original period 1, 2 or 3), intended_arm, key_version, source and custodian. Supply one row per planned period. Include each arm once per person. If the original source gives explicit theta, beta and sham without letters, leave sequence empty. Otherwise fill **schedule.csv** from the custodian with key_version, sequence, visit, intended_arm and source for every used letter and all its periods. A letter requires this schedule. Mixed schedules, unadjudicated departures or inconsistent records block release. Reconcile with the custodian first. Never silently harmonize different schedules.
- **aliases.csv** maps alias to canonical participant with evidence whenever recorded_id differs from study_id. The study import accepts only confirmed global mappings, so leave source_file empty. No chains, conflicting targets or reuse of a canonical person as an alias. The older enrollment and conduct records remain a separate administrative source. Reconcile consent and authorized use there before approving the cohort. Do not include private clinical notes.
- **acquisition.csv** uses the recorded visit triple, task (bandit or sst), run and selected attempt. Preserve the operator, system, leads, montage, reference and original hash or log fields. Mark verified_delivery yes only for independently verified completion **as assigned**. This requires a named coded reviewer, execution log, current trace, actual timestamps, both SHA-256 values, source and no interruption. The sensitivity requires all four distinct active slots and an uninterrupted index. Other states stay outside this subset. The importer checks documentary fields, not the truth of the underlying traces. **run_clock.csv** supplies run-end elapsed stimulation minutes from a verified clock, once per recorded slot.
- **measures.csv** uses the canonical ID in participant. Use instrument GSAS or CUDIT-R and item_or_total baseline_total for a single adjudicated total per instrument, plus version, recall window, date, scoring rule and source. Preserve other measures separately from modeled totals. Do not pool incongruent versions. **mood.csv** uses recorded IDs and sessions, timepoint pre, immediate, h1, h2, h3 or h4 and item pa or na. Use the validated five-item total per valence in rating, with scale version, source, planned and actual minutes as available. For a documented omission use missing_reason instead of a numeric value. Harmonize other versions before use. Existing active-task ratings remain separate.

## Release and audit trail

Only an analyst authorized to see returned records should run check or authorized. Work in a fresh folder per version. The shell example uses placeholders for local versions.

```sh
python analysis/final_review/study.py check --folder "$RETURN" --cohort "$COHORT" --key-version "$KEY_VERSION"
```

Check prints counts and a digest, never the arm labels. An absent roster or unresolved dates, missing planned cells, missing arms and unmatched attempts prevent release. Reconcile the counts with an independent roster, including never-observed periods. If an exclusion, alias, alternate date or repeat is corrected, preserve the preceding return, increment cohort_version, document the previous and new status and evidence, repeat the check and obtain approval of the new digest.

After actual authorization, keep an approval.json alongside the returned files. It must contain state equal to approved, mode equal to authorized, the exact digest, integer roster_size and index_dates confirmed by the reviewer, and nonempty coded analyst, approved_by, authorization_ref, cohort_change_log and roster_source. The digest covers code, scoped source hashes, versions and returned CSVs. This is a change detector. It cannot authenticate a signer or grant authority. Maintain the independent authorization record and access controls outside the program.

```sh
python analysis/final_review/study.py authorized --folder "$RETURN" --cohort "$COHORT" --key-version "$KEY_VERSION"
```

Use only a new private authorized run with COMPLETE.json and matching hashes. Inspect flow.csv, attempts.csv, bandit.csv, sst.csv, eeg.csv, task_mood.csv and post_mood.csv before interpreting estimates. Inspect coverage.csv for each pair, matched_scores.csv for individual differences and contrasts.csv for intervals. by_arm.csv uses all available outcomes per arm. Its denominators can differ from the matched graphs. Read models.csv and fit.log for unsupported or singular fits. The two plot series separate assigned and verified_only. Device settings are in device.csv and the independent return in delivery.csv. Unavailable models or empty subsets provide no evidence for an effect. Keep all these files private.
