# Chamber of Deputies election 2023 — results by commune (Luxembourg)

- **Publisher**: Government of the Grand Duchy of Luxembourg (elections.public.lu), published on the national open data
  portal: dataset "Elections législatives 2023 (données officieuses)", https://data.public.lu/fr/datasets/elections-legislatives-2023-donnees-officieuses/
- **File**: `leg2023.xml` = https://download.data.public.lu/resources/elections-legislatives-2023-donnees-officieuses/20231009-102942/leg-2023-10-08-22-57-35-939.xml (1773573 bytes, SHA-256 0595fa20deded751629d9513a1283e759223e94479f2fc2f6e9ef582490ecbc6), XML of
  2023-10-08 22:57 with `typeResultat` OFFICIEUX (provisional count of all 739 polling stations).
- **Content**: per entity (country, the 4 constituencies, 13 cantons, 100 communes): registered voters, ballots
  (polling station and postal), and per list its total votes (`suffragesTotal` = list votes + preferential votes;
  every voter has as many votes as the constituency has seats: 23 Sud, 21 Centre, 9 Nord, 7 Est) and the share of
  the votes cast (`pourcentage`); the country also has weighted figures. The official general count is published
  only as PDF minutes ("Elections législatives 2023 (résultats officiels)").
- **Kind of source**: official election result (provisional count).
- **Reference date**: election of 8 October 2023.
- **Download date**: 2026-12-11
- **Licence**: Creative Commons CC0 (data.public.lu).
- **Reproduce**: `pipeline/download_lu_legislatives.py`, then `pipeline/transform_lu_legislatives.py`.
