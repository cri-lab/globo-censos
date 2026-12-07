# STATEC Luxembourg — Census 2021, main language (RP2021 N°8 "Linguistic diversity on the rise")

- **Publisher**: STATEC (Institut national de la statistique et des études économiques du Grand-Duché de
  Luxembourg), with the University of Luxembourg (authors F. Fehlen, P. Gilles, L. Chauvel, I. Pigeron-Piroth,
  Y. Ferro, E. Le Bihan), series "Recensement de la population 2021 — Premiers résultats", N°8.
- **URL**: https://statistiques.public.lu/dam-assets/catalogue-publications/rp-2021/rp08-diversit-linguistique/rp08-02-02-en.pdf (listed on https://statistiques.public.lu/en/publications/series/rp-2021/2023/rp21-08-23.html)
- **Reference date**: census of 8 November 2021 (newest year); census of 1 February 2011 (timeline).
- **Download date**: 2026-12-07
- **Licence**: Creative Commons CC0 1.0 (STATEC portal legal notice, https://statistiques.public.lu/en/support/notice.html;
  STATEC asks reusers to cite it as the source). PDF versioned.
- **File**: `rp08-02-02-en.pdf` (3949077 bytes, SHA-256 fcc658c8ba9410b8c3dad2dcec5f041042642be59b1f29de0bab64f16cf2490f)
- **Content used**: Table 1 "Population by main language in 2021 and 2011" (page 4): number of people by main language
  ("Which language do you think in and know best?", one answer) — Luxembourgish, Portuguese, French, English, Italian,
  German, Other language — and the total of valid answers (563 092 in 2021, 476 614 in 2011). Non-answers (10.4 % of
  the 643 941 inhabitants in 2021) and "not old enough to speak" (2.2 %) are outside the table: shares are of the
  valid answers. Read by `pipeline/transform_statec_rp2021_language.py` -> `language/main_language`, Luxembourg as a
  whole (LU = LU00 = LU000). The 2021 figures are source `luxembourg/statec_rp2021_language`; the 2011 figures (timeline) are source
  `luxembourg/statec_rp2021_language_timeline`, read from this same file.
