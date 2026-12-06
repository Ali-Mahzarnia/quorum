# Pathway over-representation

Hypergeometric test against Reactome pathways with 10 to 500 genes among those measured and tested in that comparison. Significant genes of each direction are tested separately; a comparison with none is not tested, and no looser cut is substituted. Each hit carries the outcome of each tissue check below, and the combined conclusion comes first.

## Combined tissue conclusion

None of the GSE91061 enrichment results survives both tissue tests. Of the 12 results (5 distinct pathways, counted once per comparison), 9 are lost without the flagged biopsies and kept without as many others in at least one test, which is tissue composition, and 3 more are lost without the flagged biopsies but also lost without as many others, so that test cannot tell them from losing patients.

A result survives only if removing the flagged biopsies kept it in every test. No test was run for any other tissue, so surviving here would still not show a hit is about response.

## Redundancy and the testing burden

Reactome pathways nest inside and overlap one another. Each eligible pathway counts as its own test in the adjustment, although many ask nearly the same question, and a real hit tends to arrive with its near copies, which are not separate findings. A near copy shares at least 50% of the two pathways' combined genes.

| Cohort | Analysis | Expression filter | Background genes | Pathways eligible | With a near copy | Median pathways per gene |
|---|---|---|---|---|---|---|
| GSE78220 | primary | FPKM above 1 in at least 50% of patients | 12582 | 1521 | 1107 (73%) | 5 |
| GSE91061 | primary | counts total at least 10 | 19280 | 1712 | 1180 (69%) | 4 |
| GSE91061 | stable disease as non-responder | counts total at least 10 | 17942 | 1689 | 1168 (69%) | 4 |
| GSE91061 | primary | at least 10 reads in at least 10 patients | 16588 | 1654 | 1147 (69%) | 5 |
| GSE91061 | stable disease as non-responder | at least 10 reads in at least 10 patients | 17226 | 1670 | 1151 (69%) | 4 |

## GSE78220, primary, FPKM above 1 in at least 50% of patients, higher in responders

No gene is significant, so no pathway was tested.

## GSE78220, primary, FPKM above 1 in at least 50% of patients, higher in non-responders

No gene is significant, so no pathway was tested.

## GSE91061, primary, counts total at least 10, higher in responders

22 significant genes; 1712 pathways tested; none has adjusted p < 0.05.

## GSE91061, primary, counts total at least 10, higher in non-responders

34 significant genes; 1712 pathways tested; 2 pass, 2 listed.

| Pathway | Identifier | Measured genes | Significant | Expected | Adjusted p | Epidermis check | Liver check | Significant genes in it |
|---|---|---|---|---|---|---|---|---|
| Formation of the cornified envelope | R-HSA-6809371 | 97 | 7 | 0.2 | 5.4e-07 | epidermis composition: lost without the flagged biopsies, kept without as many others | survives removing the flagged liver biopsies | CASP14 KRT14 KRT17 KRT6B PKP1 PRSS8 SPRR2D |
| Keratinization | R-HSA-6805567 | 109 | 7 | 0.2 | 6.2e-07 | epidermis composition: lost without the flagged biopsies, kept without as many others | survives removing the flagged liver biopsies | CASP14 KRT14 KRT17 KRT6B PKP1 PRSS8 SPRR2D |

## GSE91061, stable disease as non-responder, counts total at least 10, higher in responders

64 significant genes; 1689 pathways tested; none has adjusted p < 0.05.

## GSE91061, stable disease as non-responder, counts total at least 10, higher in non-responders

157 significant genes; 1689 pathways tested; 4 pass, 4 listed.

| Pathway | Identifier | Measured genes | Significant | Expected | Adjusted p | Epidermis check | Liver check | Significant genes in it |
|---|---|---|---|---|---|---|---|---|
| Formation of the cornified envelope | R-HSA-6809371 | 86 | 20 | 0.8 | 2.4e-20 | epidermis composition: lost without the flagged biopsies, kept without as many others | survives removing the flagged liver biopsies | CASP14 CDSN EVPL IVL KLK13 KLK8 KRT1 KRT14 KRT15 KRT16 KRT17 KRT5 KRT6B KRT80 LCE1B LCE1C PKP3 PRSS8 SPRR2D SPRR2G |
| Keratinization | R-HSA-6805567 | 87 | 20 | 0.8 | 2.4e-20 | epidermis composition: lost without the flagged biopsies, kept without as many others | survives removing the flagged liver biopsies | CASP14 CDSN EVPL IVL KLK13 KLK8 KRT1 KRT14 KRT15 KRT16 KRT17 KRT5 KRT6B KRT80 LCE1B LCE1C PKP3 PRSS8 SPRR2D SPRR2G |
| Regulation of Insulin-like Growth Factor (IGF) transport and uptake by Insulin-like Growth Factor Binding Proteins (IGFBPs) | R-HSA-381426 | 110 | 7 | 1.0 | 0.029 | survives removing the flagged epidermis biopsies | unclear: also lost when as many other biopsies are removed | AHSG ALB FGA FGG ITIH2 KLK13 KNG1 |
| Type I hemidesmosome assembly | R-HSA-446107 | 11 | 3 | 0.1 | 0.043 | unclear: also lost when as many other biopsies are removed | unclear: also lost when as many other biopsies are removed | COL17A1 KRT14 KRT5 |

