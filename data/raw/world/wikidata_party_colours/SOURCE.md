# Party colours from Wikidata (reference file for the election mode)

Not map data: used only to paint each party of the election mode in the colour it is known by (user request
2026-12-10: "get the parties aligned with the colors that people link them with"), through
`pipeline/party_colours.py`; config/party_colours.yaml overrides single parties.

- **Publisher**: Wikidata (Wikimedia Foundation), SPARQL endpoint https://query.wikidata.org/sparql.
- **Query** (one per country): items of a party type (Q7278, Q2659904, Q1393724, Q22927613, Q6138528, Q1052584, or a subclass of one) with the country (P17) and a colour (P465),
  with their English label, short names (P1813), dissolution date (P576) and labels and aliases in the country's languages and English
  (see `pipeline/download_wikidata_party_colours.py`).
- **Files**:
  - `AT.csv`: 31 parties, SHA-256 a69085313a091438531fbada4cd30fe0ae41d6907fa5aadf0363a050d525af15
  - `BE.csv`: 34 parties, SHA-256 ac3fbb2ab8c43aad2c5bc24172650ab3fa184dd87c93ddd685ac850fc72766a5
  - `BG.csv`: 81 parties, SHA-256 645387ea0e4c53412bc6f9cc7ac26b6bb3382bcb385547b76a2f65b4ffc59800
  - `CH.csv`: 24 parties, SHA-256 17235ccf60ff60ac67e70a6970536e5be355a73c27b6d96a52135f2144af2da8
  - `CY.csv`: 18 parties, SHA-256 ca66c2385621e2222dcae879dc244074ba8cba3de68bbd49ce77a516db625aa5
  - `CZ.csv`: 106 parties, SHA-256 2fcab43063f27d72d6af26561fb9c92480d63e979e24e0900110827cd072c1c6
  - `DE.csv`: 52 parties, SHA-256 4282bd9d12aead50354fcc4d897e23e452606347b491bb4ca76ea494cf2ce3d3
  - `DK.csv`: 49 parties, SHA-256 240069325e5980ef9d6986766b6e558d1e7e8abcb57750196de7524d943a75b1
  - `EE.csv`: 25 parties, SHA-256 8a4049395a85710675dc70de8c12006669c50f6547af821b50d4a2b708799d4e
  - `ES.csv`: 503 parties, SHA-256 a52c7a17af34f73b9a377a55bfaadcefee88609a41bbc4e8eeeee242ddf281cf
  - `FI.csv`: 48 parties, SHA-256 2241a8de8baed06527e743f0288d50500ed911c60448bae9ae73337fc0c3f917
  - `FR.csv`: 137 parties, SHA-256 ce48fa068b2607c1ba4a30688ae02ed756a624daa781e9a510994154d98865fb
  - `GB.csv`: 254 parties, SHA-256 1b436d0f465ffd910c26a76903fd64e60b107c43cf9234a6320ce24ab9790c7e
  - `GR.csv`: 55 parties, SHA-256 a24e53b4860777be73f98759689986f75b08d6716c4ade3f082381edd1451558
  - `HR.csv`: 28 parties, SHA-256 04b7a72f8defd7fd9363de2a46e7f03a31d992bc5c676f11c00cf951a88a79f0
  - `HU.csv`: 34 parties, SHA-256 8f727ef5c55f1ef35b8e273e9f503c55659416de2f682a0e64ed191f64c93810
  - `IE.csv`: 89 parties, SHA-256 c1706bb95ec6374056df6c61f8b8e0455c5f436db08ef9f05b08bd1b9861b812
  - `IS.csv`: 28 parties, SHA-256 69064e640d85485d247c2953f48b384e636f90753b8820557ed81a5eac9b71af
  - `IT.csv`: 177 parties, SHA-256 a745a9b22402f381f3f54bd6bb70653ad3365920ada252c38fd9bf3922a23e91
  - `LT.csv`: 28 parties, SHA-256 9c766491680391bb79b42bad546bcaeb9ce5247145c6c4840cc78037143e5417
  - `LU.csv`: 23 parties, SHA-256 fbd0e33ece9e3ffef97d9d3a9bc5e94e63ef67f0bbc47935c5bbb1f88cccf83c
  - `LV.csv`: 41 parties, SHA-256 1c4d28fb85817b2856b1d08c8bb31b83fc569bb701e7fd4f9a7905a46a3afd5f
  - `MT.csv`: 13 parties, SHA-256 dfdd18a16d2a407cfe3d2e5202f16cf7d4f94cd5bf9c3447b0cdadbcd1433f71
  - `NL.csv`: 62 parties, SHA-256 459fe187f4712b167a9fe7d2c501287de88278fb19ed8045285671e0f37244a0
  - `NO.csv`: 25 parties, SHA-256 1be681f2675e43b41fa42d0894b833e4203a3986f121fd733dbd25fc26806fa9
  - `PL.csv`: 60 parties, SHA-256 d1f8cef745a40f3ce5f198d6d662a5c7cc45050f7ac7fd6ce8e0fc448cac1895
  - `PT.csv`: 49 parties, SHA-256 a967adfa24026ef927fbb1aa48365483fd637a9213e083896784ee2b26283bf7
  - `RO.csv`: 52 parties, SHA-256 a3ec8ddcdd1301068867003b49c73f3663595625a0a0fe0dc345595f0497c891
  - `SE.csv`: 49 parties, SHA-256 04b0075f5f45ba0a6c22dd6a26907d40c88f1a06a050d637cdea92ea828902bb
  - `SI.csv`: 36 parties, SHA-256 b00c33748e5a8cfe025ab906b5e4612df19576896e11ed61d3b7f288c452cc29
  - `SK.csv`: 41 parties, SHA-256 344839f19bbcb1568e85482cd38891d847e6f4df1e9230b3d60c01b59761a03d
  - `TR.csv`: 67 parties, SHA-256 18ac257c3d26205a53b2a5d576bc25cdfc67160a1ed55018b54b475ef60eee0d
- **Download date**: 2026-12-10
- **Licence**: CC0 1.0 (Wikidata structured data).
- **Reproduce**: `pipeline/download_wikidata_party_colours.py`.
