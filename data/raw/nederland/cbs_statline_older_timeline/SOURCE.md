# CBS StatLine — population by nationality, country of birth and migration background, 1 January 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023

- **Publisher**: Centraal Bureau voor de Statistiek (CBS), StatLine (OData API https://opendata.cbs.nl/ODataApi/odata, no key; observations from
  https://opendata.cbs.nl/ODataFeed/odata/<table>/TypedDataSet).
- **Tables** (discontinued long series; each year published in that year's municipalities):
  - 84727NED — Bevolking; geslacht, leeftijd, nationaliteit, regio, 1 januari; 1995-2022
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/84727NED/table).
    Selection: Geslacht = T001038 (men and women), Leeftijd = 10000 (all ages), column Bevolking_1.
    Perioden = 2000JJ00, 2001JJ00, 2002JJ00, 2003JJ00, 2004JJ00, 2005JJ00, 2006JJ00, 2007JJ00, 2008JJ00, 2009JJ00, 2010JJ00, 2011JJ00, 2012JJ00, 2013JJ00, 2014JJ00, 2015JJ00, 2016JJ00, 2017JJ00, 2018JJ00, 2019JJ00, 2020JJ00, 2021JJ00, 2022JJ00.
  - 70648ned — Bevolking op 1 januari; leeftijd, geboorteland en regio; 1996-2023
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/70648ned/table).
    Selection: Leeftijd = 10000 (all ages), column MannenEnVrouwen_1 (men and women).
    Perioden = 2000JJ00, 2001JJ00, 2002JJ00, 2003JJ00, 2004JJ00, 2005JJ00, 2006JJ00, 2007JJ00, 2008JJ00, 2009JJ00, 2010JJ00, 2011JJ00, 2012JJ00, 2013JJ00, 2014JJ00, 2015JJ00, 2016JJ00, 2017JJ00, 2018JJ00, 2019JJ00, 2020JJ00, 2021JJ00, 2022JJ00, 2023JJ00.
  - 37713 — Bevolking; leeftijd, migratieachtergrond, geslacht, regio, 1 jan. 1996-2020
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/37713/table).
    Selection: Leeftijd = 10000 (all ages), column MannenEnVrouwen_1 (men and women, all generations).
    Perioden = 2000JJ00, 2001JJ00, 2002JJ00, 2003JJ00, 2004JJ00, 2005JJ00, 2006JJ00, 2007JJ00, 2008JJ00, 2009JJ00, 2010JJ00, 2011JJ00, 2012JJ00, 2013JJ00, 2014JJ00, 2015JJ00, 2016JJ00, 2017JJ00, 2018JJ00, 2019JJ00, 2020JJ00.
  - Observations are saved as served with `$select=RegioS,<category dimension>,Perioden,<value column>`.
  - All regions (the Netherlands, parts of the country, provinces, COROP regions and the
    municipalities of each year).
  - 70739ned — Gebieden; overzicht vanaf 1830 (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/70739ned/table):
    dimension RegioS only (each municipality's dated notes on mergers, border changes and name/code changes).
  - 03743eng, 37325eng, 03742eng — CBS English editions with the same category codes (English labels only).
- **Download date**: 2026-12-07
- **Reference dates**: 1 January of each year; population registered in the municipal population registers
  (GBA, now BRP).
- **Licence**: CC BY 4.0 (CBS open data, https://www.cbs.nl/en-gb/about-us/website/copyright). Raw files versioned.
- **Concepts** (CBS, until 2022): *migratieachtergrond* (migration background) is the country of birth of the
  person if born abroad (first generation, with at least one parent born abroad), otherwise the mother's country of
  birth, or the father's if the mother was born in the Netherlands (second generation); persons whose parents were
  both born in the Netherlands have a Dutch background (*Nederlandse achtergrond*). It was replaced in 2022 by
  *herkomstland* (used by the current table 85458NED), whose rule differs for persons born abroad to two parents
  born in the Netherlands.
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 1 January 2000 = its first position, Q125; nationality
  2016 and 2021 added for Q112.2, replacing
  the provincial 85644NED rows of `../cbs_statline_timeline/`); transform_cbs_netherlands_timeline_older.py.
- **Files** (SHA-256):
  - `84727NED.Nationaliteit.json` — b4f8447b6430a9a9d427a903490a014e287ddf25daaa712c14cb80f5186fb61a
  - `84727NED.RegioS.json` — e286291eda8d9a058021d308f20b880ad85c0f52c5a9453602ebe8e2cfcaf37a
  - `84727NED.CategoryGroups.json` — 8a5451b0d506f91e7dbdfcd26362b9049636fdd849c2b22cd2d46e2e736c912b
  - `84727NED.2000.data.json` — dddbec0d582d272f8452378c2f7efb8b3e209619c99260943eb42bc5274b7da8
  - `84727NED.2001.data.json` — 32e68188b838d8d2eecc0282af82ab2acbe8404ffac89390208fda5bb39f5f1c
  - `84727NED.2002.data.json` — 5945180607470b4e2295c48a7ce7110e4f8939a97e428bd3b021f91ab7bc8476
  - `84727NED.2003.data.json` — 71da8a5042ca4e7fd346dc14627758e99b3f435b71f8f241c6599634b8030e49
  - `84727NED.2004.data.json` — b9568ec0085f30f11bb130388159a71640ca431f5ec22fb77f63c4286737e366
  - `84727NED.2005.data.json` — 711014a4eafea1e8c02326ce419c641e6b27003e6c007d9cab6e1b38cbf74097
  - `84727NED.2006.data.json` — 448b538dc6dbb235cb46717d32b5dcc52f98d41938f2ab6a8ee18ee195b48e3a
  - `84727NED.2007.data.json` — b500b58232c359edffaeb5897eb1e27042edf442bb8d636ffbb3995519225a81
  - `84727NED.2008.data.json` — e282b8f677e406255be6f41cf50a7a44fef815c29a223f33d4401c6e4a1cc2b7
  - `84727NED.2009.data.json` — 3fe370fc120e46953ae66da7b67165d6d8e181ca6f86fce15f57958cecacc6e1
  - `84727NED.2010.data.json` — a69b47f60aec547eb1d34bc5b5bd11faaea53510d6549fd13391cfddf77c549f
  - `84727NED.2011.data.json` — 9ff30b4ae8a13d58d0a2cb3dc90d1c8f010dd176f948898ea013c64efffc00dc
  - `84727NED.2012.data.json` — 7b5c0443b9ea39cb6b92a6b55626df97d71949a26589625965f2cfd24f16a4f9
  - `84727NED.2013.data.json` — e44ee2d25420c5d5b6bd4cb5a40e68f8986c819e8452ce664085727dc889a129
  - `84727NED.2014.data.json` — c474fe25db3926a5697a84b413a1e723e804031c4676509077115a35a8e51ba1
  - `84727NED.2015.data.json` — 8c22e405e3953a086d239c8450ea5cd832274d965fe3432dbfddcb969895dd54
  - `84727NED.2016.data.json` — 0fe4cd16f70ceb42397c3493666f86d974604767f4464312e27c2eff6d48bea8
  - `84727NED.2017.data.json` — 91ec168ecf38dec2f7571ebb8119b827449eb85f037323870367a169500d4729
  - `84727NED.2018.data.json` — c530c0686fdf553d2ad89737ec4e042b0988c349032ae30e578e9b42cf3310d4
  - `84727NED.2019.data.json` — 67566917b5381bce7da7d2c385b862da6a5067505e9344b7af5936c8d007ada4
  - `84727NED.2020.data.json` — 6a78dfaf84b15fa891c71bc6176ef84a26da0af9a701b21c4d4f75277f9cf004
  - `84727NED.2021.data.json` — a7322523bf72f7ff01118454f2854cac8c655a93811d11107815ee09131fed83
  - `84727NED.2022.data.json` — 463aaf946e588e8265b3a253957908179354b4b0e2dce365879a870051278a04
  - `70648ned.Geboorteland.json` — 5e48fb32616318deeda2cb1aafb542877fee1c990e1943eb002ae5a7686cd28d
  - `70648ned.RegioS.json` — c909a72525320428eb23940d36b856207d06fcada433aa086c42e4735e5b8d7d
  - `70648ned.CategoryGroups.json` — fdadbbba8154a073c0a15eb4c314e8926ae56ddf19e05e0c9bd54240ebf8abfa
  - `70648ned.2000.data.json` — 7c07f5713fae56736629201a927901e933b168c5e64ac2da16a3b6472ee3c3bc
  - `70648ned.2001.data.json` — fa787a0cb945837f7a46d8b757e56a853f759e67e5f316d5a78e7ab2f7f8d606
  - `70648ned.2002.data.json` — e2e799774ae69dd822345c9cf9e28dc7d9819115cc42abb31837185fa56975e6
  - `70648ned.2003.data.json` — 2553befb2229f88948c38dc406276ade8f27de34e4a0e470e406a2b08421c99e
  - `70648ned.2004.data.json` — 03c92f95338c4f7a1e2db6c6c7f33e8e7818506a08e6d5d092aeae505b4acbeb
  - `70648ned.2005.data.json` — 3220e919f920590bc4ad531639b13bbe13dbe290f03a14aa5ae305614c91fbd0
  - `70648ned.2006.data.json` — 6e64512291980a80bd3e4eebb5a207508062244aab034e4fe014d0861a34b05f
  - `70648ned.2007.data.json` — a3c5f1601761710a8dd03cacd87711c7cc42080ce9c53782b11b1d09fdaa1b41
  - `70648ned.2008.data.json` — 60cee53b227a19c5cadf86a44c9493b95ec2a49e476a898ad8d0bec28ffa7a51
  - `70648ned.2009.data.json` — c4255bd03f9485fb95f85b93b175e4cab7e94dc6dda3a4b4a28b1b8c2ce5d88f
  - `70648ned.2010.data.json` — 6d2a0654bcc3d1c8a36099a49800ca665ef469d944d48f4c9bf6270357a24ee2
  - `70648ned.2011.data.json` — 99822ce5fc08658eeece0a6b322b57e50307e68bbcb4a7ad226a31e35c5bd6a7
  - `70648ned.2012.data.json` — 81aefbb7ed852e35e3028ff4893311a1aa2e2e163d691e36b26a3564b212382b
  - `70648ned.2013.data.json` — d1cd5245162cdf0822b6b3def2104bf32687a9b215af562212ccb08aff5ddc0a
  - `70648ned.2014.data.json` — f535262765cdc29a56f4a87ac46a2b1d57d9e35f01075f69e0ef6776bc571bb2
  - `70648ned.2015.data.json` — efddb9d59c2a9ef12768b5aa11395dea4e1e3fa47042900eb7f57a4bebf73ebe
  - `70648ned.2016.data.json` — 3ea229f69f508359c4f67c9d96523529790b66faccae60e5240d79c111d6f030
  - `70648ned.2017.data.json` — 7eebc378be4bdf756b43741c1890424c7cfd40905f91ffeddbd402be8bc8dc4a
  - `70648ned.2018.data.json` — d2b09e97e732fe82985b520971ca97e82bf5aacd04a2c2039755705d9c35e909
  - `70648ned.2019.data.json` — 58ead889d89be661f9c749c7ea2c988c03484d60f92d674bf8b12db5df64df78
  - `70648ned.2020.data.json` — ded73332f3ebef874a3b5fb5005778505e3ed512586052d696f5598a7e1e59a6
  - `70648ned.2021.data.json` — 50a0299956c43dd62c5da8abd54ad91a26d37a449113c7e017ff475b7b81d0e5
  - `70648ned.2022.data.json` — be3595343fa71151ca6b4f59a2838cf09a041e2e16e7dc08ed2afd171065417c
  - `70648ned.2023.data.json` — 3c2035dc5dca8ea52be64b4e6e4d7c582bce8a53a24cbf2c129411266faa4bab
  - `37713.Migratieachtergrond.json` — fb83f40bd8fbde81c986b1a1f8e1f7783269217424d7a3a9b7b6edb79ef6bb33
  - `37713.RegioS.json` — e7b9855c1d74840fa87b66c3e782c447e39a81b3a04d977e11e86c4c1cc7d028
  - `37713.CategoryGroups.json` — 59ba35b421ed23f00870de991ae245f834e150a74aa91277c57e0e55bb06d303
  - `37713.2000.data.json` — 8a5cd63bff9104676467c7ca8acb208a8696e9631c67e8fba4f50ac9b5c46260
  - `37713.2001.data.json` — 32355da7ee3461e416bea1b5465385b9dd7fa34e1edc7ae8d189cf9198e2968b
  - `37713.2002.data.json` — 182f5f813c477cb75b0001dc49ec07233ccd5bf0f871e3cc5ac8292815d678c1
  - `37713.2003.data.json` — 38749f4592f6f1878848c7c9ad69873a5bedb1b046f2326a751b315adb5f3b27
  - `37713.2004.data.json` — 684f164f53e28251a93974275a18d4149ae6e1d2332e1f00de43fb21b985e62a
  - `37713.2005.data.json` — 996c7e1a0d973559f3de7b810416cfb133844d8ac89b34db5fe3315be525839b
  - `37713.2006.data.json` — 0ed482852992959015a05e6d290fa73d93df0c8a0748f8d103bbae234f551507
  - `37713.2007.data.json` — 66fdcd02fc2811af26ecd068d07278883829f0803babbfa0a3e8ac6188467a7c
  - `37713.2008.data.json` — 8ae4e31322c40c7ddf72779aa7d3350c4cbd6dc564e6e35eb93fe6f438bc33e0
  - `37713.2009.data.json` — 00ce79217e9203905b3b31bd306522d9affee3a63574662b918313c2b39dbc0d
  - `37713.2010.data.json` — 85346692a01d9e003b4fc66a3b1db789c99a99df3103982c248b1ebbec2a3f78
  - `37713.2011.data.json` — b2ba6977fe9bf052e2fc27526723f02262ac9e02134894270fba853b53070fcd
  - `37713.2012.data.json` — 8cf039ddf7b7777dcdf6cc7a702145fac83e08af1e60f31df543c93b7a189226
  - `37713.2013.data.json` — e147091fdef8ce0dbb64e6f00e38c9de2769b8bc62565492a9bae48678a45fe4
  - `37713.2014.data.json` — c0e0075cbba8ad1ded2a8967bee4c99902a9fee6240d7ed3be0e41e3a9cbf0ab
  - `37713.2015.data.json` — 66edae44b02f7c001df93848f358e9be1bf8e3b42711943b3a1c8786d82289fe
  - `37713.2016.data.json` — 307ba8795c41006ca0d04c30b1059092b62408a59c8316f6135ac369ad21832a
  - `37713.2017.data.json` — 0b3ae86f1430267bc4afb6ae94425ff29fd3ba6046fe7a3b385697c721a00d84
  - `37713.2018.data.json` — 608bfaa3b5b5fc271fa07551bee24d89d431944e9cdaa4c61bd07e260c4ddc5d
  - `37713.2019.data.json` — 76fecee8c76aa96bc6fd94111a4dd046451fd9289368b30a7d5e4a5177c43212
  - `37713.2020.data.json` — 19b2e728059083bc6e070da25f9168beef3c8c893d242a2efd306900b82885a0
  - `70739ned.RegioS.json` — 3a0dcef16fbdfc9e0430dc06fa32373cca1f40994f6a1a0f0622d7719fda3b17
  - `03743eng.Nationality.json` — 3176dc40857cfb2d511fee26330a369310e0d64abff7ec51a75983c350cea03b
  - `37325eng.MigrationBackground.json` — 2fe3f19d759826ffac18eaf65f174f6672eb37437c2137cd85e733a6ea2876e5
  - `03742eng.CountryOfBirth.json` — 1856f2ee5d238b4deef81590f783c477e900e91ab7c3af33c49010d5d5f48bb1