## GSE91061, primary, at least 10 reads in at least 10 patients, higher in responders

18 significant genes; 1654 pathways tested; none has adjusted p < 0.05.

## GSE91061, primary, at least 10 reads in at least 10 patients, higher in non-responders

19 significant genes; 1654 pathways tested; 2 pass, 2 listed.

| Pathway | Identifier | Measured genes | Significant | Expected | Adjusted p | Epidermis check | Liver check | Significant genes in it |
|---|---|---|---|---|---|---|---|---|
| Formation of the cornified envelope | R-HSA-6809371 | 43 | 4 | 0.0 | 0.00013 | epidermis composition: lost without the flagged biopsies, kept without as many others | unclear: also lost when as many other biopsies are removed | KRT14 KRT17 PKP1 PRSS8 |
| Keratinization | R-HSA-6805567 | 44 | 4 | 0.1 | 0.00013 | epidermis composition: lost without the flagged biopsies, kept without as many others | unclear: also lost when as many other biopsies are removed | KRT14 KRT17 PKP1 PRSS8 |

## GSE91061, stable disease as non-responder, at least 10 reads in at least 10 patients, higher in responders

53 significant genes; 1670 pathways tested; none has adjusted p < 0.05.

## GSE91061, stable disease as non-responder, at least 10 reads in at least 10 patients, higher in non-responders

109 significant genes; 1670 pathways tested; 4 pass, 4 listed.

| Pathway | Identifier | Measured genes | Significant | Expected | Adjusted p | Epidermis check | Liver check | Significant genes in it |
|---|---|---|---|---|---|---|---|---|
| Formation of the cornified envelope | R-HSA-6809371 | 56 | 14 | 0.4 | 3.6e-16 | epidermis composition: lost without the flagged biopsies, kept without as many others | survives removing the flagged liver biopsies | CASP14 CDSN EVPL KLK13 KRT1 KRT14 KRT15 KRT16 KRT17 KRT5 KRT80 PKP3 PRSS8 SPRR2D |
| Keratinization | R-HSA-6805567 | 57 | 14 | 0.4 | 3.6e-16 | epidermis composition: lost without the flagged biopsies, kept without as many others | survives removing the flagged liver biopsies | CASP14 CDSN EVPL KLK13 KRT1 KRT14 KRT15 KRT16 KRT17 KRT5 KRT80 PKP3 PRSS8 SPRR2D |
| Type I hemidesmosome assembly | R-HSA-446107 | 11 | 3 | 0.1 | 0.022 | epidermis composition: lost without the flagged biopsies, kept without as many others | unclear: also lost when as many other biopsies are removed | COL17A1 KRT14 KRT5 |
| Scavenging of heme from plasma | R-HSA-2168880 | 12 | 3 | 0.1 | 0.022 | survives removing the flagged epidermis biopsies | unclear: also lost when as many other biopsies are removed | ALB AMBP HPX |

## Epidermis check

Markers: KRT1, KRT2, KRT10, KRT14, LORICRIN, FLG (LORICRIN is LOR). A biopsy's score is the mean log2(FPKM + 1) of them, and it is flagged when the score exceeds the upper quartile by 1.5 interquartile ranges over all pre-treatment biopsies. The rule uses no labels, was written for skin before any marker value was read, and is used unchanged for every tissue. Every comparison with a pathway hit is refitted without its flagged biopsies, and again without an equal number of others, so that losing a hit can be told apart from losing patients. Held by flagged is the median, over the pathway's significant genes, of the part of each gene's total that the flagged biopsies account for.

### GSE91061, primary, counts total at least 10

5 of the 33 compared biopsies are flagged: Pt11, Pt103, Pt90, Pt47, Pt8. Of these 0 are responders and 5 non-responders; among all compared the numbers are 10 and 23. That split is not distinguishable from the rest (exact p = 0.29), which with so few patients says little either way.

Significant genes: 56 with everyone, 30 without the flagged biopsies, 76 without as many others of the same response (Pt85, Pt106, Pt29, Pt24, Pt84, those with the least marker expression).

