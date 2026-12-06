# Differential expression, responder against non-responder

The two cohorts are quantified differently and so get different statistics. Where raw counts exist they go to a count model, and the effect is its log2 fold change. Where only FPKM exists the effect is a difference of mean log2(FPKM + 1) from a linear model, because normalized values must not be fed to a count model. The two effects and p values are not interchangeable. This difference in quantification is itself one reason transfer between these cohorts is hard, and it matters more than any p value below.

No expression filter uses the labels. The counts are fitted under two. The looser one was set before any result and stays primary. The stricter one was proposed after the first results had been seen, because many significant genes rested on single patients; a filter chosen with results in view cannot replace the one chosen without them, so it is reported beside it, whichever looks better.

Adjusted p values are Benjamini-Hochberg; the count model also leaves genes without one by its independent and outlier filtering. A positive effect is higher in responders. The primary analysis leaves out stable disease; the other counts it as non-response. Both are always reported.

| Cohort | Analysis | Method | Expression filter | Responder | Non-responder | Genes | Pass filter | With adjusted p | Up | Down | p < 0.05 | Chance expects | Significant, mostly one patient |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GSE78220 | primary | linear model on log2(FPKM + 1) | FPKM above 1 in at least 50% of patients | 14 | 12 | 23226 | 12582 | 12582 | 0 | 0 | 593 | 629 | 0 |
| GSE78220 | stable disease as non-responder (same patients) | linear model on log2(FPKM + 1) | FPKM above 1 in at least 50% of patients | 14 | 12 | 23226 | 12582 | 12582 | 0 | 0 | 593 | 629 | 0 |
| GSE91061 | primary | pydeseq2 on raw counts | counts total at least 10 | 10 | 23 | 21118 | 20129 | 19280 | 22 | 34 | 1790 | 1003 | 22 |
| GSE91061 | stable disease as non-responder | pydeseq2 on raw counts | counts total at least 10 | 10 | 39 | 21118 | 20336 | 17942 | 64 | 157 | 2283 | 1015 | 44 |
| GSE91061 | primary | pydeseq2 on raw counts | at least 10 reads in at least 10 patients (added later) | 10 | 23 | 21118 | 16588 | 16588 | 18 | 19 | 1546 | 829 | 12 |
| GSE91061 | stable disease as non-responder | pydeseq2 on raw counts | at least 10 reads in at least 10 patients (added later) | 10 | 39 | 21118 | 17226 | 17226 | 53 | 109 | 2026 | 861 | 27 |

## GSE78220, primary, FPKM above 1 in at least 50% of patients

No gene passes. The smallest adjusted p value is 0.70.

## GSE91061, primary, counts total at least 10

56 genes pass; the 25 with the smallest are listed. In 22 of the 56 one patient holds over 50% of the gene's total across the compared patients; such a result rests on that patient. An effect far beyond 10 means one group is almost entirely zero.

| Gene | Effect | p | Adjusted p | Largest patient share |
|---|---|---|---|---|
| CWH43 | -23.60 | 2.7e-22 | 5.2e-18 | 75% |
| SERTM2 | +9.25 | 1.1e-17 | 1e-13 | 32% |
| DCD | -26.41 | 1.7e-16 | 1.1e-12 | 93% |
| KPLCE | -24.28 | 3.6e-14 | 1.7e-10 | 73% |
| VGF | +5.24 | 1.2e-08 | 4.6e-05 | 44% |
| FAM151A | +4.33 | 3.6e-08 | 0.00012 | 57% |
| CASP14 | -9.37 | 6.5e-08 | 0.00018 | 93% |
| P2RX5 | +3.60 | 9.5e-08 | 0.00023 | 53% |
| KRT14 | -7.74 | 1.2e-07 | 0.00023 | 50% |
| C1ORF116 | -4.27 | 1.2e-07 | 0.00023 | 32% |
| FCER2 | +4.44 | 3.5e-07 | 0.00061 | 60% |
| EFHD1 | -3.28 | 1.6e-06 | 0.0023 | 35% |
| SLC9A3 | -3.23 | 1.6e-06 | 0.0023 | 25% |
| PRSS8 | -5.40 | 1.9e-06 | 0.0027 | 33% |
| UBAP1L | +2.67 | 2.9e-06 | 0.0038 | 29% |
| CLLU1 | +3.91 | 3.4e-06 | 0.0041 | 64% |
| COL2A1 | -5.97 | 3.7e-06 | 0.0042 | 67% |
| PPP1R16B | +2.07 | 5.2e-06 | 0.0056 | 37% |
| GPR88 | +2.95 | 5.7e-06 | 0.0057 | 51% |
| KRT17 | -4.95 | 6e-06 | 0.0057 | 57% |
| ANKRD33B | +2.07 | 6.2e-06 | 0.0057 | 19% |
| ENTREP1 | -2.32 | 7.2e-06 | 0.0063 | 12% |
| SPIB | +3.83 | 1.3e-05 | 0.011 | 64% |
| ELF3 | -4.56 | 1.6e-05 | 0.013 | 23% |
| OVOL1 | -5.22 | 1.6e-05 | 0.013 | 35% |

