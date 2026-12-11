# Destatis — territorial changes of the municipalities (Gebietsänderungen), 2001-2023

- **URL pattern**: https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Namens-Grenz-Aenderung/<YYYY>.xlsx
  (2009: `2009-inklusive-umstellung-januar.xlsx`, changes of 1 Jan 2009 with the regional key switch, and
  `2009-januar-dezmber.xlsx`, 2 Jan - 31 Dec 2009)
  (page "Namens-, Grenz- und Schlüsseländerungen bei Gemeinden",
  https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Namens-Grenz-Aenderung/namens-grenz-aenderung.html)
- **Publisher**: Statistisches Bundesamt (Destatis), Gemeindeverzeichnis-Informationssystem GV-ISys, "Daten aus dem
  Gemeindeverzeichnis — Gebietsänderungen vom 01.01. bis 31.12.<YYYY>".
- **Download date**: 2026-12-10
- **Licence / terms**: as the other GV-ISys publications (`../destatis_gv_population/SOURCE.md`): reproduction and
  distribution allowed with the source cited; source: Statistisches Bundesamt (Destatis).
- **Reference period**: changes effective from 1 January 2001 to 31 December 2023 (the LAU 2024 municipalities of
  GISCO are those of 31 December 2023).
- **Use**: chained by `pipeline/germany_territory.py` to rebuild the territory of older Kreise from LAU 2024
  municipalities (`config/historic_units/de.yaml`, `data/boundaries/sources/de_hist_lau.csv`) and to measure the
  people moved by partial transfers (territory notes).
- **Reproduce**: `pipeline/download_destatis_gebietsaenderungen.py`
- **Files** (bytes, SHA-256):
  - `2001.xlsx` (132814 bytes, 3ff76179e10f31ed32fef9d5a6c7fbda31099cf472187e036d7221754fffde6d)
  - `2002.xlsx` (154182 bytes, 3e93f74ef409849f77d3c2c910f0fb8b3e7fb326cd8a02f8da93ff4ac31bd66e)
  - `2003.xlsx` (126418 bytes, e2371cde4a0dd05ccac8a189ae6e4b1e7fff3044a4efd64e19a810cf4c19db00)
  - `2004.xlsx` (114969 bytes, d2df63807ac45647966fc86cae43d821fd0a3f140311c304d918b5bcc59e38b4)
  - `2005.xlsx` (182446 bytes, 73abd44ec193be7b4af6fcb61ce25c5ab17cba61ac00e25d599cd02b15f37d3c)
  - `2006.xlsx` (71815 bytes, ccaa31206b72e112ee05942bf80adcb5c354cf23091316d8de6320303da9e396)
  - `2007.xlsx` (149537 bytes, c804a435faba0e942ab03e469b9a4c48a2e37de88986c61f48d6ef6705028b8c)
  - `2008.xlsx` (146337 bytes, 0612593175a547a12b720a239bf7ed61de0635330bd40bd67159e19a5c4611a8)
  - `2009-inklusive-umstellung-januar.xlsx` (1032419 bytes, b2bb3d285d50185c3d26557617f944f957ce66497bdcc5c9ce7578bf5d454cfc)
  - `2009-januar-dezmber.xlsx` (81070 bytes, f7f3abd7d29be5ecd5ed63533a7c7fabe0bd74dbe407f3a31b136b3d19f3a8cc)
  - `2010.xlsx` (127278 bytes, 40900dc7b5fccd75f6eb64316b2b1a3d836c66aa719468ce6b4b53c94c40b9bc)
  - `2011.xlsx` (140042 bytes, ae641f3ef263ce625f6c6f0bb052631806396459fb90c9624b18386d846e9094)
  - `2012.xlsx` (74389 bytes, a7528f5e720009504348b599fea8e371dece4260b752adfc1d437df1d059267c)
  - `2013.xlsx` (63553 bytes, 363c9c68c62e0b01147d3535a9948255f5d2448af47fbc2ab21c236b0607c5ec)
  - `2014.xlsx` (78492 bytes, 5c22a1d74a30b6f8e47cd765a663b35fb24a5cece6edf164a7de89e97b3c7330)
  - `2015.xlsx` (54144 bytes, 3e8361490566f56750f5c09e777ec2590c0832687ef90990fa99abd21c6a6506)
  - `2016.xlsx` (59147 bytes, 301a0b72381d78ece5b3fe811fd29e7739258da55ebda9dacb1a0d2651f2b0b7)
  - `2017.xlsx` (56582 bytes, 28c73138d1eb3bb51cc0a5e7f70156a8e9af5ffe5bfda41e55162e651be2403d)
  - `2018.xlsx` (63981 bytes, feed05d436156410263306a7cb5e1d9ecc21595d748feb01d6d201477d4a7316)
  - `2019.xlsx` (502216 bytes, 98036b108325716700f766e43d244e1d63d24a16a92238edac190d0d67c24a2b)
  - `2020.xlsx` (92920 bytes, 56c630f05f9b1959222ae262d383b22a65f35b8dfaabf4eb08e70322fae742d4)
  - `2021.xlsx` (57697 bytes, e9bb5cad831f37e862768699cb9b00a270d33d64e9daaee751380bc6e342d9f2)
  - `2022.xlsx` (50933 bytes, ec43a011890a0dcf3ad4856843bfb67d59f6e8e181aae5785746bb402277c1cd)
  - `2023.xlsx` (50323 bytes, 510316a51230ee052c66a92ae71cdd94907f2c7267b7547768c7ab4712a8fdc8)