| Pathway | Direction | Adjusted p | Held by flagged | Without flagged | Without others | Verdict |
|---|---|---|---|---|---|---|
| Formation of the cornified envelope | down | 5.4e-07 | 99% | 1 | 1.7e-09 | epidermis composition: lost without the flagged biopsies, kept without as many others |
| Keratinization | down | 6.2e-07 | 99% | 1 | 1.7e-09 | epidermis composition: lost without the flagged biopsies, kept without as many others |

2 of 2 pathway results here are epidermis composition: they come from which biopsies contain that tissue, and are not evidence about response. They stay listed above so the finding and its cause are both visible.

### GSE91061, stable disease as non-responder, counts total at least 10

9 of the 49 compared biopsies are flagged: Pt37, Pt89, Pt11, Pt103, Pt90, Pt36, Pt98, Pt47, Pt8. Of these 0 are responders and 9 non-responders; among all compared the numbers are 10 and 39. That split is not distinguishable from the rest (exact p = 0.17), which with so few patients says little either way.

Significant genes: 221 with everyone, 75 without the flagged biopsies, 280 without as many others of the same response (Pt10, Pt2, Pt85, Pt106, Pt29, Pt92, Pt24, Pt79, Pt82, those with the least marker expression).

| Pathway | Direction | Adjusted p | Held by flagged | Without flagged | Without others | Verdict |
|---|---|---|---|---|---|---|
| Formation of the cornified envelope | down | 2.4e-20 | 100% | 1 | 1.9e-52 | epidermis composition: lost without the flagged biopsies, kept without as many others |
| Keratinization | down | 2.4e-20 | 100% | 1 | 2e-51 | epidermis composition: lost without the flagged biopsies, kept without as many others |
| Regulation of Insulin-like Growth Factor (IGF) transport and uptake by Insulin-like Growth Factor Binding Proteins (IGFBPs) | down | 0.029 | 0% | 0.0042 | 1 | survives removing the flagged epidermis biopsies |
| Type I hemidesmosome assembly | down | 0.043 | 100% | 1 | 0.16 | unclear: also lost when as many other biopsies are removed |

2 of 4 pathway results here are epidermis composition: they come from which biopsies contain that tissue, and are not evidence about response. They stay listed above so the finding and its cause are both visible. Surviving this check only rules out the flagged biopsies as the source of a hit; it does not show that the hit is about response.

### GSE91061, primary, at least 10 reads in at least 10 patients

5 of the 33 compared biopsies are flagged: Pt11, Pt103, Pt90, Pt47, Pt8. Of these 0 are responders and 5 non-responders; among all compared the numbers are 10 and 23. That split is not distinguishable from the rest (exact p = 0.29), which with so few patients says little either way.

Significant genes: 37 with everyone, 26 without the flagged biopsies, 44 without as many others of the same response (Pt85, Pt106, Pt29, Pt24, Pt84, those with the least marker expression).

| Pathway | Direction | Adjusted p | Held by flagged | Without flagged | Without others | Verdict |
|---|---|---|---|---|---|---|
| Formation of the cornified envelope | down | 0.00013 | 95% | 1 | 8.3e-06 | epidermis composition: lost without the flagged biopsies, kept without as many others |
| Keratinization | down | 0.00013 | 95% | 1 | 8.3e-06 | epidermis composition: lost without the flagged biopsies, kept without as many others |

2 of 2 pathway results here are epidermis composition: they come from which biopsies contain that tissue, and are not evidence about response. They stay listed above so the finding and its cause are both visible.

### GSE91061, stable disease as non-responder, at least 10 reads in at least 10 patients

9 of the 49 compared biopsies are flagged: Pt37, Pt89, Pt11, Pt103, Pt90, Pt36, Pt98, Pt47, Pt8. Of these 0 are responders and 9 non-responders; among all compared the numbers are 10 and 39. That split is not distinguishable from the rest (exact p = 0.17), which with so few patients says little either way.

Significant genes: 162 with everyone, 65 without the flagged biopsies, 159 without as many others of the same response (Pt10, Pt2, Pt85, Pt106, Pt29, Pt92, Pt24, Pt79, Pt82, those with the least marker expression).

| Pathway | Direction | Adjusted p | Held by flagged | Without flagged | Without others | Verdict |
|---|---|---|---|---|---|---|
| Formation of the cornified envelope | down | 3.6e-16 | 99% | 1 | 3.5e-25 | epidermis composition: lost without the flagged biopsies, kept without as many others |
| Keratinization | down | 3.6e-16 | 99% | 1 | 3.5e-25 | epidermis composition: lost without the flagged biopsies, kept without as many others |
| Type I hemidesmosome assembly | down | 0.022 | 100% | 1 | 0.036 | epidermis composition: lost without the flagged biopsies, kept without as many others |
| Scavenging of heme from plasma | down | 0.022 | 0% | 0.0026 | 1 | survives removing the flagged epidermis biopsies |

