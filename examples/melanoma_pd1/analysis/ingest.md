# Ingest: GSE78220 (train), GSE91061 (transfer)

Differential expression and enrichment are in de.md and enrich.md. No model has been run.

## Inputs

| Cohort | Role | URL | Bytes | sha256 |
|---|---|---|---|---|
| GSE78220 | fpkm | https://ftp.ncbi.nlm.nih.gov/geo/series/GSE78nnn/GSE78220/suppl/GSE78220_PatientFPKM.xlsx | 7145318 | ae3b044f23a0a4cd2859da36726a220856c35216a169c17f93dfc3bd20b04de6 |
| GSE78220 | sample table | https://ftp.ncbi.nlm.nih.gov/geo/series/GSE78nnn/GSE78220/matrix/GSE78220_series_matrix.txt.gz | - | 4da4cc6952733cd184979d833c3da94935c5bf2b802564c992dbf30de5f05e30 |
| GSE91061 | counts | https://ftp.ncbi.nlm.nih.gov/geo/series/GSE91nnn/GSE91061/suppl/GSE91061_BMS038109Sample.hg19KnownGene.raw.csv.gz | 3591833 | 11f69d1cee7771304732c88a5bfa79fdb4fc364d840e75e77e3baa833d08a07a |
| GSE91061 | fpkm | https://ftp.ncbi.nlm.nih.gov/geo/series/GSE91nnn/GSE91061/suppl/GSE91061_BMS038109Sample.hg19KnownGene.fpkm.csv.gz | 16354905 | 987c7637e72ff5ad9c9630b0ee959064713cd8f57348d05003fb85a2f4cc43d5 |
| GSE91061 | sample table | https://ftp.ncbi.nlm.nih.gov/geo/series/GSE91nnn/GSE91061/matrix/GSE91061_series_matrix.txt.gz | - | f16e2c350886607b211ce86ac983e931f1501c1bf4b467a3e8849a6de81ce5e1 |

The sample table hash covers the extracted sample, patient, visit and response.

## Samples and labels

On-treatment biopsies are dropped because they already show the effect of the drug. The unit is the patient; a patient with two pre-treatment samples is averaged.

| Cohort | Samples | Dropped, on-treatment | Pre-treatment | Patients | Averaged |
|---|---|---|---|---|---|
| GSE78220 | 28 | 1 | 27 | 26 | Pt27 |
| GSE91061 | 109 | 58 | 51 | 51 | none |

| Cohort | Analysis | Responder | Non-responder | Excluded |
|---|---|---|---|---|
| GSE78220 | primary | 14 | 12 | none |
| GSE78220 | stable disease as non-responder | 14 | 12 | none |
| GSE91061 | primary | 10 | 23 | 16 stable disease, 2 unknown |
| GSE91061 | stable disease as non-responder | 10 | 39 | 2 unknown |

## Genes

| Cohort | Features | Matched | Dropped | Dropped: no symbol | Dropped: small RNA | Dropped: not in the other |
|---|---|---|---|---|---|---|
| GSE78220 | 25268 | 20537 | 4731 | 0 | 2042 | 2689 |
| GSE91061 | 22187 | 20537 | 1650 | 122 | 947 | 581 |

GSE78220 synonym step: 1738 symbols rewritten, 58 left because several current symbols list them, 1160 outdated and listed by none, 51 declined.

### GSE78220: declined rewrites

51 outdated symbols keep their old name because rewriting them would merge two rows. They are listed in the manifest, and any other collision stops the run. 51 of them are then dropped because the other cohort has no row of that name. Losing a gene is the conservative outcome; merging two rows is not.

