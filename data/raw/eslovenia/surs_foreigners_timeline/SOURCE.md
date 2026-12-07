# SURS — foreigners by groups of citizenship, statistical and cohesion regions, older years

- **Tables**: 05E1018S "Foreigners by groups of citizenship, statistical regions, Slovenia, annually"
  (Slovenian: "Tujci po skupinah državljanstev, statistične regije, Slovenija, letno") and 05E1014S "Foreigners by
  groups of citizenship, cohesion regions, Slovenia, annually" ("Tujci po skupinah državljanstev, kohezijske
  regije, Slovenija, letno").
- **API**: SURS SiStat PxWeb v1, https://pxweb.stat.si/SiStatData/api/v1/{en|sl}/Data/{05E1018S|05E1014S}.px; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2; `<table>.notes.<lang>.px` = PC-Axis answer of the same selection for 2011, kept for the
  table notes).
- **Years**: 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025 (1 January; the tables start in 2011).
- **Download date**: 2026-12-07
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Coverage**: FOREIGN RESIDENTS ONLY (persons without Slovenian citizenship); Slovenian citizens are not in these
  tables and are never derived from another source (Q58.3).
- **Table notes** (in the .px files): citizens of Croatia are counted in "Former Yugoslavia" until 2013 and in
  "European Union" from 2014; citizens of the United Kingdom in "European Union" until 2020 and in "Other countries"
  from 2021. Statistical regions follow NUTS 3; "data on changes of individual statistical regions" are linked by
  SURS (https://www.stat.si/StatWeb/File/DocSysFile/9431/).
- **Region check tables** (same API, Slovenian `sl` edition, json-stat2, sex = total, age = total, every region):
  05C2002S "Population by sex and age, statistical regions, Slovenia, annually" (1 January of each year) and
  05C4004S "Population by large and 5-year age groups and sex, municipalities, Slovenia, half-yearly" (first
  half-year = 1 January): a statistical region of the year is today's region when its population equals the sum of
  the population of today's municipalities of that NUTS 3 unit (`<table>.<year>.sl.json`).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest year comes from `../surs_foreigners/`.
- **Files** (versioned; regenerate with `pipeline/download_surs_slovenia_timeline.py`):
  - `05E1018S.meta.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (1100 bytes, SHA-256 beb2f9b53852bc1ec24f0fd111003acf34c0cc9b54e1f703f3b2ab83a29d79c4)
  - `05E1018S.2011.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2011) (1656 bytes, SHA-256 03f7811e786217953b20e475233023704cf64e84159a8ec73aad1a8c58e91b81)
  - `05E1018S.2012.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2012) (1659 bytes, SHA-256 7a9d83438188650fec827262bcd05d2eaf4e728444d36ed018e6f349539b8628)
  - `05E1018S.2013.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2013) (1661 bytes, SHA-256 127012d7b4ea60ffaf6f92b9bc7afbf311f9c49f08d659963be7bed636858add)
  - `05E1018S.2014.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2014) (1664 bytes, SHA-256 b5b5280707298e135c716505aa936cb3d91596b9e8d876d9f4e73c1fa7ba9031)
  - `05E1018S.2015.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2015) (1668 bytes, SHA-256 e1e69fc15d6c735a40cdd8eaca13a1524983bf541f31214d4f155ba968ff2ea3)
  - `05E1018S.2016.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2016) (1670 bytes, SHA-256 96dd774820489c8b8ac85d9a031fe6c14cbace0d9694c314c05f9292f9721f1d)
  - `05E1018S.2017.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2017) (1673 bytes, SHA-256 9e791bbd4d64fba0f3738935f499c88bda12ac278fabcaf39ce421bc0a0c5bd8)
  - `05E1018S.2018.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2018) (1674 bytes, SHA-256 13c667046df248b9e67efdf6ba0b4955fb058feec904ad769f89268474e4a106)
  - `05E1018S.2019.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2019) (1679 bytes, SHA-256 314b132c5d2355ef80e845953afbdb0a05dc0ab6a06c2d85b592509a8638bf71)
  - `05E1018S.2020.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2020) (1680 bytes, SHA-256 dbe8f9a2144c9477e5cedcdb28d8fc830dcbd41ca9fad5a1d4fa800cb3844363)
  - `05E1018S.2021.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2021) (1684 bytes, SHA-256 f61e22ac68f8e946676bcf2a230fbef29811f93525aa6616139ab484ab15eea3)
  - `05E1018S.2022.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2022) (1684 bytes, SHA-256 e53d83252dc401f397d18cb7aefb7d11929ef92944cb75667273cde1c7a80c41)
  - `05E1018S.2023.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2023) (1685 bytes, SHA-256 b9bcf9d63f6070afdb45f87662db58b628ea4f2679d1d7884fe6f3033c224032)
  - `05E1018S.2024.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2024) (1687 bytes, SHA-256 2a8c69ba250beb7f265309f2c8dc6f2ecfcaa579dc6546baca92674fa6976bdb)
  - `05E1018S.2025.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2025) (1691 bytes, SHA-256 93b86abb875d33ea8f1b1d8f0c3a924ff0f1ba3356eaa14409d9b823d3e24bda)
  - `05E1018S.notes.en.px` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, px, 2011) (6542 bytes, SHA-256 35677714fea45d77cc8545ed4faccbe5ce6d714dfa48a44834fd0184a94ea2c4)
  - `05E1018S.meta.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (1106 bytes, SHA-256 d2dd2831f1a56f408a428059bef0b1077556300d9451b886079efa9b60400a63)
  - `05E1018S.2011.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2011) (1649 bytes, SHA-256 0158906fe365322e1206112314bad01c7cfeb536d064cb8f1d98503fe78f8095)
  - `05E1018S.2012.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2012) (1652 bytes, SHA-256 6f0a1eae37e4799a763eaf62b8c78d157a098d4bd876151c11f44df5ad570b8b)
  - `05E1018S.2013.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2013) (1654 bytes, SHA-256 a689e555597478cc4997fe2108694f0ef4aefe4f52db3dce835609062e81f117)
  - `05E1018S.2014.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2014) (1657 bytes, SHA-256 423e6fb30b528cad921ef08f02edd999a2390178284a5b3da51c60e7729d31d5)
  - `05E1018S.2015.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2015) (1661 bytes, SHA-256 559383473be71a421626b534e5f4210b8dc6648ff362af7ff6d4ab208d7e0b7d)
  - `05E1018S.2016.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2016) (1663 bytes, SHA-256 28616b0ab4a1e537e52777cfb7f7fd438ad8bd6acdeab846d77bf5f4fd57f67d)
  - `05E1018S.2017.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2017) (1666 bytes, SHA-256 39fc31a7162f44c654a9506925b230bdad93f3ddbd18420264c35059914ae7b3)
  - `05E1018S.2018.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2018) (1667 bytes, SHA-256 6378dd6b07da9b2f7f2e5159d6b2de16c4886482b02dd7ff92a9836a0c24c65e)
  - `05E1018S.2019.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2019) (1672 bytes, SHA-256 cc78458c69a05e63e7e1315082da395cdf3aba85d59b1d8a7f35cbb4d030acbe)
  - `05E1018S.2020.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2020) (1673 bytes, SHA-256 484cc7fa7aa5ff4c7a7f63e60881795a61e9fa046f8fbbdfbbae6befcde5e533)
  - `05E1018S.2021.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2021) (1677 bytes, SHA-256 37e8dc1b314666bfe31f193d2a4ed7b3f6c29234c2e0fedc6524b283476d3d00)
  - `05E1018S.2022.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2022) (1677 bytes, SHA-256 7e6e63266a14d4b48d66e68e6ad39c95886ab8e512654ea3458e7db5046f69e3)
  - `05E1018S.2023.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2023) (1678 bytes, SHA-256 fd298b7bb5ae2645027d502ada0e5c70db991b15919f433374a91d56503cbe24)
  - `05E1018S.2024.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2024) (1680 bytes, SHA-256 7ce58232e42938c0ec7e7bcefe0b08d7373a379bfc0d6bb286a82760a61b9b03)
  - `05E1018S.2025.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2025) (1684 bytes, SHA-256 c960ea6c9847572442de842b5fae4520a2cd2913ecb4481f25597874a9d47f15)
  - `05E1018S.notes.sl.px` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, px, 2011) (6542 bytes, SHA-256 35677714fea45d77cc8545ed4faccbe5ce6d714dfa48a44834fd0184a94ea2c4)
  - `05E1014S.meta.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (905 bytes, SHA-256 0f9c9c0a02edc45edfd86452d586cbd778c5402d5d1f2b0329177f839a56a25f)
  - `05E1014S.2011.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2011) (1213 bytes, SHA-256 20450f9dc2596fcb6bfb9c1628213d66f2adb43d578be69c02a89921ad709f33)
  - `05E1014S.2012.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2012) (1213 bytes, SHA-256 baa049f075c468883867721124539608cf296b8b3ef4ae9613e64037107629c4)
  - `05E1014S.2013.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2013) (1213 bytes, SHA-256 706fcf46f826546b75dd6d57cb30074068604f82a38645bb3e06084dd9dbdc14)
  - `05E1014S.2014.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2014) (1214 bytes, SHA-256 f9f584ecde5178efb4a15a81beadf052fbeb5c1b7cf5e4cda996b524feb71786)
  - `05E1014S.2015.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2015) (1215 bytes, SHA-256 809caf8c98e9b1a95187edbceb2c982a997612e8f8e355fbe9ea777e3a87a271)
  - `05E1014S.2016.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2016) (1215 bytes, SHA-256 b1ad30eb7db2dbf97188ff5091f4925d05e96d629c2bac19c81ebdc5b63f4582)
  - `05E1014S.2017.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2017) (1216 bytes, SHA-256 c2173fd0ad8c1b90d14c65415d3815e351585ae322665cdbfec326dcafeed759)
  - `05E1014S.2018.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2018) (1216 bytes, SHA-256 ddfe7ebc2f55e2dd2f743a3ad1f7a9c1892202a267f6f0becaa2adbe038180f8)
  - `05E1014S.2019.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2019) (1218 bytes, SHA-256 5fbabeff7748248a6a4b48e5a06b261b3a013dceb8226d84f34cc0ba858f4a63)
  - `05E1014S.2020.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2020) (1218 bytes, SHA-256 0acd5bb64b57fb7bb1c3ff46a476aefaad8945112f922d6ef97fe0dc2b0ec45e)
  - `05E1014S.2021.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2021) (1218 bytes, SHA-256 ee1b985d1d79ddad81695208756a1e5f83db674624621b074d6f7bc15bf1c752)
  - `05E1014S.2022.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2022) (1218 bytes, SHA-256 b51e50c0aa737c0b9a426f5d8cadf108dcfe362d35f6b77e803ca610573d49aa)
  - `05E1014S.2023.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2023) (1220 bytes, SHA-256 df24fdb85337ddf30b8e996163b5c7bf885fb907d3d185a16dd9a00c58c57a8c)
  - `05E1014S.2024.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2024) (1220 bytes, SHA-256 fb83fccf97ae77e6504991a9aecef7c158a1c66773f8bfb98c6944f9d6483a2e)
  - `05E1014S.2025.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2025) (1221 bytes, SHA-256 3ce41f1e0c1643f41f23e0431de78bc9d853f48e7c94618623e8ee7b9eaeed9b)
  - `05E1014S.notes.en.px` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, px, 2011) (5782 bytes, SHA-256 31d68cd80d1647b9e04369bb37d711b1bbe486a4ebfa5ab80b72659194541361)
  - `05E1014S.meta.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (914 bytes, SHA-256 b6be7ecdb48492bdd70f0ce811ce99e615435c0192e3506fa5ffa0cbd328f2c8)
  - `05E1014S.2011.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2011) (1209 bytes, SHA-256 58a2408bfe5a30479fafff2a9fe5e19462e24b6e0f56ef6155c707b8ace36aed)
  - `05E1014S.2012.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2012) (1209 bytes, SHA-256 c9b80371c4450dd0b4c1282ebf241a6cb1d055a193b63ebfd69bb3a72ec1a022)
  - `05E1014S.2013.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2013) (1209 bytes, SHA-256 cd1bcf7690cf2b98ed4656c43a53799b33e43a3bc5e0dfe45a51725cefa1319b)
  - `05E1014S.2014.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2014) (1210 bytes, SHA-256 d46ec968ade6f677cc12c7591bac6e07ee0ab5513b0ae0982fd3f03d85e99a3b)
  - `05E1014S.2015.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2015) (1211 bytes, SHA-256 a8e52c84fefcbe01871d076b15c878fa2b467ba85c9f21b60fc2c35f4b5a4026)
  - `05E1014S.2016.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2016) (1211 bytes, SHA-256 814cf46d05b24bf3eac5b7523343da4bc0794da225fbef410b11193baebdf59a)
  - `05E1014S.2017.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2017) (1212 bytes, SHA-256 1ca5cbc1161973b0d00e1bd57e20a2f5e150fd58440e9bc526ce16dcd89e1ced)
  - `05E1014S.2018.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2018) (1212 bytes, SHA-256 1936e513ed03b594435513a850b308ecca61587fc4b68832034d0627d141f00c)
  - `05E1014S.2019.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2019) (1214 bytes, SHA-256 f6811700d11dce408b7cefaadc772dd44c3613de6ca5d1b044d1e56b95704ef7)
  - `05E1014S.2020.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2020) (1214 bytes, SHA-256 f30aab93a0c72645e70406b0dfc8fe88108c6282b307755839fc083164570615)
  - `05E1014S.2021.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2021) (1214 bytes, SHA-256 624a1f8affac71e9dc053e17e5c1c1094fb1970eda4af6a6b4868806edd36bfa)
  - `05E1014S.2022.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2022) (1214 bytes, SHA-256 02b3ff73234834b952bc751cb2a0e5ee4cc4c2d985f933b2d8976c973285a840)
  - `05E1014S.2023.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2023) (1216 bytes, SHA-256 050d8e72065c08afd8784f7fb33a15422e7a72cea7b616c436dc1751766a8a35)
  - `05E1014S.2024.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2024) (1216 bytes, SHA-256 87936726ad5542973f7a54b73a9ddade7f02ddd6ccb697e02bb14debd4340b16)
  - `05E1014S.2025.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2025) (1217 bytes, SHA-256 c61d7a48f89f377265ff18c85d9f092969066d926652868305607ed282c156c9)
  - `05E1014S.notes.sl.px` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, px, 2011) (5782 bytes, SHA-256 31d68cd80d1647b9e04369bb37d711b1bbe486a4ebfa5ab80b72659194541361)
  - `05C2002S.2011.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2011) (1231 bytes, SHA-256 8fe9269aaa07ec9cec2af04f6161b1998080b83424b43f65de0a7e6f558e35ff)
  - `05C2002S.2012.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2012) (1231 bytes, SHA-256 9d4eb011c109353a83aa120307c4d3c51b2430f79e3337bcb6f7bb1a25546047)
  - `05C2002S.2013.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2013) (1231 bytes, SHA-256 ab41c8f3172771575d4f06d4bf0bf30d578fc0ec190242dcc80ac447d30ec172)
  - `05C2002S.2014.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2014) (1231 bytes, SHA-256 d800c0e92899538669a55b66b1c84224761d4d53d66d237d929c964a8f028a00)
  - `05C2002S.2015.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2015) (1231 bytes, SHA-256 a60dbbabf67464211bf7d3361acccfdd469667a2eb9552d3efa31dd4fe2b135e)
  - `05C2002S.2016.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2016) (1231 bytes, SHA-256 3ee3b1e7c28f2ce66055e9594efc04b6bebbb8d183145dc378811997573e8fda)
  - `05C2002S.2017.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2017) (1231 bytes, SHA-256 dfb81b76d7042bf0975e1edbd7e419e42eef8ae219f827a9c0874efb2026c1d9)
  - `05C2002S.2018.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2018) (1231 bytes, SHA-256 67c5fcbf44e7f791b58204a409d387ff3b815eedd8c01aa213259ef20a6d65df)
  - `05C2002S.2019.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2019) (1231 bytes, SHA-256 5d6f29b9bf94f4f56c18a72a83ea3b05e8a13e3de21ec8e0c0745f529c88c06c)
  - `05C2002S.2020.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2020) (1231 bytes, SHA-256 35ff74bef111f37630163c83ec94ba5a70e64877782f90a3b70d1512985f34ac)
  - `05C2002S.2021.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2021) (1231 bytes, SHA-256 c9897099df55fb2cd269a78eccf093843b230bc6929ac686da7f5fc79df20132)
  - `05C2002S.2022.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2022) (1231 bytes, SHA-256 8f47f3a8ea1c6c168e1da1f879161329415bcd287a3d08478bea2eaa087989f3)
  - `05C2002S.2023.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2023) (1231 bytes, SHA-256 957033ceacdb198d404e0aec295a462e8a0323eaa6d7dfb8a23d6fd6e5379086)
  - `05C2002S.2024.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2024) (1231 bytes, SHA-256 51426fd459f0306c4e40f94e3f510d7bbb42f17ec53fa128b5d977ef46b74e16)
  - `05C2002S.2025.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2025) (1231 bytes, SHA-256 f74c74aa7651da135c2596c1fb97e61d5a094bd2804f3cff6cc36a4342d10d89)
  - `05C4004S.2011.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2011H1) (7983 bytes, SHA-256 8b6785abb252253c4a25552df55403cc4ca932961e5c22664519eea336c3fdf9)
  - `05C4004S.2012.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2012H1) (7973 bytes, SHA-256 2d75befd30759631dea6782335d7d673534460108543cb5e50d26bf2cfd93ed0)
  - `05C4004S.2013.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2013H1) (7973 bytes, SHA-256 ebfd172b291b81c2a18e1b906d8df7383f8b4e2c1d118f0c3b68839b5a839ddd)
  - `05C4004S.2014.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2014H1) (7973 bytes, SHA-256 50636ad1f19280e770b9edfd8c6d4b30e451d2d9a3edb405aed4e903c7cb80ce)
  - `05C4004S.2015.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2015H1) (7955 bytes, SHA-256 b5ae0a3bdefa2260161c5ae375739472f78b3f4c83923682aaddcaf14eea71ae)
  - `05C4004S.2016.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2016H1) (7955 bytes, SHA-256 b49da26be15aee5b57a737d3961188105be058a0f137aa7cb6cefdd41a055c91)
  - `05C4004S.2017.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2017H1) (7955 bytes, SHA-256 dd0893ad645dfb9dd708b0e8c83e2327427295e73d7c8ad5c1a0dad5d0fe6c21)
  - `05C4004S.2018.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2018H1) (7955 bytes, SHA-256 a5cc898cd291145d1946e65fb906e176672f7751b3b0dce3a013e7c0854148e3)
  - `05C4004S.2019.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2019H1) (7955 bytes, SHA-256 7f83c704df1e7b9097ed4e4a8d16646b56a5c77bd655f4b0e9972b937ef6f5ee)
  - `05C4004S.2020.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2020H1) (7955 bytes, SHA-256 8a9948364c957cfb8bd709a64d789ad5575519ebb914330b5ffc5606f6ef2285)
  - `05C4004S.2021.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2021H1) (7955 bytes, SHA-256 b3db861e4495e84d924980552b193c4eca8e5275125a77263375ebbff235a276)
  - `05C4004S.2022.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2022H1) (7955 bytes, SHA-256 556cf875ac5c0e5512a87ab1ac58bbf01866d45afbee85c40f2aa6a7473e2a95)
  - `05C4004S.2023.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2023H1) (7955 bytes, SHA-256 163e3df0c0e41f69395affe705433d904756c4f0aef77574942f719793e1f892)
  - `05C4004S.2024.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2024H1) (7955 bytes, SHA-256 5e1dbb42acfa31f0be55da9b4379bcae3d8b2360fd4ae4d9e5fdcf6001a6883c)
  - `05C4004S.2025.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2025H1) (7955 bytes, SHA-256 66d3567da30ea184e1029acabf77be2f4c405115fa2b46b6bcb265dc4c23c21a)