3 of 4 pathway results here are epidermis composition: they come from which biopsies contain that tissue, and are not evidence about response. They stay listed above so the finding and its cause are both visible. Surviving this check only rules out the flagged biopsies as the source of a hit; it does not show that the hit is about response.

### GSE91061, epidermis markers: every pre-treatment biopsy

| Patient | Outcome | KRT1 FPKM | KRT2 FPKM | KRT10 FPKM | KRT14 FPKM | LORICRIN FPKM | FLG FPKM | Score | Flagged |
|---|---|---|---|---|---|---|---|---|---|
| Pt37 | stable disease | 2092.99 | 396.61 | 2483.70 | 1234.18 | 144.86 | 44.96 | 8.99 | yes |
| Pt89 | stable disease | 2659.06 | 29.99 | 3086.46 | 1524.60 | 79.18 | 44.88 | 8.39 | yes |
| Pt11 | non responder | 1321.18 | 25.50 | 1874.36 | 1285.43 | 43.08 | 44.82 | 7.88 | yes |
| Pt103 | non responder | 141.71 | 89.31 | 283.85 | 259.52 | 65.10 | 6.89 | 6.48 | yes |
| Pt76 | unknown | 17.05 | 0.08 | 44.43 | 21.68 | 1.24 | 0.56 | 2.68 | yes |
| Pt90 | non responder | 0.48 | 0.00 | 7.19 | 984.70 | 0.12 | 0.43 | 2.37 | yes |
| Pt36 | stable disease | 11.38 | 1.32 | 24.58 | 4.75 | 0.55 | 0.44 | 2.20 | yes |
| Pt98 | stable disease | 5.62 | 0.67 | 14.35 | 0.95 | 0.29 | 0.57 | 1.56 | yes |
| Pt47 | non responder | 3.33 | 0.41 | 15.15 | 0.42 | 0.42 | 1.05 | 1.45 | yes |
| Pt8 | non responder | 4.15 | 0.07 | 16.24 | 0.41 | 0.40 | 0.85 | 1.41 | yes |
| Pt3 | responder | 0.63 | 0.14 | 15.71 | 0.97 | 0.08 | 1.68 | 1.24 |  |
| Pt5 | non responder | 0.89 | 0.04 | 16.39 | 0.43 | 0.00 | 0.38 | 1.01 |  |
| Pt46 | non responder | 0.87 | 0.07 | 8.00 | 1.63 | 0.00 | 0.08 | 0.95 |  |
| Pt27 | non responder | 1.58 | 0.00 | 10.25 | 0.64 | 0.00 | 0.05 | 0.94 |  |
| Pt49 | responder | 0.52 | 0.11 | 12.83 | 0.37 | 0.02 | 0.26 | 0.89 |  |
| Pt9 | non responder | 0.00 | 0.06 | 11.59 | 0.03 | 0.00 | 1.76 | 0.87 |  |
| Pt78 | non responder | 0.15 | 0.12 | 21.07 | 0.11 | 0.00 | 0.14 | 0.86 |  |
| Pt101 | responder | 0.07 | 1.14 | 10.64 | 0.03 | 0.29 | 0.00 | 0.86 |  |
| Pt4 | stable disease | 0.45 | 0.00 | 7.77 | 0.00 | 0.00 | 1.51 | 0.83 |  |
| Pt30 | responder | 0.00 | 0.00 | 9.66 | 0.00 | 0.00 | 1.33 | 0.77 |  |
| Pt66 | non responder | 0.00 | 0.02 | 16.15 | 0.00 | 0.00 | 0.37 | 0.76 |  |
| Pt65 | stable disease | 0.01 | 0.01 | 8.70 | 0.11 | 0.00 | 1.05 | 0.75 |  |
| Pt1 | non responder | 0.13 | 0.06 | 16.12 | 0.00 | 0.07 | 0.02 | 0.75 |  |
| Pt38 | stable disease | 0.00 | 0.00 | 11.99 | 0.00 | 0.00 | 0.71 | 0.75 |  |
| Pt23 | unknown | 0.12 | 0.00 | 8.77 | 0.28 | 0.07 | 0.49 | 0.74 |  |
| Pt94 | responder | 0.22 | 0.01 | 13.11 | 0.00 | 0.02 | 0.24 | 0.74 |  |
| Pt17 | non responder | 0.00 | 0.00 | 11.27 | 0.10 | 0.00 | 0.60 | 0.74 |  |
| Pt59 | stable disease | 0.44 | 0.02 | 12.19 | 0.00 | 0.00 | 0.10 | 0.74 |  |
| Pt77 | stable disease | 0.45 | 0.06 | 11.20 | 0.00 | 0.00 | 0.12 | 0.73 |  |
| Pt52 | non responder | 0.04 | 0.06 | 8.27 | 0.25 | 0.00 | 0.60 | 0.72 |  |
| Pt28 | non responder | 0.26 | 0.00 | 9.99 | 0.32 | 0.00 | 0.11 | 0.72 |  |
| Pt31 | non responder | 0.04 | 0.00 | 15.35 | 0.17 | 0.00 | 0.02 | 0.72 |  |
| Pt39 | non responder | 0.03 | 0.09 | 7.69 | 0.02 | 0.00 | 0.97 | 0.72 |  |
| Pt62 | non responder | 0.02 | 0.00 | 11.20 | 0.44 | 0.00 | 0.09 | 0.72 |  |
| Pt72 | responder | 0.00 | 0.00 | 11.73 | 0.00 | 0.00 | 0.48 | 0.71 |  |
| Pt67 | stable disease | 0.13 | 0.05 | 8.08 | 0.47 | 0.00 | 0.12 | 0.69 |  |
| Pt84 | non responder | 0.00 | 0.00 | 10.99 | 0.05 | 0.00 | 0.40 | 0.69 |  |
| Pt26 | stable disease | 0.04 | 0.02 | 5.83 | 0.12 | 0.00 | 1.06 | 0.68 |  |
| Pt82 | stable disease | 0.00 | 0.00 | 10.89 | 0.00 | 0.00 | 0.40 | 0.68 |  |
| Pt79 | stable disease | 0.00 | 0.00 | 12.13 | 0.00 | 0.00 | 0.24 | 0.67 |  |
| Pt24 | non responder | 0.00 | 0.00 | 10.40 | 0.16 | 0.13 | 0.05 | 0.66 |  |
| Pt92 | stable disease | 0.06 | 0.00 | 10.16 | 0.06 | 0.00 | 0.11 | 0.63 |  |
| Pt29 | non responder | 0.00 | 0.00 | 11.14 | 0.02 | 0.00 | 0.11 | 0.63 |  |
| Pt44 | responder | 0.03 | 0.00 | 8.91 | 0.03 | 0.00 | 0.28 | 0.63 |  |
| Pt106 | non responder | 0.15 | 0.00 | 9.17 | 0.13 | 0.00 | 0.00 | 0.62 |  |
| Pt85 | non responder | 0.00 | 0.00 | 8.51 | 0.00 | 0.00 | 0.31 | 0.61 |  |
| Pt2 | stable disease | 0.19 | 0.13 | 7.19 | 0.00 | 0.00 | 0.13 | 0.60 |  |
| Pt18 | responder | 0.15 | 0.24 | 6.24 | 0.00 | 0.00 | 0.16 | 0.60 |  |
| Pt34 | responder | 0.14 | 0.00 | 6.32 | 0.13 | 0.00 | 0.05 | 0.55 |  |
| Pt48 | responder | 0.21 | 0.03 | 3.90 | 0.00 | 0.00 | 0.29 | 0.50 |  |
| Pt10 | stable disease | 0.00 | 0.00 | 1.92 | 0.06 | 0.00 | 1.33 | 0.47 |  |

