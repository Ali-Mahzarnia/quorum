

## Analysis

Models are trained on GSE78220 and scored on the pre-treatment patients of GSE91061. Cross-validation: nested, outer 5 folds repeated 5 times, inner 5, seed 78220. Each null reran the whole nested pipeline on 500 draws, so a p value cannot be smaller than 0.0020. The intervals come from resampling patients and leave out the variation of the fitting itself, so the true uncertainty is wider.

Headline: elastic net, batch mode none, primary, small RNA filter on. Verdict: not supported. This is the expected and correct result for this analysis: the pre-registered expectation below predicted it.

### The pre-registered expectation

Recorded in docs/decisions.md in commit 34199c7, before any model was fitted: GSE78220 shows no differential expression at FDR 0.05, so any in-cohort AUC meaningfully above 0.5 is expected to reflect noise. Meaningfully above means above the 95th percentile of both nulls.

- elastic net, small RNA filter on: AUC 0.43; 95th percentiles label permutation 0.72, random gene sets 0.63; does not clear both
- xgboost, small RNA filter on: AUC 0.55; 95th percentiles label permutation 0.71, random gene sets 0.70; does not clear both
- single gene, small RNA filter on: AUC 0.53; 95th percentiles label permutation 0.71, random gene sets 0.67; does not clear both
- elastic net, small RNA filter off: AUC 0.44; 95th percentiles label permutation 0.72, random gene sets 0.63; does not clear both

The expectation held: no in-cohort AUC cleared both nulls.



### elastic net, primary labels

In-cohort AUC in GSE78220: 0.43 (95% CI 0.29 to 0.58). The 5 repeats of the outer cross-validation gave 0.42, 0.38, 0.52, 0.40, 0.44, a range of 0.38 to 0.52 and a standard deviation of 0.05.

| Null | Draws | Median | 95th percentile | p value | In-cohort AUC above the 95th percentile |
| --- | --- | --- | --- | --- | --- |
| label permutation | 500 | 0.45 | 0.72 | 0.623 | no |
| random gene sets | 500 | 0.45 | 0.63 | 0.659 | no |

Transfer to GSE91061, trained on all of GSE78220:

| Batch mode | Transfer AUC | Patients (responders) | Verdict | Note |
| --- | --- | --- | --- | --- |
| none | 0.49 (95% CI 0.27 to 0.70) | 33 (10) | not supported | no adjustment between the cohorts |
| rank | 0.50 (95% CI 0.50 to 0.50) | 33 (10) | not supported | each sample replaced by its own gene ranks, using no other sample |
| combat | 0.50 (95% CI 0.28 to 0.72) | 33 (10) | not supported | ComBat uses the expression of the test cohort to estimate the adjustment, so its estimate is optimistic relative to deployment, where a sample arrives alone. |


- none: The lower bound of the transfer AUC interval is 0.27, not above 0.5. The in-cohort AUC 0.43 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.43 is not above the 95th percentile of the random gene sets null, 0.63.

- rank: The lower bound of the transfer AUC interval is 0.50, not above 0.5. The in-cohort AUC 0.43 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.43 is not above the 95th percentile of the random gene sets null, 0.63. The model gave every patient the same score, having kept no gene, so this AUC is 0.5 by construction and says nothing about the model.

- combat: The lower bound of the transfer AUC interval is 0.28, not above 0.5. The in-cohort AUC 0.43 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.43 is not above the 95th percentile of the random gene sets null, 0.63.



### single gene, primary labels

In-cohort AUC in GSE78220: 0.53 (95% CI 0.38 to 0.67). The 5 repeats of the outer cross-validation gave 0.50, 0.49, 0.64, 0.43, 0.57, a range of 0.43 to 0.64 and a standard deviation of 0.07.

| Null | Draws | Median | 95th percentile | p value | In-cohort AUC above the 95th percentile |
| --- | --- | --- | --- | --- | --- |
| label permutation | 500 | 0.49 | 0.71 | 0.351 | no |
| random gene sets | 500 | 0.42 | 0.67 | 0.273 | no |

Transfer to GSE91061, trained on all of GSE78220:

