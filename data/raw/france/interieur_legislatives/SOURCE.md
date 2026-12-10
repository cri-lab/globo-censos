# Legislative election 2024, first round — official results by commune (Ministère de l'Intérieur)

- **Publisher**: Ministère de l'Intérieur et des Outre-mer, on data.gouv.fr: "Élections législatives des 30 juin et
  7 juillet 2024 - Résultats définitifs du 1er tour" (https://www.data.gouv.fr/datasets/elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-definitifs-du-1er-tour).
- **File**: `resultats-definitifs-par-communes.csv` (https://static.data.gouv.fr/resources/elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-definitifs-du-1er-tour/20240711-075056/resultats-definitifs-par-communes.csv); 77021713 bytes, SHA-256 853d7a396f17a1e94df17747e9ada3f439220113cd1b6bee686efbc292a6aad5.
- **Also**: `v_mvt_commune_2024.csv` (https://www.insee.fr/fr/statistiques/fichier/7766585/v_mvt_commune_2024.csv; 2014516 bytes, SHA-256 ac8f374f068908e6a83ffcaa2404eb122b666392c5aa2d58d89eabdd2d5888ba): INSEE,
  Code officiel géographique au 1er janvier 2024, changes of communes; Licence Ouverte 2.0 (INSEE). Used to place
  the few election rows listed under an old commune code (parts of communes voting in another département's
  constituency) in their LAU 2024 commune.
- **Content**: final first-round result: votes of every candidate in every commune, with the candidate's political
  "nuance" given by the ministry (RN, ENS, UG, LR...). The first round is the only one held everywhere: it is the
  national result by party as the ministry and EU-NED report it. French people abroad ("ZZ") and the overseas
  collectivities are part of the national total.
- **Kind of source**: official election result.
- **Reference date**: first round of 30 June 2024.
- **Download date**: 2026-12-10
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab), as stated on the dataset page; source "Ministère de
  l'Intérieur et des Outre-mer". The CSV is not versioned because of its size.
- **Reproduce**: `pipeline/download_interieur_legislatives.py`, then `pipeline/transform_interieur_legislatives.py`.
