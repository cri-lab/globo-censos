# National Council election 2023 — results by party (Swiss Federal Statistical Office)

- **Publisher**: Federal Statistical Office (FSO / BFS), "Eidgenössische Wahlen 2023", opendata.swiss dataset
  `eidg-wahlen-2023` (https://opendata.swiss/de/dataset/eidg-wahlen-2023).
- **File**: `sd-t-17.02-NRW2023-parteien-appendix.csv` (https://ogd-static.voteinfo-app.ch/v4/ogd/sd-t-17.02-NRW2023-parteien-appendix.csv); 3143003 bytes, SHA-256 0cb54c29006396ee39d55019757240f9dd6736ed8b3c183e422e1aa5b67220d9. Semicolon-separated; lines in UTF-8 or Windows-1252.
- **Content**: National Council election of 22 October 2023, one row per area (Schweiz, Kanton, Gemeinde) and party
  group (FSO party groups, "Übrige" = other lists). Party strength (`partei_staerke`, %) for every area; for
  Switzerland and the cantons the FSO's notional voters (`fiktive_waehlende`: each voter's list votes divided by the
  number of seats of the canton, so that cantons with different seat numbers can be added up); for the communes the
  party (list) votes (`stimmen_partei`). Swiss citizens abroad are counted in their canton (pseudo-communes
  "<canton>-Ausland-CH", numbers 19xxx, which have no territory).
- **Kind of source**: official election result.
- **Reference date**: election of 22 October 2023.
- **Download date**: 2026-12-10
- **Licence**: opendata.swiss "Open use. Must provide the source." (https://opendata.swiss/terms-of-use#terms_by). Source: FSO, Eidgenössische Wahlen 2023.
- **Reproduce**: `pipeline/download_bfs_nrw.py`, then `pipeline/transform_bfs_nrw.py`.
