# Party families: ParlGov 2024 and Party Facts 2023 (reference files for the election mode)

Not map data: used only to colour the parties of the election mode by family (QUESTIONS.md Q164).

- **ParlGov 2024 Release**: Döring, Holger and Philip Manow. ParlGov 2024 Release, Harvard Dataverse,
  https://doi.org/10.7910/DVN/2VZ5ZC (version 1.0, released 2024-08-12). File `view_party.tab`: one row per
  party with its ParlGov party family (`family_name`).
- **Party Facts, Version 2023**: Bederke, Paul, Holger Döring and Sven Regel. Party Facts – Version 2023, Harvard
  Dataverse, https://doi.org/10.7910/DVN/TJINLQ (version 1.1, released 2023-12-15). File
  `external-parties.csv`: links between the party ids of other datasets (dataset_key "parlgov" -> dataset_party_id)
  and the Party Facts id (`partyfacts_id`), which EU-NED uses.
- **Files**:
  - `view_party.tab` (https://dataverse.harvard.edu/api/access/datafile/10437089?format=original); 258195 bytes, SHA-256 e8368a513046218aaa43301fa3db0073ad1f7e47ba25266e34f5b6acafd21371.
  - `codebook.md` (https://dataverse.harvard.edu/api/access/datafile/10437085); 106797 bytes, SHA-256 28865e9db51f3861b1b8e023664a66fc3aa4df0fee46a54e10e98f5e0197c895.
  - `external-parties.csv` (https://dataverse.harvard.edu/api/access/datafile/7675616); 9122082 bytes, SHA-256 b7c65b6ca6f7e8314cbb4d79c6187a6eb02633deafb5b7d98a9d35d10d0b11ee.
- **Download date**: 2026-12-10
- **Licence**: CC0 1.0 (both Dataverse records). `view_party.tab` and `codebook.md` are versioned;
  `external-parties.csv` (~9 MB) is not (regenerate with the download script).
- **Please cite**: Döring, H., & Regel, S. (2019). Party Facts: A database of political parties worldwide. Party
  Politics, 25(2), 97-109; Bederke, P., Döring, H., & Regel, S. Party Facts – Version 2023 (Dataverse); and the
  ParlGov 2024 Release above.
- **Reproduce**: `pipeline/download_euned_national.py`.
