# Welsh Government — Annual Population Survey: ability to speak Welsh by local authority and year (timeline 2001-2025)

- **Dataset page**: https://stats.gov.wales/en-GB/d11ca4b4-2cc5-4695-924b-54152498e316/start
- **Release**: https://www.gov.wales/welsh-language-data-annual-population-survey-july-2025-june-2026 (period July 2025 to June 2026, published 21 October 2026; next release, October 2025 to
  September 2026, announced for 20 January 2027)
- **API**: https://api.stats.gov.wales/v1/d11ca4b4-2cc5-4695-924b-54152498e316 (metadata) and https://api.stats.gov.wales/v1/d11ca4b4-2cc5-4695-924b-54152498e316/download/csv (data); StatsWales, no key.
- **Dataset**: "Annual Population Survey - Ability to speak Welsh by local authority and year"; people aged 3 or older who say they can / cannot speak Welsh, all aged 3 or older, as
  numbers and percentages, for the 22 local authorities and Wales, rolling years ending 31/12/2001 to 2026-06-30;
  designation "official"; revision published 2026-10-21T08:30:00.000Z; rounding applied: True.
- **Publisher**: Welsh Government (Welsh language statistics), from the ONS Annual Population Survey.
- **Download date**: 2026-12-08
- **Licence**: Open Government Licence v3.0 (GOV.WALES copyright statement, https://www.gov.wales/copyright-statement)
  — files versioned.
- **Reference periods used**: the years ending 31 December 2001 to 31 December 2025 (calendar years; year = that
  calendar year), one block per year. The year ending 30/06/2026 is the current figure of `uk/statswales_aps_welsh`
  and is not repeated here. Periods before 2020 publish no "Cannot speak Welsh" percentage: it is 100 minus the
  published "Can speak Welsh" percentage. For the year ending 31/12/2008, "All aged 3 or older" exceeds "can" +
  "cannot" (by 68,500 for Wales); the published percentages use "can" + "cannot" as their base in every period.
- **Notes**: weighted sample estimates; counts rounded to the nearest 100 (so "can" + "cannot" may differ slightly
  from "All aged 3 or older"); the percentages are published by the Welsh Government. The dataset's quality note says
  the Welsh Government considers the census the key source for the number of Welsh speakers, and that local
  authority estimates are less reliable. See pipeline/transform_statswales_aps_welsh_timeline.py (built with
  pipeline/transform_statswales_aps_welsh.py).
- **Raw files**: ../statswales_aps_welsh/ (not duplicated here)
- **Files**:
  - `speak_welsh.csv` (518174 bytes, SHA-256 df1f1b9763fa04fdfce24cf54a552341601e36c653c43787f355cfa51ee0e808)
  - `metadata.json` (19903 bytes, SHA-256 f9dc2a1392839c40048e1073b2eff25ebf1ba7de63d0e3299cadfe69e4cd0bc1)