| Symbol kept | Would have become | Reason | Outcome |
|---|---|---|---|
| AKAP2 | PALM2AKAP2 | PALM2, PALM2-AKAP2 would also become PALM2AKAP2 | dropped, unmatched |
| C10ORF113 | NEBL | NEBL already has its own row | dropped, unmatched |
| C10ORF115 | C10ORF67 | C10ORF67 already has its own row | dropped, unmatched |
| C10ORF12 | LCOR | LCOR already has its own row | dropped, unmatched |
| C10ORF131 | CC2D2B | CC2D2B already has its own row | dropped, unmatched |
| C12ORF74 | PLEKHG7 | PLEKHG7 already has its own row | dropped, unmatched |
| C16ORF47 | ZFHX3 | ZFHX3 already has its own row | dropped, unmatched |
| C17ORF47 | SEPTIN4 | SEPT4 would also become SEPTIN4 | dropped, unmatched |
| C2ORF48 | RRM2 | RRM2 already has its own row | dropped, unmatched |
| C7ORF13 | RNF32-DT | LINC01006 would also become RNF32-DT | dropped, unmatched |
| C9ORF47 | S1PR3 | S1PR3 already has its own row | dropped, unmatched |
| CHDC2 | CFAP47 | CXORF22, CXORF30 would also become CFAP47 | dropped, unmatched |
| CT45A4 | CT45A3 | CT45A3 already has its own row | dropped, unmatched |
| CTAGE5 | MIA2 | MIA2 already has its own row | dropped, unmatched |
| CXORF22 | CFAP47 | CHDC2, CXORF30 would also become CFAP47 | dropped, unmatched |
| CXORF30 | CFAP47 | CHDC2, CXORF22 would also become CFAP47 | dropped, unmatched |
| DCDC5 | DCDC1 | DCDC1 already has its own row | dropped, unmatched |
| DGCR10 | DGCR5 | DGCR5 already has its own row | dropped, unmatched |
| DGCR9 | DGCR5 | DGCR5 already has its own row | dropped, unmatched |
| DUX4L | DUX4 | DUX4 already has its own row | dropped, unmatched |
| EHMT1-IT1 | EHMT1 | EHMT1 already has its own row | dropped, unmatched |
| ERICH1-AS1 | DLGAP2 | DLGAP2 already has its own row | dropped, unmatched |
| FAM27A | FAM27C | FAM27C already has its own row | dropped, unmatched |
| HCG8 | POLR1HASP | ZNRD1-AS1 would also become POLR1HASP | dropped, unmatched |
| HNRNPU-AS1 | HNRNPU | HNRNPU already has its own row | dropped, unmatched |
| KIAA0754 | MACF1 | MACF1 already has its own row | dropped, unmatched |
| KIAA1107 | BTBD8 | BTBD8 already has its own row | dropped, unmatched |
| LINC00341 | SYNE3 | SYNE3 already has its own row | dropped, unmatched |
| LINC00889 | FGF13 | FGF13 already has its own row | dropped, unmatched |
| LINC00950 | TMEM8B | TMEM8B already has its own row | dropped, unmatched |
| LINC01006 | RNF32-DT | C7ORF13 would also become RNF32-DT | dropped, unmatched |
| LINC01279 | CCDC80 | CCDC80 already has its own row | dropped, unmatched |
| MICALCL | MICAL2 | MICAL2 already has its own row | dropped, unmatched |
| MIR4697HG | IGSF9B | IGSF9B already has its own row | dropped, unmatched |
| NARR | RAB34 | RAB34 already has its own row | dropped, unmatched |
| NCRNA00185 | TTTY14 | TTTY14 already has its own row | dropped, unmatched |
| PALM2 | PALM2AKAP2 | AKAP2, PALM2-AKAP2 would also become PALM2AKAP2 | dropped, unmatched |
| PALM2-AKAP2 | PALM2AKAP2 | AKAP2, PALM2 would also become PALM2AKAP2 | dropped, unmatched |
| RSC1A1 | DDI2 | DDI2 already has its own row | dropped, unmatched |
| SEPT4 | SEPTIN4 | C17ORF47 would also become SEPTIN4 | dropped, unmatched |
| TIAF1 | MYO18A | MYO18A already has its own row | dropped, unmatched |
| TMEM133 | ARHGAP42 | ARHGAP42 already has its own row | dropped, unmatched |
| TMEM257 | SLITRK2 | SLITRK2 already has its own row | dropped, unmatched |
| TNRC6C-AS1 | TMC6 | TMC6 already has its own row | dropped, unmatched |
| TXNRD3NB | TXNRD3 | TXNRD3 already has its own row | dropped, unmatched |
| UBXN10-AS1 | PLA2G2C | PLA2G2C already has its own row | dropped, unmatched |
| UG0898H09 | NKAIN3 | NKAIN3 already has its own row | dropped, unmatched |
| XAGE1E | XAGE1B | XAGE1B already has its own row | dropped, unmatched |
| XAGE2B | XAGE2 | XAGE2 already has its own row | dropped, unmatched |
| ZASP | LDB3 | LDB3 already has its own row | dropped, unmatched |
| ZNRD1-AS1 | POLR1HASP | HCG8 would also become POLR1HASP | dropped, unmatched |

## Small RNA filter

The rule: remove short non-coding RNA families where FPKM length normalization is unstable. FPKM divides by transcript length, so a few reads on a very short transcript can become a very large value. The same rule is applied to every matrix of both cohorts. It was chosen from measurements that use no response labels, and the list is frozen.

Families and the symbols that identify them, from the manifest. Symbols ending HG are kept despite a matching start: they are long host genes.

| Family | Symbols | Removed, GSE78220 | Removed, GSE91061 |
|---|---|---|---|
| microRNA | MIR* | 1603 | 655 |
| small nucleolar RNA | SNORA*, SNORD* | 359 | 246 |
| small Cajal body RNA | SCARNA* | 24 | 23 |
| small nuclear RNA | RNU*, RNVU* | 29 | 11 |
| Y RNA | RNY* | 2 | 1 |
| 7SK and 7SL RNA | RN7S* | 0 | 0 |
| vault RNA | VTRNA* | 4 | 4 |
| RNase MRP and RNase P RNA | RMRP, RPPH1 | 2 | 2 |
| small NF90-associated RNA | SNAR-* | 18 | 5 |
| 5S and 5.8S ribosomal RNA | RNA5S*, RNA5-8S* | 1 | 0 |
| all |  | 2042 | 947 |

| Cohort | Matrix | Features | Removed | Share of a pre-treatment sample |
|---|---|---|---|---|
| GSE78220 | fpkm | 25268 | 2042 | 3.7% to 95.6% |
| GSE91061 | counts | 22187 | 947 | 0.0% to 0.1% |
| GSE91061 | fpkm | 22187 | 947 | 0.1% to 1.2% |

## Column sums

No sample is rescaled. In GSE78220 the totals differ because of a few very large features while typical genes mostly do not, so dividing by the total would move samples apart. See the worked example in the README.

### GSE78220 fpkm

Column sum max/min over pre-treatment samples: 23.93 in the file, 2.29 after the filter.
Upper quartile of expressed features, max/min: 1.39 in the file, 1.40 after the filter. Not applied: rescaling each sample to the median file total would give 28.61.

