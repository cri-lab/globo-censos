# Hungarian parliamentary election 2026 — party-list results (National Election Office)

- **Publisher**: Nemzeti Választási Iroda (National Election Office, NVI), results site of the election of the
  members of the National Assembly of 12 April 2026 (https://vtr.valasztas.hu/ogy2026).
- **Files**:
  - `ListasJkv.json`: https://vtr.valasztas.hu/ogy2026/data/05071600/szavossz/ListasJkv.json (81167 bytes, SHA-256 c1f73f53d60a7470341d31bb79f686f581a239850d550c5789a620e1443066af)
  - `ListakEsJeloltek.json`: https://vtr.valasztas.hu/ogy2026/data/04112100/ver/ListakEsJeloltek.json (298464 bytes, SHA-256 76f2956b2a8c80460f504965649766fc10761d05da19a60c041407dad73f3f8d)
  - `Szervezetek.json`: https://vtr.valasztas.hu/ogy2026/data/04112100/ver/Szervezetek.json (14501 bytes, SHA-256 856c02fb8b5337923f1e53b37c304d06d2b866c87f47c97a26904149c8aed6ed)
  - `Megyek.json`: https://vtr.valasztas.hu/ogy2026/data/04112100/ver/Megyek.json (875718 bytes, SHA-256 20cac87bd847e4f5b3f0e2b06826346d147e49474811d0446820bcd3fc39d48b)
- **Content**: final, legally binding party-list protocol ("jogerős"): votes per party list and national minority
  list for Hungary and each county (Budapest included). Postal votes of voters without a Hungarian address
  ("levélszavazat", cast from abroad) are counted in the national result only, and given apart per list.
- **Kind of source**: official election result.
- **Reference date**: election of 12 April 2026.
- **Download date**: 2026-12-10
- **Licence**: the information on the NVI website may be used freely without modification, citing the source
  (https://www.valasztas.hu/impresszum: "változtatás nélkül, a forrás megjelölésével szabadon felhasználhatók"). Raw files not versioned.
- **Reproduce**: `pipeline/download_nvi_ogy.py`, then `pipeline/transform_nvi_ogy.py`.
