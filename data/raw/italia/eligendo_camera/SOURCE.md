# Chamber of Deputies election 2022 — official results by comune (Ministero dell'Interno, Eligendo)

- **Publisher**: Ministero dell'Interno, Dipartimento per gli Affari Interni e Territoriali, Eligendo / archivio
  storico delle elezioni, open data (https://elezionistorico.interno.gov.it/), election of 25 September 2022.
- **Files**:
  - `camera-20220925.zip` (https://elezionistorico.interno.gov.it/daithome/documenti/opendata/camera/camera-20220925.zip); 1216091 bytes, SHA-256 dd8ede158ea3f7b0aae65024135a27e34ab9e959728df95f0e977cd56edf88ff
  - `Elenco-comuni-italiani.csv` (https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv); 1126843 bytes, SHA-256 57eaf945182fc64fa05f80f1a5fb2a84cff55ebde2af6e3947a731776e7809e0
  The zip holds `camera2022_Italia_LivComune.csv` (list votes in every comune of the 27 constituencies "Italia",
  by single-member college: large cities are split between colleges), `camera2022_VAosta_LivComune.csv` (Valle
  d'Aosta, single-member: votes per candidate and symbol), and the abroad constituency (`camera2022_Estero*`).
  `Elenco-comuni-italiani.csv` is ISTAT's list of comuni (codes and names; ISTAT, CC BY 3.0 IT).
- **Content**: final result. The national figure used is the one the ministry gives for the territory "Italia"
  (proportional list votes, Valle d'Aosta and abroad excluded: they are separate constituencies with other ballots);
  Valle d'Aosta's comuni are shown with their symbols as published.
- **Kind of source**: official election result.
- **Reference date**: election of 25 September 2022.
- **Download date**: 2026-12-10
- **Licence**: none stated on the Eligendo open-data pages; shown with citation ("Ministero dell'Interno -
  Eligendo"); the files are not versioned.
- **Reproduce**: `pipeline/download_eligendo_camera.py`, then `pipeline/transform_eligendo_camera.py`.