Largest shares of any one sample's total, as in the file:

| Feature | Symbol | Largest share of a sample | In sample | Median share |
|---|---|---|---|---|
| MIR6723 | MIR6723 | 81.2% | Pt7 | 47.0% |
| SNORD33 | SNORD33 | 45.0% | Pt1 | 0.0% |
| MIR4461 | MIR4461 | 17.8% | Pt10 | 0.2% |
| SNORD32A | SNORD32A | 16.9% | Pt8 | 0.0% |
| MIR6845 | MIR6845 | 16.7% | Pt2 | 0.0% |

The same after the filter:

| Feature | Symbol | Largest share of a sample | In sample | Median share |
|---|---|---|---|---|
| S100A8 | S100A8 | 7.6% | Pt28 | 0.0% |
| S100A9 | S100A9 | 6.3% | Pt28 | 0.0% |
| S100A7 | S100A7 | 4.3% | Pt28 | 0.0% |
| VGF | VGF | 3.7% | Pt31 | 0.0% |
| B2M | B2M | 3.7% | Pt20 | 0.9% |

### GSE91061 counts

Column sum max/min over pre-treatment samples: 2.33 in the file, 2.33 after the filter.

Largest shares of any one sample's total, as in the file:

| Feature | Symbol | Largest share of a sample | In sample | Median share |
|---|---|---|---|---|
| 8513 | LIPF | 12.0% | Pt67_Pre_AD506074-6 | 0.0% |
| 5225 | PGC | 11.4% | Pt67_Pre_AD506074-6 | 0.0% |
| 213 | ALB | 9.3% | Pt48_Pre_E9047561-7 | 0.0% |
| 2512 | FTL | 6.4% | Pt46_Pre_AD467096-6 | 0.3% |
| 6696 | SPP1 | 4.8% | Pt24_Pre_AD436687-5 | 0.1% |

The same after the filter:

| Feature | Symbol | Largest share of a sample | In sample | Median share |
|---|---|---|---|---|
| 8513 | LIPF | 12.0% | Pt67_Pre_AD506074-6 | 0.0% |
| 5225 | PGC | 11.4% | Pt67_Pre_AD506074-6 | 0.0% |
| 213 | ALB | 9.3% | Pt48_Pre_E9047561-7 | 0.0% |
| 2512 | FTL | 6.4% | Pt46_Pre_AD467096-6 | 0.3% |
| 6696 | SPP1 | 4.8% | Pt24_Pre_AD436687-5 | 0.1% |

### GSE91061 fpkm

Column sum max/min over pre-treatment samples: 1.99 in the file, 1.98 after the filter.
Upper quartile of expressed features, max/min: 1.84 in the file, 1.82 after the filter. Not applied: rescaling each sample to the median file total would give 2.81.

Largest shares of any one sample's total, as in the file:

| Feature | Symbol | Largest share of a sample | In sample | Median share |
|---|---|---|---|---|
| 5225 | PGC | 13.8% | Pt67_Pre_AD506074-6 | 0.0% |
| 8513 | LIPF | 11.5% | Pt67_Pre_AD506074-6 | 0.0% |
| 2512 | FTL | 11.1% | Pt46_Pre_AD467096-6 | 0.5% |
| 213 | ALB | 10.8% | Pt48_Pre_E9047561-7 | 0.0% |
| 3514 | IGKC | 9.6% | Pt90_Pre_AD467873-6 | 0.2% |

The same after the filter:

| Feature | Symbol | Largest share of a sample | In sample | Median share |
|---|---|---|---|---|
| 5225 | PGC | 13.9% | Pt67_Pre_AD506074-6 | 0.0% |
| 8513 | LIPF | 11.5% | Pt67_Pre_AD506074-6 | 0.0% |
| 2512 | FTL | 11.1% | Pt46_Pre_AD467096-6 | 0.5% |
| 213 | ALB | 10.8% | Pt48_Pre_E9047561-7 | 0.0% |
| 3514 | IGKC | 9.6% | Pt90_Pre_AD467873-6 | 0.2% |

### GSE78220 fpkm, every sample