## Liver check

Markers: ALB, APOA1, APOA2, FGA, FGB, FGG, TF, SERPINA1, HP, TTR (LORICRIN is LOR). A biopsy's score is the mean log2(FPKM + 1) of them, and it is flagged when the score exceeds the upper quartile by 1.5 interquartile ranges over all pre-treatment biopsies. The rule uses no labels, was written for skin before any marker value was read, and is used unchanged for every tissue. Every comparison with a pathway hit is refitted without its flagged biopsies, and again without an equal number of others, so that losing a hit can be told apart from losing patients. Held by flagged is the median, over the pathway's significant genes, of the part of each gene's total that the flagged biopsies account for.

### GSE91061, primary, counts total at least 10

2 of the 33 compared biopsies are flagged: Pt48, Pt52. Of these 1 are responders and 1 non-responders; among all compared the numbers are 10 and 23. That split is not distinguishable from the rest (exact p = 0.52), which with so few patients says little either way.

Significant genes: 56 with everyone, 50 without the flagged biopsies, 33 without as many others of the same response (Pt18, Pt78, those with the least marker expression).

| Pathway | Direction | Adjusted p | Held by flagged | Without flagged | Without others | Verdict |
|---|---|---|---|---|---|---|
| Formation of the cornified envelope | down | 5.4e-07 | 0% | 0.00021 | 2.7e-06 | survives removing the flagged liver biopsies |
| Keratinization | down | 6.2e-07 | 0% | 0.00021 | 2.7e-06 | survives removing the flagged liver biopsies |

0 of 2 pathway results here are liver composition: they come from which biopsies contain that tissue, and are not evidence about response. They stay listed above so the finding and its cause are both visible. Surviving this check only rules out the flagged biopsies as the source of a hit; it does not show that the hit is about response.