| Batch mode | Transfer AUC | Patients (responders) | Verdict | Note |
| --- | --- | --- | --- | --- |
| none | 0.43 (95% CI 0.22 to 0.65) | 33 (10) | not supported | no adjustment between the cohorts |
| rank | 0.41 (95% CI 0.20 to 0.63) | 33 (10) | not supported | each sample replaced by its own gene ranks, using no other sample |
| combat | 0.43 (95% CI 0.22 to 0.65) | 33 (10) | not supported | ComBat uses the expression of the test cohort to estimate the adjustment, so its estimate is optimistic relative to deployment, where a sample arrives alone. |


- none: The lower bound of the transfer AUC interval is 0.22, not above 0.5. The in-cohort AUC 0.53 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.53 is not above the 95th percentile of the random gene sets null, 0.67.

- rank: The lower bound of the transfer AUC interval is 0.20, not above 0.5. The in-cohort AUC 0.53 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.53 is not above the 95th percentile of the random gene sets null, 0.67.

- combat: The lower bound of the transfer AUC interval is 0.22, not above 0.5. The in-cohort AUC 0.53 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.53 is not above the 95th percentile of the random gene sets null, 0.67.



### xgboost, primary labels

In-cohort AUC in GSE78220: 0.55 (95% CI 0.43 to 0.69). The 5 repeats of the outer cross-validation gave 0.49, 0.57, 0.57, 0.61, 0.54, a range of 0.49 to 0.61 and a standard deviation of 0.04.

| Null | Draws | Median | 95th percentile | p value | In-cohort AUC above the 95th percentile |
| --- | --- | --- | --- | --- | --- |
| label permutation | 500 | 0.48 | 0.71 | 0.311 | no |
| random gene sets | 500 | 0.47 | 0.70 | 0.265 | no |

Transfer to GSE91061, trained on all of GSE78220:

| Batch mode | Transfer AUC | Patients (responders) | Verdict | Note |
| --- | --- | --- | --- | --- |
| none | 0.49 (95% CI 0.28 to 0.69) | 33 (10) | not supported | no adjustment between the cohorts |
| rank | 0.57 (95% CI 0.35 to 0.79) | 33 (10) | not supported | each sample replaced by its own gene ranks, using no other sample |
| combat | 0.49 (95% CI 0.29 to 0.71) | 33 (10) | not supported | ComBat uses the expression of the test cohort to estimate the adjustment, so its estimate is optimistic relative to deployment, where a sample arrives alone. |


- none: The lower bound of the transfer AUC interval is 0.28, not above 0.5. The in-cohort AUC 0.55 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.55 is not above the 95th percentile of the random gene sets null, 0.70.

- rank: The lower bound of the transfer AUC interval is 0.35, not above 0.5. The in-cohort AUC 0.55 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.55 is not above the 95th percentile of the random gene sets null, 0.70.

- combat: The lower bound of the transfer AUC interval is 0.29, not above 0.5. The in-cohort AUC 0.55 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.55 is not above the 95th percentile of the random gene sets null, 0.70.



### elastic net, stable disease as non-responder labels

In-cohort AUC in GSE78220: 0.43 (95% CI 0.29 to 0.58). The 5 repeats of the outer cross-validation gave 0.42, 0.38, 0.52, 0.40, 0.44, a range of 0.38 to 0.52 and a standard deviation of 0.05.

| Null | Draws | Median | 95th percentile | p value | In-cohort AUC above the 95th percentile |
| --- | --- | --- | --- | --- | --- |
| label permutation | 500 | 0.45 | 0.72 | 0.623 | no |
| random gene sets | 500 | 0.45 | 0.63 | 0.659 | no |

Transfer to GSE91061, trained on all of GSE78220:

| Batch mode | Transfer AUC | Patients (responders) | Verdict | Note |
| --- | --- | --- | --- | --- |
| none | 0.50 (95% CI 0.30 to 0.71) | 49 (10) | not supported | no adjustment between the cohorts |
| rank | 0.50 (95% CI 0.50 to 0.50) | 49 (10) | not supported | each sample replaced by its own gene ranks, using no other sample |
| combat | 0.51 (95% CI 0.30 to 0.73) | 49 (10) | not supported | ComBat uses the expression of the test cohort to estimate the adjustment, so its estimate is optimistic relative to deployment, where a sample arrives alone. |


- none: The lower bound of the transfer AUC interval is 0.30, not above 0.5. The in-cohort AUC 0.43 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.43 is not above the 95th percentile of the random gene sets null, 0.63.