| Sample | Patient | Visit | Outcome | Column sum in file | Removed by filter | Column sum after |
|---|---|---|---|---|---|---|
| Pt1 | Pt1 | pre | non responder | 3782037 | 87.2% | 483546 |
| Pt10 | Pt10 | pre | non responder | 5562493 | 91.0% | 501920 |
| Pt12 | Pt12 | pre | non responder | 8539329 | 94.2% | 498363 |
| Pt13 | Pt13 | pre | responder | 3557848 | 85.8% | 505884 |
| Pt14 | Pt14 | pre | non responder | 2986707 | 83.3% | 500065 |
| Pt15 | Pt15 | pre | responder | 6800343 | 89.8% | 691039 |
| Pt16 | Pt16 | on | non responder | 761516 | 4.0% | dropped |
| Pt19 | Pt19 | pre | responder | 8390931 | 87.9% | 1013033 |
| Pt2 | Pt2 | pre | responder | 4726601 | 83.0% | 802044 |
| Pt20 | Pt20 | pre | non responder | 10660641 | 93.8% | 662216 |
| Pt22 | Pt22 | pre | non responder | 2665163 | 81.3% | 498010 |
| Pt23 | Pt23 | pre | non responder | 12114162 | 95.6% | 532474 |
| Pt25 | Pt25 | pre | non responder | 9451673 | 89.9% | 954091 |
| Pt27A | Pt27 | pre | responder | 3499145 | 83.1% | 590298 |
| Pt27B | Pt27 | pre | responder | 2029231 | 69.9% | 610322 |
| Pt28 | Pt28 | pre | responder | 5509646 | 79.9% | 1105581 |
| Pt29 | Pt29 | pre | non responder | 7405455 | 92.6% | 550519 |
| Pt31 | Pt31 | pre | non responder | 803154 | 8.8% | 732614 |
| Pt32 | Pt32 | pre | non responder | 526716 | 4.6% | 502465 |
| Pt35 | Pt35 | pre | responder | 506223 | 3.8% | 486945 |
| Pt37 | Pt37 | pre | responder | 835111 | 3.7% | 804510 |
| Pt38 | Pt38 | pre | responder | 620350 | 3.9% | 596430 |
| Pt4 | Pt4 | pre | responder | 5987848 | 89.7% | 616300 |
| Pt5 | Pt5 | pre | responder | 605797 | 10.3% | 543210 |
| Pt6 | Pt6 | pre | responder | 7224608 | 92.5% | 540915 |
| Pt7 | Pt7 | pre | non responder | 9339279 | 93.9% | 570686 |
| Pt8 | Pt8 | pre | responder | 5629374 | 89.7% | 577737 |
| Pt9 | Pt9 | pre | responder | 3899152 | 87.3% | 494875 |

### GSE91061 counts, every sample