### GSE91061, stable disease as non-responder, counts total at least 10

4 of the 49 compared biopsies are flagged: Pt48, Pt52, Pt82, Pt67. Of these 1 are responders and 3 non-responders; among all compared the numbers are 10 and 39. That split is not distinguishable from the rest (exact p = 1), which with so few patients says little either way.

Significant genes: 221 with everyone, 151 without the flagged biopsies, 67 without as many others of the same response (Pt18, Pt37, Pt10, Pt78, those with the least marker expression).

| Pathway | Direction | Adjusted p | Held by flagged | Without flagged | Without others | Verdict |
|---|---|---|---|---|---|---|
| Formation of the cornified envelope | down | 2.4e-20 | 0% | 1.4e-19 | 1.2e-07 | survives removing the flagged liver biopsies |
| Keratinization | down | 2.4e-20 | 0% | 1.4e-19 | 1.2e-07 | survives removing the flagged liver biopsies |
| Regulation of Insulin-like Growth Factor (IGF) transport and uptake by Insulin-like Growth Factor Binding Proteins (IGFBPs) | down | 0.029 | 100% | 1 | 1 | unclear: also lost when as many other biopsies are removed |
| Type I hemidesmosome assembly | down | 0.043 | 0% | 0.78 | 0.21 | unclear: also lost when as many other biopsies are removed |

0 of 4 pathway results here are liver composition: they come from which biopsies contain that tissue, and are not evidence about response. They stay listed above so the finding and its cause are both visible. Surviving this check only rules out the flagged biopsies as the source of a hit; it does not show that the hit is about response.

### GSE91061, primary, at least 10 reads in at least 10 patients

2 of the 33 compared biopsies are flagged: Pt48, Pt52. Of these 1 are responders and 1 non-responders; among all compared the numbers are 10 and 23. That split is not distinguishable from the rest (exact p = 0.52), which with so few patients says little either way.

Significant genes: 37 with everyone, 30 without the flagged biopsies, 20 without as many others of the same response (Pt18, Pt78, those with the least marker expression).

| Pathway | Direction | Adjusted p | Held by flagged | Without flagged | Without others | Verdict |
|---|---|---|---|---|---|---|
| Formation of the cornified envelope | down | 0.00013 | 0% | 0.56 | 0.35 | unclear: also lost when as many other biopsies are removed |
| Keratinization | down | 0.00013 | 0% | 0.56 | 0.35 | unclear: also lost when as many other biopsies are removed |

0 of 2 pathway results here are liver composition: they come from which biopsies contain that tissue, and are not evidence about response. They stay listed above so the finding and its cause are both visible.

### GSE91061, stable disease as non-responder, at least 10 reads in at least 10 patients

4 of the 49 compared biopsies are flagged: Pt48, Pt52, Pt82, Pt67. Of these 1 are responders and 3 non-responders; among all compared the numbers are 10 and 39. That split is not distinguishable from the rest (exact p = 1), which with so few patients says little either way.

Significant genes: 162 with everyone, 113 without the flagged biopsies, 35 without as many others of the same response (Pt18, Pt37, Pt10, Pt78, those with the least marker expression).

| Pathway | Direction | Adjusted p | Held by flagged | Without flagged | Without others | Verdict |
|---|---|---|---|---|---|---|
| Formation of the cornified envelope | down | 3.6e-16 | 0% | 9.8e-13 | 0.00068 | survives removing the flagged liver biopsies |
| Keratinization | down | 3.6e-16 | 0% | 9.8e-13 | 0.00068 | survives removing the flagged liver biopsies |
| Type I hemidesmosome assembly | down | 0.022 | 0% | 0.64 | 1 | unclear: also lost when as many other biopsies are removed |
| Scavenging of heme from plasma | down | 0.022 | 100% | 1 | 1 | unclear: also lost when as many other biopsies are removed |

0 of 4 pathway results here are liver composition: they come from which biopsies contain that tissue, and are not evidence about response. They stay listed above so the finding and its cause are both visible. Surviving this check only rules out the flagged biopsies as the source of a hit; it does not show that the hit is about response.

### GSE91061, liver markers: every pre-treatment biopsy