## GSE91061, stable disease as non-responder, counts total at least 10

221 genes pass; the 25 with the smallest are listed. In 44 of the 221 one patient holds over 50% of the gene's total across the compared patients; such a result rests on that patient. An effect far beyond 10 means one group is almost entirely zero.

| Gene | Effect | p | Adjusted p | Largest patient share |
|---|---|---|---|---|
| PLA2G4E | -24.55 | 8.8e-24 | 1.6e-19 | 43% |
| PRR9 | -23.10 | 8e-22 | 7.1e-18 | 40% |
| SERPINB3 | -23.53 | 6.3e-21 | 3.8e-17 | 44% |
| UNC93A | -22.98 | 1.5e-18 | 6.9e-15 | 22% |
| LCE1B | -22.41 | 1.2e-17 | 4.4e-14 | 44% |
| KLK8 | -23.21 | 4e-15 | 1.2e-11 | 26% |
| SERPINA7 | -23.35 | 3.3e-14 | 8.6e-11 | 69% |
| LCE1C | -22.63 | 5e-14 | 1.1e-10 | 39% |
| PSAPL1 | -25.64 | 1.7e-13 | 3.2e-10 | 58% |
| PGLYRP3 | -23.28 | 1.8e-13 | 3.2e-10 | 35% |
| SPRR4 | -23.29 | 5.1e-13 | 8.2e-10 | 53% |
| DCD | -25.96 | 9.6e-13 | 1.4e-09 | 92% |
| GPR15LG | -24.92 | 7.4e-12 | 9.8e-09 | 49% |
| SPRR2G | -24.87 | 8.1e-12 | 9.8e-09 | 56% |
| CRCT1 | -24.86 | 8.2e-12 | 9.8e-09 | 31% |
| KPLCE | -23.84 | 5.6e-11 | 6.3e-08 | 43% |
| MIR205HG | -23.65 | 7.9e-11 | 8.4e-08 | 65% |
| SFN | -8.49 | 2.3e-09 | 2.2e-06 | 32% |
| FAM151A | +4.00 | 3e-09 | 2.8e-06 | 49% |
| KRT14 | -9.84 | 4.7e-09 | 4.2e-06 | 33% |
| C1ORF116 | -4.57 | 1.5e-08 | 1.3e-05 | 30% |
| SBSN | -7.07 | 2.3e-08 | 1.9e-05 | 30% |
| KRTDAP | -8.79 | 2.4e-08 | 1.9e-05 | 32% |
| SLC9A3 | -3.70 | 4.9e-08 | 3.6e-05 | 21% |
| SERTM2 | +6.79 | 5e-08 | 3.6e-05 | 31% |

## GSE91061, primary, at least 10 reads in at least 10 patients

37 genes pass; the 25 with the smallest are listed. In 12 of the 37 one patient holds over 50% of the gene's total across the compared patients; such a result rests on that patient. An effect far beyond 10 means one group is almost entirely zero.