| Sample | Patient | Visit | Outcome | Column sum in file | Removed by filter | Column sum after |
|---|---|---|---|---|---|---|
| Pt101_On_AD681975-5 | Pt101 | on | responder | 45300125 | 0.0% | dropped |
| Pt101_Pre_AD486328-5 | Pt101 | pre | responder | 38813070 | 0.0% | 38805294 |
| Pt103_On_AE134059-6 | Pt103 | on | non responder | 33528594 | 0.0% | dropped |
| Pt103_Pre_AE134058-2 | Pt103 | pre | non responder | 36085723 | 0.1% | 36061269 |
| Pt105_On_AE373241-6 | Pt105 | on | responder | 46009216 | 0.0% | dropped |
| Pt106_On_AD513626-6 | Pt106 | on | non responder | 34976790 | 0.0% | dropped |
| Pt106_Pre_AD502250-5 | Pt106 | pre | non responder | 43064013 | 0.0% | 43055444 |
| Pt108_On_AE373243-6 | Pt108 | on | stable disease | 34787302 | 0.0% | dropped |
| Pt109_On_AE527955-5 | Pt109 | on | non responder | 32648132 | 0.0% | dropped |
| Pt109_On_AE527955-6 | Pt109 | on | non responder | 34513495 | 0.0% | dropped |
| Pt10_On_E9047632-6 | Pt10 | on | stable disease | 38763631 | 0.0% | dropped |
| Pt10_Pre_E9047565-6 | Pt10 | pre | stable disease | 63855589 | 0.0% | 63841468 |
| Pt11_On_AD314068-6 | Pt11 | on | non responder | 34578378 | 0.0% | dropped |
| Pt11_Pre_AD153352-6 | Pt11 | pre | non responder | 38571708 | 0.0% | 38563912 |
| Pt13_On_AD314067-6 | Pt13 | on | non responder | 37642185 | 0.0% | dropped |
| Pt16_On_AD167378-6 | Pt16 | on | unknown | 35757800 | 0.0% | dropped |
| Pt17_On_E9261162-5 | Pt17 | on | non responder | 43811063 | 0.0% | dropped |
| Pt17_Pre_E9047563-6 | Pt17 | pre | non responder | 43883069 | 0.0% | 43878623 |
| Pt18_On_E9261163-5 | Pt18 | on | responder | 34381548 | 0.0% | dropped |
| Pt18_Pre_E9024732-6 | Pt18 | pre | responder | 37520772 | 0.0% | 37514750 |
| Pt1_On_AD174047-6 | Pt1 | on | non responder | 38814133 | 0.0% | dropped |
| Pt1_Pre_AD101148-6 | Pt1 | pre | non responder | 36779783 | 0.0% | 36773165 |
| Pt23_On_AD486568-8 | Pt23 | on | unknown | 34018865 | 0.0% | dropped |
| Pt23_Pre_AD313075-5 | Pt23 | pre | unknown | 35429349 | 0.0% | 35422834 |
| Pt24_Pre_AD436687-5 | Pt24 | pre | non responder | 38566092 | 0.0% | 38563203 |
| Pt26_On_AD467915-5 | Pt26 | on | stable disease | 38940975 | 0.0% | dropped |
| Pt26_Pre_AD467789-6 | Pt26 | pre | stable disease | 39607640 | 0.0% | 39598277 |
| Pt27_On_AD467934-5 | Pt27 | on | non responder | 38455934 | 0.0% | dropped |
| Pt27_Pre_AD453873-5 | Pt27 | pre | non responder | 31456981 | 0.0% | 31450724 |
| Pt28_On_AD167375-7 | Pt28 | on | non responder | 37032990 | 0.0% | dropped |
| Pt28_Pre_AD297619-6 | Pt28 | pre | non responder | 34882086 | 0.0% | 34876077 |
| Pt29_Pre_AD497504-5 | Pt29 | pre | non responder | 38712623 | 0.0% | 38708607 |
| Pt2_On_AD174046-6 | Pt2 | on | stable disease | 36556634 | 0.0% | dropped |
| Pt2_Pre_AD101150-6 | Pt2 | pre | stable disease | 36370932 | 0.0% | 36366763 |
| Pt30_On_AD505620-6 | Pt30 | on | responder | 39182150 | 0.0% | dropped |
| Pt30_Pre_AD497503-5 | Pt30 | pre | responder | 34301666 | 0.0% | 34290234 |
| Pt31_On_AD467932-6 | Pt31 | on | non responder | 38379127 | 0.0% | dropped |
| Pt31_Pre_AD453872-5 | Pt31 | pre | non responder | 33293661 | 0.0% | 33289994 |
| Pt32_On_E9414883-5 | Pt32 | on | non responder | 37775380 | 0.0% | dropped |
| Pt34_On_AD485757-6 | Pt34 | on | responder | 35573349 | 0.0% | dropped |
| Pt34_Pre_AD466985-6 | Pt34 | pre | responder | 37192142 | 0.0% | 37189899 |
| Pt35_On_AD485758-6 | Pt35 | on | responder | 37871462 | 0.0% | dropped |
| Pt36_On_AD495182-6 | Pt36 | on | stable disease | 41849771 | 0.0% | dropped |
| Pt36_Pre_AD467095-6 | Pt36 | pre | stable disease | 38636941 | 0.0% | 38632928 |
| Pt37_On_AD495183-5 | Pt37 | on | stable disease | 41148687 | 0.0% | dropped |
| Pt37_Pre_AD502452-5 | Pt37 | pre | stable disease | 39891266 | 0.0% | 39884176 |
| Pt38_On_E9414881-5 | Pt38 | on | stable disease | 54833007 | 0.0% | dropped |
| Pt38_Pre_E9200719-6 | Pt38 | pre | stable disease | 44006330 | 0.0% | 44000700 |
| Pt39_Pre_AD485899-5 | Pt39 | pre | non responder | 37664147 | 0.0% | 37657991 |
| Pt3_On_E9047638-6 | Pt3 | on | responder | 34242513 | 0.0% | dropped |
| Pt3_Pre_E9024733-3 | Pt3 | pre | responder | 39270640 | 0.0% | 39258086 |
| Pt44_On_AD167376-6 | Pt44 | on | responder | 39849530 | 0.0% | dropped |
| Pt44_Pre_AD467790-6 | Pt44 | pre | responder | 40544859 | 0.0% | 40539091 |
| Pt46_On_AD781834-6 | Pt46 | on | non responder | 36773964 | 0.0% | dropped |
| Pt46_Pre_AD467096-6 | Pt46 | pre | non responder | 43224567 | 0.0% | 43220550 |
| Pt47_On_AD530367-6 | Pt47 | on | non responder | 37198298 | 0.0% | dropped |
| Pt47_Pre_AD506073-6 | Pt47 | pre | non responder | 38965191 | 0.0% | 38954656 |
| Pt48_On_E9047631-6 | Pt48 | on | responder | 46844220 | 0.0% | dropped |
| Pt48_Pre_E9047561-7 | Pt48 | pre | responder | 38666752 | 0.0% | 38663504 |
| Pt49_On_AD681976-5 | Pt49 | on | responder | 38368284 | 0.0% | dropped |
| Pt49_Pre_AD667851-6 | Pt49 | pre | responder | 37695789 | 0.0% | 37691068 |
| Pt4_On_E9047643-7 | Pt4 | on | stable disease | 39127662 | 0.0% | dropped |
| Pt4_Pre_E9021023-6 | Pt4 | pre | stable disease | 42684112 | 0.0% | 42678216 |
| Pt52_On_AD530365-6 | Pt52 | on | non responder | 39553308 | 0.0% | dropped |
| Pt52_Pre_AD506075-6 | Pt52 | pre | non responder | 37410018 | 0.0% | 37406269 |
| Pt58_On_AE045812-10 | Pt58 | on | stable disease | 38148531 | 0.0% | dropped |
| Pt59_Pre_AD823915-5 | Pt59 | pre | stable disease | 36237240 | 0.0% | 36233198 |
| Pt5_On_E9047635-6 | Pt5 | on | non responder | 36811315 | 0.0% | dropped |
| Pt5_Pre_E9021022-6 | Pt5 | pre | non responder | 30158933 | 0.0% | 30153033 |
| Pt62_On_AD635728-5 | Pt62 | on | non responder | 37945426 | 0.0% | dropped |
| Pt62_Pre_AD608303-5 | Pt62 | pre | non responder | 35878607 | 0.0% | 35866168 |
| Pt65_On_AD796996-5 | Pt65 | on | stable disease | 37354906 | 0.0% | dropped |
| Pt65_Pre_AD793919-6 | Pt65 | pre | stable disease | 44534023 | 0.0% | 44528814 |
| Pt66_Pre_AD667850-6 | Pt66 | pre | non responder | 33939774 | 0.0% | 33929276 |
| Pt67_On_AD530366-6 | Pt67 | on | stable disease | 29854410 | 0.0% | dropped |
| Pt67_Pre_AD506074-6 | Pt67 | pre | stable disease | 27410165 | 0.0% | 27408457 |
| Pt68_On_AD635729-6 | Pt68 | on | responder | 42987470 | 0.0% | dropped |
| Pt69_On_AD635730-6 | Pt69 | on | responder | 37018090 | 0.0% | dropped |
| Pt72_Pre_AD793922-5 | Pt72 | pre | responder | 31916054 | 0.0% | 31910260 |
| Pt76_Pre_AD667852-6 | Pt76 | pre | unknown | 38619647 | 0.0% | 38612581 |
| Pt77_On_AD733629-8 | Pt77 | on | stable disease | 38141265 | 0.0% | dropped |
| Pt77_Pre_AD733591-7 | Pt77 | pre | stable disease | 35346079 | 0.0% | 35337109 |
| Pt78_On_AE148748-6 | Pt78 | on | non responder | 37271591 | 0.0% | dropped |
| Pt78_Pre_AD467018-5 | Pt78 | pre | non responder | 37748116 | 0.0% | 37743749 |
| Pt79_On_AD733628-6 | Pt79 | on | stable disease | 42696252 | 0.0% | dropped |
| Pt79_Pre_AD733587-5 | Pt79 | pre | stable disease | 38299664 | 0.0% | 38293794 |
| Pt80_On_AD467874-5 | Pt80 | on | non responder | 43066489 | 0.0% | dropped |
| Pt81_On_AD681973-5 | Pt81 | on | non responder | 39428558 | 0.0% | dropped |
| Pt82_On_AD125218-6 | Pt82 | on | stable disease | 38000248 | 0.0% | dropped |
| Pt82_Pre_AD823914-8 | Pt82 | pre | stable disease | 32828027 | 0.0% | 32822222 |
| Pt84_On_AD495199-6 | Pt84 | on | non responder | 38965777 | 0.0% | dropped |
| Pt84_Pre_AD486532-5 | Pt84 | pre | non responder | 35034637 | 0.0% | 35028672 |
| Pt85_On_AE070989-10 | Pt85 | on | non responder | 36639717 | 0.0% | dropped |
| Pt85_Pre_AD486329-5 | Pt85 | pre | non responder | 41786316 | 0.0% | 41782806 |
| Pt87_On_AD495198-6 | Pt87 | on | stable disease | 41992955 | 0.0% | dropped |
| Pt89_On_AE070987-5 | Pt89 | on | stable disease | 39316861 | 0.0% | dropped |
| Pt89_Pre_AE070951-5 | Pt89 | pre | stable disease | 47661706 | 0.0% | 47653623 |
| Pt8_On_AD167380-7 | Pt8 | on | non responder | 41697113 | 0.0% | dropped |
| Pt8_Pre_AD153354-6 | Pt8 | pre | non responder | 38866492 | 0.0% | 38858664 |
| Pt90_Pre_AD467873-6 | Pt90 | pre | non responder | 40876493 | 0.0% | 40869875 |
| Pt92_On_AE148750-5 | Pt92 | on | stable disease | 37227234 | 0.0% | dropped |
| Pt92_Pre_AE134060-5 | Pt92 | pre | stable disease | 32709668 | 0.0% | 32702444 |
| Pt93_On_AE070988-5 | Pt93 | on | non responder | 45382247 | 0.0% | dropped |
| Pt94_On_AE373242-6 | Pt94 | on | responder | 36167204 | 0.0% | dropped |
| Pt94_Pre_AD732850-6 | Pt94 | pre | responder | 35225209 | 0.0% | 35220784 |
| Pt98_On_AE086717-6 | Pt98 | on | stable disease | 37329666 | 0.0% | dropped |
| Pt98_Pre_AD733586-8 | Pt98 | pre | stable disease | 36511328 | 0.0% | 36506310 |
| Pt9_On_E9047644-7 | Pt9 | on | non responder | 40707418 | 0.0% | dropped |
| Pt9_Pre_E9021024-6 | Pt9 | pre | non responder | 36451488 | 0.0% | 36444549 |

