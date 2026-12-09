# Political Regimes of the World Dataset, v.3.0 (Anckar & Fredriksson)

- **Authors**: Carsten Anckar and Cecilia Fredriksson (Åbo Akademi University).
- **Dataset**: "Political Regimes of the World Dataset, v.3.0", Harvard Dataverse, https://doi.org/10.7910/DVN/AK8NVX
  (Dataverse version 2.0, released 2025-05-16).
- **Files**:
  - `Anckarfredrikssonepsdatafinal3.0.xlsx` (https://dataverse.harvard.edu/api/access/datafile/11496289); 653471 bytes, SHA-256 bd471fcc13124383b6686a27a7fad8e94dcd9b3c7b7e6f70a1860e8af9a5b8a8.
  - `anckar-fredriksson3.0 codebook.pdf` (https://dataverse.harvard.edu/api/access/datafile/11496290); 674099 bytes, SHA-256 cc128d11b3270f8073ceea52dd2546fbc028a628d4111e982ebd9265ef0ae901.
- **Content**: one row per country and year, 1800-2024, for every country independent at any time since the Second
  World War. Variables used: `democracy` (0 autocracy, 1 democracy, 99 unclear), `monarchy` (democracies: 0 republic,
  1 monarchy, 2 hybrid) and `regimenarrowcat` (0 parliamentarism, 1 semi-presidentialism, 2 presidentialism,
  3 semi-monarchy, 4 single-party rule, 5 multi-party authoritarian rule, 6 personalist rule, 7 military rule,
  8 absolute monarchy, 9 monarchic oligarchy, 10 other oligarchy, 99 occupation, civil war or otherwise unclear),
  labelled as in the codebook.
- **Reference period**: calendar years 2000-2024 are used (the timeline starts in 2000); the newest is 2024.
- **Kind of source**: academic classification, not an official statistic (user decision 2026-12-09, QUESTIONS.md Q165).
- **Download date**: 2026-12-09
- **Licence**: CC0 1.0 (Dataverse record). Files versioned.
- **Please cite**: Anckar, Carsten and Fredriksson, Cecilia. Political Regimes of the World Dataset, v.3.0. Harvard
  Dataverse. https://doi.org/10.7910/DVN/AK8NVX
- **Reproduce**: `pipeline/download_prw_regimes.py`, then `pipeline/transform_prw_regimes.py` →
  `data/processed/*_prw_regimes.csv` (2024) and `data/processed/*_prw_regimes_timeline.csv` (2000-2023).