| Gene | Effect | p | Adjusted p | Largest patient share |
|---|---|---|---|---|
| VGF | +5.24 | 9.5e-09 | 0.00016 | 44% |
| FAM151A | +4.33 | 3.8e-08 | 0.00031 | 57% |
| P2RX5 | +3.60 | 9.7e-08 | 0.00039 | 53% |
| C1ORF116 | -4.27 | 1.1e-07 | 0.00039 | 32% |
| KRT14 | -7.74 | 1.2e-07 | 0.00039 | 50% |
| FCER2 | +4.44 | 3.3e-07 | 0.00091 | 60% |
| EFHD1 | -3.28 | 1.4e-06 | 0.003 | 35% |
| SLC9A3 | -3.23 | 1.4e-06 | 0.003 | 25% |
| PRSS8 | -5.40 | 1.9e-06 | 0.0035 | 33% |
| UBAP1L | +2.67 | 3e-06 | 0.005 | 29% |
| CLLU1 | +3.91 | 3.3e-06 | 0.005 | 64% |
| PPP1R16B | +2.07 | 4.8e-06 | 0.0066 | 37% |
| KRT17 | -4.95 | 5.5e-06 | 0.007 | 57% |
| ANKRD33B | +2.07 | 6.2e-06 | 0.007 | 19% |
| GPR88 | +2.95 | 6.7e-06 | 0.007 | 51% |
| ENTREP1 | -2.32 | 6.8e-06 | 0.007 | 12% |
| COL2A1 | -5.97 | 8.9e-06 | 0.0087 | 67% |
| SPIB | +3.83 | 1.2e-05 | 0.011 | 64% |
| ELF3 | -4.56 | 1.5e-05 | 0.013 | 23% |
| SFN | -5.57 | 2.1e-05 | 0.017 | 49% |
| ZNF577 | -1.53 | 2.4e-05 | 0.019 | 12% |
| CETP | +2.59 | 2.7e-05 | 0.02 | 22% |
| GP1BA | +2.55 | 2.8e-05 | 0.02 | 31% |
| GSTA3 | -6.51 | 2.9e-05 | 0.02 | 30% |
| PKP1 | -3.26 | 3.7e-05 | 0.025 | 68% |

## GSE91061, stable disease as non-responder, at least 10 reads in at least 10 patients

162 genes pass; the 25 with the smallest are listed. In 27 of the 162 one patient holds over 50% of the gene's total across the compared patients; such a result rests on that patient. An effect far beyond 10 means one group is almost entirely zero.

| Gene | Effect | p | Adjusted p | Largest patient share |
|---|---|---|---|---|
| SFN | -8.49 | 2.3e-09 | 2.7e-05 | 32% |
| FAM151A | +4.00 | 3.4e-09 | 2.7e-05 | 49% |
| KRT14 | -9.84 | 4.7e-09 | 2.7e-05 | 33% |
| C1ORF116 | -4.57 | 1.5e-08 | 6.3e-05 | 30% |
| SBSN | -7.07 | 2.3e-08 | 6.8e-05 | 30% |
| KRTDAP | -8.79 | 2.4e-08 | 6.8e-05 | 32% |
| SLC9A3 | -3.70 | 4.5e-08 | 0.00011 | 21% |
| PRSS8 | -5.49 | 2.3e-07 | 0.00049 | 52% |
| CLLU1 | +3.74 | 2.7e-07 | 0.00051 | 57% |
| UBAP1L | +2.57 | 3.7e-07 | 0.00064 | 23% |
| COL17A1 | -5.86 | 4.4e-07 | 0.00064 | 41% |
| ENTREP1 | -2.47 | 4.6e-07 | 0.00064 | 11% |
| PLA2G4F | -7.86 | 4.8e-07 | 0.00064 | 49% |
| CASP14 | -8.68 | 8.4e-07 | 0.001 | 45% |
| OVOL1 | -5.17 | 1.8e-06 | 0.002 | 21% |
| KRT5 | -6.83 | 2.6e-06 | 0.0028 | 44% |
| TDRD12 | -5.55 | 2.8e-06 | 0.0028 | 55% |
| SERPINB5 | -8.97 | 3e-06 | 0.0029 | 29% |
| FCER2 | +3.91 | 3.2e-06 | 0.0029 | 47% |
| IRAG2 | +2.27 | 4.2e-06 | 0.0036 | 37% |
| ESRP2 | -3.90 | 6.2e-06 | 0.0049 | 21% |
| GPX2 | -4.38 | 6.3e-06 | 0.0049 | 35% |
| TRIM29 | -6.50 | 6.8e-06 | 0.0051 | 47% |
| GSTA3 | -6.74 | 7e-06 | 0.0051 | 17% |
| CNFN | -4.14 | 9.6e-06 | 0.0066 | 35% |
