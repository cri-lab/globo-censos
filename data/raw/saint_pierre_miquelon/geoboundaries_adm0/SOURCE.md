# Saint-Pierre-et-Miquelon (territory outline) — geoBoundaries gbOpen SPM ADM0

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `SPM-ADM0-93230712`
  (1 units, year represented 2022, built Nov 02, 2026).
- **Origin of the geometry**: raster 2 polygon from Sentinel-2 10m Land Cover where Image Year = 2022 / exclude gridcode = 1 (water) / dissolve (https://env1.arcgis.com/arcgis/rest/services/Sentinel2_10m_LandCover/ImageServer); source data update Wed Dec 18 10:12:38 2024.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/SPM/ADM0/
- **Geometry file**: https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/SPM/ADM0/geoBoundaries-SPM-ADM0.geojson
- **Download date**: 2026-12-10
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0) as stated by geoBoundaries (licence source: https://livingatlas.arcgis.com/landcover/). Cited as
  "geoBoundaries (Sentinel-2 land cover, CC BY 4.0)".
- **Why this source**: GISCO NUTS/LAU do not cover Saint-Pierre-et-Miquelon (outside NUTS); PROGRESS.md Phase 0b R5
  allows geoBoundaries, citing its origin, where no official geometry is used. Drawn as one unit (exact sum of the
  INSEE census figures of its two communes).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_spm_territory.py`):
  - `geoBoundaries-SPM-ADM0.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/SPM/ADM0/ (2211 bytes, SHA-256 e51f3e4ebb02b944b5851870323734696490ebbf4c5c7a0da4fd275c4c013314)
  - `geoBoundaries-SPM-ADM0.geojson` — https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/SPM/ADM0/geoBoundaries-SPM-ADM0.geojson (521278 bytes, SHA-256 d1a17c141e85c0f05bf165f9c6daeaae18f97f361d6e4cd1088eab0a716de271)
- **Transform**: `pipeline/transform_boundaries_spm_territory.py` -> `data/boundaries/PMADM2022.*`.
