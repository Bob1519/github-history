# Judge spot-check (Checkpoint 6, Technology Assumption 4)

Scope: every per-item label the gpt-4o-mini judge produced for the four committed CP5 flask runs
(`tests/test_output/cp5/flask/*_eval.json`). Each label was checked by reading the summary it judged
(`*_run?.md`) against the ground truth (`tests/test_ground_truth/flask_303_310_ground_truth.md`).
Reviewer: an audit independent of the judge model, carried out with Claude and reviewed by the team.

## Item labels

| Run | Ground-truth labels (covered / missed) | Agree | Claim labels (match / no match) | Agree |
|---|---|---|---|---|
| A_cp3_baseline_run1 | 9 (0 / 9) | 9/9 | 10 (0 / 10) | 10/10 |
| A_cp3_baseline_run2 | 9 (0 / 9) | 9/9 | 6 (0 / 6) | 6/6 |
| B_cp4_retrieval_run1 | 9 (4 / 5) | 9/9 * | 9 (4 / 5) | 9/9 |
| B_cp4_retrieval_run2 | 10 (5 / 5) | 10/10 | 10 (5 / 5) | 10/10 |
| **Total** | **37** | **37/37** | **35** | **35/35** |

\* B run 1 marks "per-request max_content_length + MAX_FORM_MEMORY_SIZE/MAX_FORM_PARTS" as covered although the
summary only mentions the two new configs; "partially covered" would be more precise. Counted as agreement.

Result: all 72 item labels agree with the audit (1 borderline). The judge is reliable at labelling.

## Where the judge is not reliable

1. **Its own arithmetic.** B run 1 lists 4 covered milestones and 9 claims but its `counts` say 5 and 10, and it
   reports recall 0.5 (neither 4/9 nor 5/9). B run 2 lists 5 of 10 milestones covered but reports recall 0.25
   and F1 0.333; recomputed from its own labels the F1 is 0.5. This is why all metrics are recomputed in code
   (`src/evaluation/rescore.py`), and the reported F1 values come from the labels only.
2. **A changing denominator.** In B run 2 the judge split the ground-truth paragraph about request limits
   into two milestones (10 instead of 9), so recall is computed over a different total than in the other
   runs. Fix for future runs: number the milestones in the ground-truth file and require one label per number.
3. **Generic sentences counted as claims.** A run 1 ("Each update ... contributes to a more robust and
   maintainable codebase") and A run 2 ("Overall, the recent commits ... illustrate a robust and proactive
   approach") count conclusion sentences as claims, which lowers precision for vague summaries. This
   penalises the baseline slightly more than the CP4 configuration, and does not change any ranking.

## Citation check (not done by the judge)

All 30 commit SHAs cited in the four summaries exist and lie inside the 3.0.3 -> 3.1.0 range. The dates
stated for the CP4 run-1 citations match `git log`, except 4995a77 (cited as November 11, authored
November 10, 2024). No fabricated commits were found.