| Patient | Outcome | ALB FPKM | APOA1 FPKM | APOA2 FPKM | FGA FPKM | FGB FPKM | FGG FPKM | TF FPKM | SERPINA1 FPKM | HP FPKM | TTR FPKM | Score | Flagged |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pt48 | responder | 41036.37 | 2774.88 | 4304.47 | 7000.05 | 6102.14 | 11206.93 | 1429.76 | 6687.39 | 14283.58 | 1866.30 | 12.55 | yes |
| Pt52 | non responder | 23979.67 | 1709.34 | 2265.11 | 2338.95 | 2237.49 | 3832.58 | 591.20 | 2799.20 | 5926.73 | 858.18 | 11.36 | yes |
| Pt82 | stable disease | 1821.15 | 135.67 | 364.83 | 154.08 | 142.65 | 242.73 | 76.41 | 279.49 | 470.12 | 72.45 | 7.83 | yes |
| Pt67 | stable disease | 13.80 | 13.71 | 0.08 | 23.43 | 1.86 | 21.11 | 1.06 | 22.45 | 0.36 | 42.18 | 2.99 | yes |
| Pt29 | non responder | 0.14 | 0.06 | 0.60 | 0.82 | 0.00 | 14.54 | 2.16 | 66.42 | 14.53 | 0.14 | 1.76 |  |
| Pt49 | responder | 0.11 | 0.09 | 0.00 | 0.04 | 0.01 | 0.19 | 9.09 | 29.68 | 8.81 | 25.47 | 1.69 |  |
| Pt27 | non responder | 1.19 | 0.21 | 0.13 | 0.50 | 0.42 | 0.48 | 14.83 | 21.68 | 21.02 | 0.00 | 1.62 |  |
| Pt36 | stable disease | 2.74 | 0.40 | 0.77 | 0.32 | 0.28 | 0.60 | 9.32 | 7.11 | 21.47 | 0.17 | 1.57 |  |
| Pt11 | non responder | 0.46 | 0.03 | 0.00 | 0.00 | 0.01 | 0.08 | 175.63 | 24.59 | 0.16 | 0.87 | 1.40 |  |
| Pt47 | non responder | 1.75 | 0.14 | 0.16 | 0.13 | 0.20 | 0.28 | 4.19 | 58.26 | 1.35 | 1.69 | 1.36 |  |
| Pt94 | responder | 7.84 | 0.66 | 1.38 | 0.33 | 0.35 | 0.39 | 0.79 | 7.43 | 2.96 | 0.70 | 1.31 |  |
| Pt30 | responder | 1.92 | 0.33 | 0.25 | 0.60 | 0.43 | 0.87 | 13.41 | 5.40 | 1.22 | 0.82 | 1.29 |  |
| Pt28 | non responder | 1.30 | 0.00 | 0.00 | 0.18 | 0.07 | 0.29 | 48.04 | 8.33 | 0.44 | 0.43 | 1.18 |  |
| Pt66 | non responder | 0.04 | 0.00 | 0.00 | 0.00 | 0.00 | 0.07 | 146.38 | 3.30 | 0.04 | 3.11 | 1.16 |  |
| Pt4 | stable disease | 0.54 | 0.08 | 0.10 | 0.17 | 0.19 | 0.31 | 7.77 | 9.98 | 0.61 | 4.27 | 1.14 |  |
| Pt72 | responder | 0.26 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 9.00 | 6.60 | 0.57 | 16.75 | 1.14 |  |
| Pt9 | non responder | 0.02 | 0.73 | 0.00 | 0.04 | 0.01 | 0.04 | 23.68 | 8.29 | 1.42 | 1.24 | 1.12 |  |
| Pt23 | unknown | 2.26 | 0.41 | 0.00 | 0.25 | 0.09 | 0.20 | 0.33 | 115.81 | 1.03 | 0.00 | 1.12 |  |
| Pt79 | stable disease | 0.37 | 0.03 | 0.17 | 0.03 | 0.02 | 0.05 | 16.21 | 10.64 | 3.19 | 0.20 | 1.08 |  |
| Pt90 | non responder | 0.00 | 0.00 | 0.05 | 0.00 | 0.00 | 0.01 | 33.19 | 35.48 | 0.07 | 0.08 | 1.06 |  |
| Pt89 | stable disease | 0.00 | 0.47 | 0.22 | 0.00 | 0.00 | 0.00 | 11.85 | 3.06 | 0.28 | 10.76 | 1.05 |  |
| Pt8 | non responder | 0.69 | 0.14 | 0.11 | 0.22 | 0.21 | 0.42 | 5.59 | 7.70 | 2.36 | 0.42 | 1.03 |  |
| Pt77 | stable disease | 0.45 | 0.00 | 1.08 | 0.04 | 0.07 | 0.24 | 0.79 | 25.09 | 4.41 | 0.03 | 1.01 |  |
| Pt65 | stable disease | 0.35 | 0.08 | 0.00 | 0.05 | 0.03 | 0.08 | 0.28 | 13.85 | 0.30 | 18.12 | 0.96 |  |
| Pt1 | non responder | 1.13 | 0.15 | 0.63 | 0.17 | 0.08 | 0.10 | 0.03 | 23.41 | 1.29 | 0.76 | 0.91 |  |
| Pt3 | responder | 1.13 | 1.28 | 0.16 | 0.13 | 0.16 | 0.31 | 0.10 | 9.20 | 0.39 | 2.69 | 0.91 |  |
| Pt46 | non responder | 0.92 | 0.13 | 0.44 | 0.19 | 0.17 | 0.53 | 0.36 | 20.37 | 1.55 | 0.05 | 0.90 |  |
| Pt38 | stable disease | 0.07 | 0.08 | 0.14 | 0.05 | 0.01 | 0.08 | 102.80 | 1.04 | 0.05 | 0.34 | 0.88 |  |
| Pt44 | responder | 0.02 | 0.08 | 0.37 | 0.01 | 0.01 | 0.00 | 0.40 | 24.46 | 1.81 | 1.54 | 0.86 |  |
| Pt17 | non responder | 1.69 | 0.05 | 0.43 | 0.48 | 0.26 | 0.52 | 0.34 | 0.80 | 0.94 | 5.72 | 0.85 |  |
| Pt101 | responder | 0.00 | 0.14 | 0.00 | 0.00 | 0.00 | 0.00 | 1.05 | 27.85 | 3.28 | 0.00 | 0.82 |  |
| Pt2 | stable disease | 0.59 | 0.03 | 0.23 | 0.15 | 0.17 | 0.28 | 0.08 | 35.62 | 0.75 | 0.09 | 0.80 |  |
| Pt24 | non responder | 0.25 | 0.00 | 0.00 | 0.02 | 0.03 | 0.04 | 1.20 | 55.18 | 0.31 | 0.06 | 0.79 |  |
| Pt98 | stable disease | 3.56 | 0.18 | 0.23 | 0.21 | 0.14 | 0.22 | 0.22 | 4.82 | 0.40 | 0.18 | 0.70 |  |
| Pt34 | responder | 0.27 | 0.00 | 0.06 | 0.01 | 0.04 | 0.04 | 0.07 | 72.78 | 0.02 | 0.00 | 0.69 |  |
| Pt18 | responder | 0.31 | 0.00 | 0.11 | 0.09 | 0.06 | 0.09 | 0.47 | 13.53 | 1.77 | 0.03 | 0.68 |  |
| Pt59 | stable disease | 0.00 | 0.25 | 0.35 | 0.00 | 0.00 | 0.00 | 0.62 | 18.41 | 0.50 | 0.06 | 0.64 |  |
| Pt103 | non responder | 0.20 | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 | 0.15 | 28.19 | 0.97 | 0.00 | 0.64 |  |
| Pt76 | unknown | 0.17 | 0.17 | 0.38 | 0.02 | 0.00 | 0.10 | 0.06 | 22.91 | 0.22 | 0.00 | 0.60 |  |
| Pt92 | stable disease | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.15 | 20.54 | 0.09 | 0.03 | 0.57 |  |
| Pt5 | non responder | 0.10 | 0.11 | 0.00 | 0.01 | 0.05 | 0.00 | 0.18 | 23.54 | 0.19 | 0.04 | 0.55 |  |
| Pt84 | non responder | 0.86 | 0.19 | 0.06 | 0.08 | 0.06 | 0.12 | 3.10 | 1.10 | 0.34 | 0.18 | 0.54 |  |
| Pt39 | non responder | 0.09 | 0.00 | 0.00 | 0.03 | 0.04 | 0.01 | 2.74 | 0.51 | 0.09 | 3.43 | 0.50 |  |
| Pt85 | non responder | 0.00 | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 | 0.44 | 1.51 | 0.00 | 5.75 | 0.46 |  |
| Pt106 | non responder | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.12 | 0.29 | 7.22 | 0.80 | 0.18 | 0.46 |  |
| Pt62 | non responder | 0.42 | 0.03 | 0.00 | 0.05 | 0.04 | 0.07 | 0.09 | 2.64 | 0.25 | 0.99 | 0.41 |  |
| Pt26 | stable disease | 0.16 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.77 | 1.49 | 0.05 | 2.09 | 0.41 |  |
| Pt31 | non responder | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.99 | 6.76 | 0.04 | 0.00 | 0.40 |  |
| Pt78 | non responder | 0.00 | 0.06 | 0.00 | 0.00 | 0.00 | 0.00 | 1.26 | 0.78 | 0.07 | 2.48 | 0.40 |  |
| Pt10 | stable disease | 0.20 | 0.07 | 0.07 | 0.08 | 0.04 | 0.09 | 0.09 | 2.44 | 0.15 | 1.13 | 0.39 |  |
| Pt37 | stable disease | 0.01 | 0.06 | 0.00 | 0.00 | 0.00 | 0.00 | 0.17 | 2.54 | 0.02 | 0.95 | 0.31 |  |