- rank: The lower bound of the transfer AUC interval is 0.50, not above 0.5. The in-cohort AUC 0.43 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.43 is not above the 95th percentile of the random gene sets null, 0.63. The model gave every patient the same score, having kept no gene, so this AUC is 0.5 by construction and says nothing about the model.

- combat: The lower bound of the transfer AUC interval is 0.30, not above 0.5. The in-cohort AUC 0.43 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.43 is not above the 95th percentile of the random gene sets null, 0.63.



### single gene, stable disease as non-responder labels

In-cohort AUC in GSE78220: 0.53 (95% CI 0.38 to 0.67). The 5 repeats of the outer cross-validation gave 0.50, 0.49, 0.64, 0.43, 0.57, a range of 0.43 to 0.64 and a standard deviation of 0.07.

| Null | Draws | Median | 95th percentile | p value | In-cohort AUC above the 95th percentile |
| --- | --- | --- | --- | --- | --- |
| label permutation | 500 | 0.49 | 0.71 | 0.351 | no |
| random gene sets | 500 | 0.42 | 0.67 | 0.273 | no |

Transfer to GSE91061, trained on all of GSE78220:

| Batch mode | Transfer AUC | Patients (responders) | Verdict | Note |
| --- | --- | --- | --- | --- |
| none | 0.44 (95% CI 0.22 to 0.67) | 49 (10) | not supported | no adjustment between the cohorts |
| rank | 0.44 (95% CI 0.23 to 0.66) | 49 (10) | not supported | each sample replaced by its own gene ranks, using no other sample |
| combat | 0.44 (95% CI 0.22 to 0.67) | 49 (10) | not supported | ComBat uses the expression of the test cohort to estimate the adjustment, so its estimate is optimistic relative to deployment, where a sample arrives alone. |


- none: The lower bound of the transfer AUC interval is 0.22, not above 0.5. The in-cohort AUC 0.53 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.53 is not above the 95th percentile of the random gene sets null, 0.67.

- rank: The lower bound of the transfer AUC interval is 0.23, not above 0.5. The in-cohort AUC 0.53 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.53 is not above the 95th percentile of the random gene sets null, 0.67.

- combat: The lower bound of the transfer AUC interval is 0.22, not above 0.5. The in-cohort AUC 0.53 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.53 is not above the 95th percentile of the random gene sets null, 0.67.



### xgboost, stable disease as non-responder labels

In-cohort AUC in GSE78220: 0.55 (95% CI 0.43 to 0.69). The 5 repeats of the outer cross-validation gave 0.49, 0.57, 0.57, 0.61, 0.54, a range of 0.49 to 0.61 and a standard deviation of 0.04.

| Null | Draws | Median | 95th percentile | p value | In-cohort AUC above the 95th percentile |
| --- | --- | --- | --- | --- | --- |
| label permutation | 500 | 0.48 | 0.71 | 0.311 | no |
| random gene sets | 500 | 0.47 | 0.70 | 0.265 | no |

Transfer to GSE91061, trained on all of GSE78220:

| Batch mode | Transfer AUC | Patients (responders) | Verdict | Note |
| --- | --- | --- | --- | --- |
| none | 0.47 (95% CI 0.29 to 0.65) | 49 (10) | not supported | no adjustment between the cohorts |
| rank | 0.56 (95% CI 0.35 to 0.77) | 49 (10) | not supported | each sample replaced by its own gene ranks, using no other sample |
| combat | 0.44 (95% CI 0.26 to 0.64) | 49 (10) | not supported | ComBat uses the expression of the test cohort to estimate the adjustment, so its estimate is optimistic relative to deployment, where a sample arrives alone. |


- none: The lower bound of the transfer AUC interval is 0.29, not above 0.5. The in-cohort AUC 0.55 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.55 is not above the 95th percentile of the random gene sets null, 0.70.

- rank: The lower bound of the transfer AUC interval is 0.35, not above 0.5. The in-cohort AUC 0.55 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.55 is not above the 95th percentile of the random gene sets null, 0.70.

- combat: The lower bound of the transfer AUC interval is 0.26, not above 0.5. The in-cohort AUC 0.55 is not above the 95th percentile of the label permutation null, 0.71. The in-cohort AUC 0.55 is not above the 95th percentile of the random gene sets null, 0.70.



### elastic net, primary labels, small RNA filter off