### GSE91061 fpkm, every sample

| Sample | Patient | Visit | Outcome | Column sum in file | Removed by filter | Column sum after |
|---|---|---|---|---|---|---|
| Pt101_On_AD681975-5 | Pt101 | on | responder | 376860 | 0.6% | dropped |
| Pt101_Pre_AD486328-5 | Pt101 | pre | responder | 412112 | 0.5% | 410199 |
| Pt103_On_AE134059-6 | Pt103 | on | non responder | 390426 | 0.6% | dropped |
| Pt103_Pre_AE134058-2 | Pt103 | pre | non responder | 615386 | 1.2% | 608276 |
| Pt105_On_AE373241-6 | Pt105 | on | responder | 389368 | 0.2% | dropped |
| Pt106_On_AD513626-6 | Pt106 | on | non responder | 395927 | 0.4% | dropped |
| Pt106_Pre_AD502250-5 | Pt106 | pre | non responder | 351125 | 0.6% | 349176 |
| Pt108_On_AE373243-6 | Pt108 | on | stable disease | 427901 | 0.2% | dropped |
| Pt109_On_AE527955-5 | Pt109 | on | non responder | 393132 | 0.4% | dropped |
| Pt109_On_AE527955-6 | Pt109 | on | non responder | 383238 | 0.6% | dropped |
| Pt10_On_E9047632-6 | Pt10 | on | stable disease | 338223 | 0.7% | dropped |
| Pt10_Pre_E9047565-6 | Pt10 | pre | stable disease | 350922 | 0.6% | 348822 |
| Pt11_On_AD314068-6 | Pt11 | on | non responder | 358660 | 0.5% | dropped |
| Pt11_Pre_AD153352-6 | Pt11 | pre | non responder | 343448 | 0.5% | 341663 |
| Pt13_On_AD314067-6 | Pt13 | on | non responder | 331887 | 0.6% | dropped |
| Pt16_On_AD167378-6 | Pt16 | on | unknown | 375797 | 0.3% | dropped |
| Pt17_On_E9261162-5 | Pt17 | on | non responder | 349229 | 0.3% | dropped |
| Pt17_Pre_E9047563-6 | Pt17 | pre | non responder | 342003 | 0.3% | 341018 |
| Pt18_On_E9261163-5 | Pt18 | on | responder | 363192 | 1.0% | dropped |
| Pt18_Pre_E9024732-6 | Pt18 | pre | responder | 388287 | 0.4% | 386705 |
| Pt1_On_AD174047-6 | Pt1 | on | non responder | 337859 | 0.6% | dropped |
| Pt1_Pre_AD101148-6 | Pt1 | pre | non responder | 359810 | 0.5% | 358168 |
| Pt23_On_AD486568-8 | Pt23 | on | unknown | 378578 | 0.4% | dropped |
| Pt23_Pre_AD313075-5 | Pt23 | pre | unknown | 342127 | 0.5% | 340390 |
| Pt24_Pre_AD436687-5 | Pt24 | pre | non responder | 415723 | 0.2% | 415054 |
| Pt26_On_AD467915-5 | Pt26 | on | stable disease | 318528 | 0.7% | dropped |
| Pt26_Pre_AD467789-6 | Pt26 | pre | stable disease | 314131 | 0.7% | 311995 |
| Pt27_On_AD467934-5 | Pt27 | on | non responder | 358415 | 0.4% | dropped |
| Pt27_Pre_AD453873-5 | Pt27 | pre | non responder | 390872 | 0.5% | 389085 |
| Pt28_On_AD167375-7 | Pt28 | on | non responder | 353550 | 0.4% | dropped |
| Pt28_Pre_AD297619-6 | Pt28 | pre | non responder | 349510 | 0.5% | 347893 |
| Pt29_Pre_AD497504-5 | Pt29 | pre | non responder | 356184 | 0.3% | 355194 |
| Pt2_On_AD174046-6 | Pt2 | on | stable disease | 339522 | 0.3% | dropped |
| Pt2_Pre_AD101150-6 | Pt2 | pre | stable disease | 336596 | 0.3% | 335506 |
| Pt30_On_AD505620-6 | Pt30 | on | responder | 364111 | 0.3% | dropped |
| Pt30_Pre_AD497503-5 | Pt30 | pre | responder | 388673 | 0.8% | 385608 |
| Pt31_On_AD467932-6 | Pt31 | on | non responder | 362260 | 0.2% | dropped |
| Pt31_Pre_AD453872-5 | Pt31 | pre | non responder | 376629 | 0.3% | 375612 |
| Pt32_On_E9414883-5 | Pt32 | on | non responder | 436662 | 0.4% | dropped |
| Pt34_On_AD485757-6 | Pt34 | on | responder | 399961 | 0.3% | dropped |
| Pt34_Pre_AD466985-6 | Pt34 | pre | responder | 396773 | 0.1% | 396231 |
| Pt35_On_AD485758-6 | Pt35 | on | responder | 359860 | 0.3% | dropped |
| Pt36_On_AD495182-6 | Pt36 | on | stable disease | 381795 | 0.2% | dropped |
| Pt36_Pre_AD467095-6 | Pt36 | pre | stable disease | 329493 | 0.3% | 328559 |
| Pt37_On_AD495183-5 | Pt37 | on | stable disease | 542559 | 0.2% | dropped |
| Pt37_Pre_AD502452-5 | Pt37 | pre | stable disease | 412271 | 0.4% | 410558 |
| Pt38_On_E9414881-5 | Pt38 | on | stable disease | 334642 | 0.4% | dropped |
| Pt38_Pre_E9200719-6 | Pt38 | pre | stable disease | 345621 | 0.3% | 344432 |
| Pt39_Pre_AD485899-5 | Pt39 | pre | non responder | 401641 | 0.4% | 400046 |
| Pt3_On_E9047638-6 | Pt3 | on | responder | 414785 | 0.7% | dropped |
| Pt3_Pre_E9024733-3 | Pt3 | pre | responder | 348727 | 0.9% | 345425 |
| Pt44_On_AD167376-6 | Pt44 | on | responder | 307197 | 0.2% | dropped |
| Pt44_Pre_AD467790-6 | Pt44 | pre | responder | 331402 | 0.4% | 330133 |
| Pt46_On_AD781834-6 | Pt46 | on | non responder | 424182 | 0.2% | dropped |
| Pt46_Pre_AD467096-6 | Pt46 | pre | non responder | 410124 | 0.2% | 409251 |
| Pt47_On_AD530367-6 | Pt47 | on | non responder | 318771 | 0.7% | dropped |
| Pt47_Pre_AD506073-6 | Pt47 | pre | non responder | 312410 | 0.9% | 309736 |
| Pt48_On_E9047631-6 | Pt48 | on | responder | 394589 | 0.2% | dropped |
| Pt48_Pre_E9047561-7 | Pt48 | pre | responder | 380782 | 0.2% | 379992 |
| Pt49_On_AD681976-5 | Pt49 | on | responder | 381418 | 0.3% | dropped |
| Pt49_Pre_AD667851-6 | Pt49 | pre | responder | 389428 | 0.3% | 388259 |
| Pt4_On_E9047643-7 | Pt4 | on | stable disease | 364208 | 0.5% | dropped |
| Pt4_Pre_E9021023-6 | Pt4 | pre | stable disease | 372813 | 0.4% | 371480 |
| Pt52_On_AD530365-6 | Pt52 | on | non responder | 341313 | 0.5% | dropped |
| Pt52_Pre_AD506075-6 | Pt52 | pre | non responder | 358061 | 0.2% | 357174 |
| Pt58_On_AE045812-10 | Pt58 | on | stable disease | 325087 | 0.6% | dropped |
| Pt59_Pre_AD823915-5 | Pt59 | pre | stable disease | 376797 | 0.3% | 375713 |
| Pt5_On_E9047635-6 | Pt5 | on | non responder | 345284 | 0.3% | dropped |
| Pt5_Pre_E9021022-6 | Pt5 | pre | non responder | 398561 | 0.5% | 396631 |
| Pt62_On_AD635728-5 | Pt62 | on | non responder | 376426 | 0.2% | dropped |
| Pt62_Pre_AD608303-5 | Pt62 | pre | non responder | 477137 | 0.6% | 474106 |
| Pt65_On_AD796996-5 | Pt65 | on | stable disease | 347168 | 0.5% | dropped |
| Pt65_Pre_AD793919-6 | Pt65 | pre | stable disease | 360459 | 0.3% | 359333 |
| Pt66_Pre_AD667850-6 | Pt66 | pre | non responder | 382816 | 0.7% | 380188 |
| Pt67_On_AD530366-6 | Pt67 | on | stable disease | 444264 | 0.1% | dropped |
| Pt67_Pre_AD506074-6 | Pt67 | pre | stable disease | 453998 | 0.1% | 453408 |
| Pt68_On_AD635729-6 | Pt68 | on | responder | 351981 | 0.4% | dropped |
| Pt69_On_AD635730-6 | Pt69 | on | responder | 435939 | 0.2% | dropped |
| Pt72_Pre_AD793922-5 | Pt72 | pre | responder | 349584 | 0.5% | 347938 |
| Pt76_Pre_AD667852-6 | Pt76 | pre | unknown | 424085 | 0.4% | 422573 |
| Pt77_On_AD733629-8 | Pt77 | on | stable disease | 367498 | 0.8% | dropped |
| Pt77_Pre_AD733591-7 | Pt77 | pre | stable disease | 383386 | 0.7% | 380818 |
| Pt78_On_AE148748-6 | Pt78 | on | non responder | 453049 | 0.1% | dropped |
| Pt78_Pre_AD467018-5 | Pt78 | pre | non responder | 482340 | 0.2% | 481289 |
| Pt79_On_AD733628-6 | Pt79 | on | stable disease | 337290 | 0.3% | dropped |
| Pt79_Pre_AD733587-5 | Pt79 | pre | stable disease | 356531 | 0.4% | 355114 |
| Pt80_On_AD467874-5 | Pt80 | on | non responder | 397900 | 0.8% | dropped |
| Pt81_On_AD681973-5 | Pt81 | on | non responder | 406253 | 0.3% | dropped |
| Pt82_On_AD125218-6 | Pt82 | on | stable disease | 375885 | 0.3% | dropped |
| Pt82_Pre_AD823914-8 | Pt82 | pre | stable disease | 366238 | 0.4% | 364615 |
| Pt84_On_AD495199-6 | Pt84 | on | non responder | 385632 | 0.2% | dropped |
| Pt84_Pre_AD486532-5 | Pt84 | pre | non responder | 380105 | 0.4% | 378499 |
| Pt85_On_AE070989-10 | Pt85 | on | non responder | 349353 | 0.4% | dropped |
| Pt85_Pre_AD486329-5 | Pt85 | pre | non responder | 363448 | 0.2% | 362729 |
| Pt87_On_AD495198-6 | Pt87 | on | stable disease | 360294 | 0.2% | dropped |
| Pt89_On_AE070987-5 | Pt89 | on | stable disease | 357324 | 0.3% | dropped |
| Pt89_Pre_AE070951-5 | Pt89 | pre | stable disease | 357262 | 0.4% | 355672 |
| Pt8_On_AD167380-7 | Pt8 | on | non responder | 379632 | 0.2% | dropped |
| Pt8_Pre_AD153354-6 | Pt8 | pre | non responder | 338068 | 0.6% | 336128 |
| Pt90_Pre_AD467873-6 | Pt90 | pre | non responder | 436299 | 0.3% | 434929 |
| Pt92_On_AE148750-5 | Pt92 | on | stable disease | 407243 | 0.3% | dropped |
| Pt92_Pre_AE134060-5 | Pt92 | pre | stable disease | 374340 | 0.5% | 372294 |
| Pt93_On_AE070988-5 | Pt93 | on | non responder | 336092 | 0.3% | dropped |
| Pt94_On_AE373242-6 | Pt94 | on | responder | 395475 | 0.2% | dropped |
| Pt94_Pre_AD732850-6 | Pt94 | pre | responder | 386942 | 0.3% | 385773 |
| Pt98_On_AE086717-6 | Pt98 | on | stable disease | 376199 | 0.3% | dropped |
| Pt98_Pre_AD733586-8 | Pt98 | pre | stable disease | 402148 | 0.3% | 400947 |
| Pt9_On_E9047644-7 | Pt9 | on | non responder | 311528 | 0.6% | dropped |
| Pt9_Pre_E9021024-6 | Pt9 | pre | non responder | 309192 | 0.6% | 307430 |
