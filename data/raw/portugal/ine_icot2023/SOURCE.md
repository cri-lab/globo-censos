# Statistics Portugal (INE) — ICOT 2023 survey: people aged 18 to 74 by self-declared ethnic group

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal).
- **Publication**: "Inquérito às Condições de Vida, Origens e Trajetórias da População Residente – 2023" (ICOT 2023),
  press release of 22 December 2023: https://www.ine.pt/xportal/xmain?xpid=INE&xpgid=ine_destaques&DESTAQUESdest_boui=625453580&DESTAQUESmodo=2 (Portuguese edition: add `&xlang=pt`).
  Table 1 rectified by INE on 21 June 2024 (marital status percentages only).
- **Table used**: Quadro 1 / Table 1 — "People aged 18 to 74, by Ethnic group and NUTS 2 region (NUTS 2013), ...,
  2023"; only the "Portugal" row (country level) is used, in thousands of persons.
- **Downloads**: `Quadros_ICOT2023_rev.xlsx` https://www.ine.pt/ngt_server/attachfileu.jsp?look_parentBoui=643800280&att_display=n&att_download=y; `Tables_ICOT2023_rev.xlsx` https://www.ine.pt/ngt_server/attachfileu.jsp?look_parentBoui=643800914&att_display=n&att_download=y
- **Download method**: on 2026-12-09 both workbooks were fetched from the links above with `curl`; the same
  requests from `requests` (download script) were then refused with a connection reset by the INE server, so the
  script is the reproducible route once the portal answers it again.
- **Download date**: 2026-12-09
- **Reference year**: 2023 (fieldwork January to August 2023).
- **Survey caveats** (INE's methodological note): sample survey of 35,035 dwellings (21,608 complete interviews), one
  person per dwelling; universe = residents aged 18 to 74; ethnic group is self-classification; results calibrated
  to the resident population estimates of 31 December 2022. Estimates carry a margin of error; cells of low
  reliability are flagged and cells above the quality threshold are suppressed ("x"), which is why only the
  country row is used. INE notes that due to rounding and non-response the total may differ from the sum of the
  groups (Portugal: total 7,585.0 thousand, groups 6,917.4 thousand).
- **Licence**: INE's terms of use of its portal, which ask for the source to be cited ("Fonte: INE"); the exact terms
  are to be confirmed (Phase 7). The figures are shown citing INE.
- **Files** (SHA-256):
  - `Quadros_ICOT2023_rev.xlsx` — d17021db663da905ee5f4523b170de745598456e551497b46ce2d3b52ff173c5
  - `Tables_ICOT2023_rev.xlsx` — 66652236bcf1387c30fe7de5ca99082d70a2ebe9bf0961e35f385b5aaf30aaa7