In-cohort AUC in GSE78220: 0.44 (95% CI 0.30 to 0.58). The 5 repeats of the outer cross-validation gave 0.40, 0.38, 0.52, 0.40, 0.49, a range of 0.38 to 0.52 and a standard deviation of 0.06.

| Null | Draws | Median | 95th percentile | p value | In-cohort AUC above the 95th percentile |
| --- | --- | --- | --- | --- | --- |
| label permutation | 500 | 0.45 | 0.72 | 0.589 | no |
| random gene sets | 500 | 0.44 | 0.63 | 0.545 | no |

Transfer to GSE91061, trained on all of GSE78220:

| Batch mode | Transfer AUC | Patients (responders) | Verdict | Note |
| --- | --- | --- | --- | --- |
| none | 0.50 (95% CI 0.50 to 0.50) | 33 (10) | not supported | no adjustment between the cohorts |
| rank | 0.50 (95% CI 0.50 to 0.50) | 33 (10) | not supported | each sample replaced by its own gene ranks, using no other sample |
| combat | 0.50 (95% CI 0.50 to 0.50) | 33 (10) | not supported | ComBat uses the expression of the test cohort to estimate the adjustment, so its estimate is optimistic relative to deployment, where a sample arrives alone. |


- none: The lower bound of the transfer AUC interval is 0.50, not above 0.5. The in-cohort AUC 0.44 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.44 is not above the 95th percentile of the random gene sets null, 0.63. The model gave every patient the same score, having kept no gene, so this AUC is 0.5 by construction and says nothing about the model.

- rank: The lower bound of the transfer AUC interval is 0.50, not above 0.5. The in-cohort AUC 0.44 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.44 is not above the 95th percentile of the random gene sets null, 0.63. The model gave every patient the same score, having kept no gene, so this AUC is 0.5 by construction and says nothing about the model.

- combat: The lower bound of the transfer AUC interval is 0.50, not above 0.5. The in-cohort AUC 0.44 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.44 is not above the 95th percentile of the random gene sets null, 0.63. The model gave every patient the same score, having kept no gene, so this AUC is 0.5 by construction and says nothing about the model.



### elastic net, stable disease as non-responder labels, small RNA filter off

In-cohort AUC in GSE78220: 0.44 (95% CI 0.30 to 0.58). The 5 repeats of the outer cross-validation gave 0.40, 0.38, 0.52, 0.40, 0.49, a range of 0.38 to 0.52 and a standard deviation of 0.06.

| Null | Draws | Median | 95th percentile | p value | In-cohort AUC above the 95th percentile |
| --- | --- | --- | --- | --- | --- |
| label permutation | 500 | 0.45 | 0.72 | 0.589 | no |
| random gene sets | 500 | 0.44 | 0.63 | 0.545 | no |

Transfer to GSE91061, trained on all of GSE78220:

| Batch mode | Transfer AUC | Patients (responders) | Verdict | Note |
| --- | --- | --- | --- | --- |
| none | 0.50 (95% CI 0.50 to 0.50) | 49 (10) | not supported | no adjustment between the cohorts |
| rank | 0.50 (95% CI 0.50 to 0.50) | 49 (10) | not supported | each sample replaced by its own gene ranks, using no other sample |
| combat | 0.50 (95% CI 0.50 to 0.50) | 49 (10) | not supported | ComBat uses the expression of the test cohort to estimate the adjustment, so its estimate is optimistic relative to deployment, where a sample arrives alone. |


- none: The lower bound of the transfer AUC interval is 0.50, not above 0.5. The in-cohort AUC 0.44 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.44 is not above the 95th percentile of the random gene sets null, 0.63. The model gave every patient the same score, having kept no gene, so this AUC is 0.5 by construction and says nothing about the model.

- rank: The lower bound of the transfer AUC interval is 0.50, not above 0.5. The in-cohort AUC 0.44 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.44 is not above the 95th percentile of the random gene sets null, 0.63. The model gave every patient the same score, having kept no gene, so this AUC is 0.5 by construction and says nothing about the model.

- combat: The lower bound of the transfer AUC interval is 0.50, not above 0.5. The in-cohort AUC 0.44 is not above the 95th percentile of the label permutation null, 0.72. The in-cohort AUC 0.44 is not above the 95th percentile of the random gene sets null, 0.63. The model gave every patient the same score, having kept no gene, so this AUC is 0.5 by construction and says nothing about the model.


