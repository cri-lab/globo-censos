# INSEE — Recensement de la population 2023: overseas collectivities (Saint-Pierre-et-Miquelon)

- **Pages**: https://www.insee.fr/fr/information/2409270 («Résultats statistiques des collectivités d'outre-mer»); files listed on
  https://www.insee.fr/fr/statistiques/9005391 («Nationalité en 2023», collectivités d'outre-mer) and
  https://www.insee.fr/fr/statistiques/9005340 («Immigration en 2023», collectivités d'outre-mer), published
  25 June 2026. Files: `https://www.insee.fr/fr/statistiques/fichier/<page id>/<file>`.
- **Download date**: 2026-12-10
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab); source: Insee, Recensement de la population 2023,
  exploitation principale.
- **Reference date**: 1 January 2023; values are weighted census estimates (not integers).
- **Geography**: communes 97501 Miquelon-Langlade and 97502 Saint-Pierre (Saint-Pierre-et-Miquelon), 97701
  Saint-Barthélemy, 97801 Saint-Martin (GEO_OBJECT = COM).
- **Datasets** (long layout: GEO, GEO_OBJECT, AGE, SEX, OBS_VALUE; same codes as the national files of
  `data/raw/france/insee_rp2023`, whose `*.range.json` code lists give the labels):
  - `TD_NAT_AGESEX_PRINC_COM_2023` (NAT1): NATIONALITY_TYPE 100 = foreign, 250 = French.
  - `TD_IMMI_AGESEXEMPSTA_PRINC_COM_2023` (IMG1A/IMG2A): IMMI 0 = non-immigrant, 1 = immigrant (born abroad as a
    foreigner, INSEE definition).
- **Files** (SHA-256):
  - `TD_NAT_AGESEX_PRINC_COM_2023.parquet` (6103 bytes, e8f3be5613b504877830d39685c5091a24bc5047cff8ca10a6391d6ac17429e1)
  - `TD_IMMI_AGESEXEMPSTA_PRINC_COM_2023.parquet` (11720 bytes, 27dcfe539ace0a9dc86b50314c03c235b4e31397690cc88fc014c19a760697f6)
- **Reproduce**: `pipeline/download_insee_rp2023_com.py`; transform `pipeline/transform_insee_rp2023_spm.py`.
