# INE (Spain) — ECEPOV-2021, most frequent initial language (lengua inicial más frecuente)

- **Publisher**: Instituto Nacional de Estadística (INE), Spain.
- **Survey**: Encuesta de Características Esenciales de la Población y las Viviendas 2021 (ECEPOV-2021), a
  **sample survey** of the 2021 census programme. Figures are survey estimates (grossed up to the population).
- **Reference date**: 1 January 2021.
- **Variable**: "Lengua inicial más frecuente" (most frequent initial language). Each person is counted once: INE
  publishes single languages, the most frequent pairs (e.g. "Castellano y catalán") and "Otra" (all other answers),
  which add up to the published "Total" up to the rounding of a few persons. The languages listed differ by
  province/community; a few provincial cells are empty (not published): the transform keeps those people as one
  row, "Not published (suppressed cells: total minus published languages)", never split or estimated.
- **Tables** (INEbase index https://www.ine.es/dynt3/inebase/es/index.htm?padre=9008, table pages
  https://www.ine.es/jaxiT3/Tabla.htm?t=<id>):
  - 55485: whole of Spain;
  - 55528-55546: the 19 autonomous communities and cities (INE code order 01-19);
  - 55673-55724: the 52 provinces (INE code order 01-52).
  The titles of the index pages saved here (index_*.html) name the place of each table.
- **API**: https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/<id>?nult=1&tip=AM (series with metadata). INE's English edition keeps the Spanish
  language names; the English labels are plain translations (pipeline/transform_ine_spain_ecepov2021.py, EN_LABELS).
- **Download date**: 2026-12-09
- **Licence / reuse**: INE open data, reusable under INE's conditions of reuse
  (https://www.ine.es/dyngs/AYU/index.htm?cid=1304: free reuse citing INE as the source).
- **Files** (SHA-256):
  - `index_national.html` 629fca5d485f3b235828cee4cab295ffad9ea07f90ce79b6160b1cc80502e640
  - `index_communities.html` e4b131cab54a070648ea495b3371339479de5e9e052438f3405d9b34536fbb0b
  - `index_provinces.html` a6028560d09df563694c37c6c74f490806aafa421415f6cedd3b90a1b45516a3
  - `55485.json` 769d88e38911466e3cc1f1384188b5bd16b7ba0e3ed51ccbde2bef377bf22d54
  - `55528.json` ed2f8490691701b494916077dfb917d101a8610386696a7422e86491def3a7c0
  - `55529.json` f87f567134b0c1275741c90c298ed1eeb837f5ec1c9574921978d7b1940f8a55
  - `55530.json` a27ece85268d625f36daa87e052c9c66d5565ec312e8681dede9d217adc976c7
  - `55531.json` ec1f156dac2636a46438cf70454c15975c55ed1885f19a31a43fed9e2c2a5081
  - `55532.json` d1be8bddb50e6626e96fd2d29b2d141b15490d3c614ee21af260647a131c0e11
  - `55533.json` e38c974f58a27658b925f1c47dde261f9397c55ced2fba8cb8de3d7bf122a2f5
  - `55534.json` cf71f1eb4cdf3be772812a177265d577de0a3e67cf78e6f7156903fe18342d4e
  - `55535.json` b6bcffd64ba4a77a056484146ff603751423f44f78cd82568c095aac7554ad91
  - `55536.json` dfa5a69c11b56932de9ea583065ce822202eb79ddf2b23a5b62351c298270fed
  - `55537.json` e41b13a6f563ebffe4b87d391105ed1e6f7f5740052f81741e93a21ee8181a90
  - `55538.json` 10193c00e6e5a1a7a3a678a6b0abde71ae0eb7d686e03c713c86a43d2d5b7e24
  - `55539.json` 12870f0caaa382f5e58b6c66762ab4d5c46df0b98def8df4a1d31e62b160c858
  - `55540.json` 317606a87df103600266b8e21974c685bb5485bcc0228580d5e036213b7b76cd
  - `55541.json` c203d97515cf24ecb0805de66f03e43a1c33fb52e51e5c016223372dd69a1ead
  - `55542.json` 7579ea4dee766d1143d2323ebaca6e7b19a4668d62b9894feace2e17617df1bf
  - `55543.json` 1c9eb43e1fca1b41d575ff93e95c21a81c1c10e31c60f66e23c2c33c1294b8fe
  - `55544.json` 7cb528af15b7255e30228792175f8ee40de502eb4e51827bb730636ebbc499f1
  - `55545.json` 0158cbd1cae6bf7f968e6ae8fdb1bc42cef36964e32621110474e7931c5095dc
  - `55546.json` 92756ee1483059a1272d973c26eb7207d91ca824f977930f5b1d6857c7c82b41
  - `55673.json` 4bfb560ada3d8a6c435205e15d0c18a52fe80d6998089885ef64cfe037efc232
  - `55674.json` 2c80827088210b2e5c49b8763b1827014c042ec19c0dc46f7197f756243e168b
  - `55675.json` 1ece9dd699c7f7715673e5064990e3d5825e4c172cac84aa4f1392dd81dc649f
  - `55676.json` b0d95324b414ee2558a7068463bb0df86fe571ffbd5fa76158c856a68ffb497f
  - `55677.json` d8f785f6c388ac9e911d31d7f88ebcce144069c5815f619e0a9501222e329c53
  - `55678.json` b9a6e76d64d97f8c31e32fc445c0dd29f0e7644e6dd2195b820ebe567951da30
  - `55679.json` ec1f156dac2636a46438cf70454c15975c55ed1885f19a31a43fed9e2c2a5081
  - `55680.json` 84e3627350e3ba455cd7ad9ee6694cd65c43046f6b78310dbdeb91c3d21cf356
  - `55681.json` d62922cda4a5f6935f01d81d8d465cb9db049f074ec2b6a5da5e53bc875aa72d
  - `55682.json` 8c25f4d7ce45a17119218275eeea8bb942bd9be6319f3d166ff4f9706d14211b
  - `55683.json` e193ab8843f20439b7ba76947cc9a4c3fab46356eb8744052eb8946e597e18f5
  - `55684.json` 3680245b47cc0f0b51d8bc51b167254d145fe197f4d02a290afff9622782492c
  - `55685.json` bf5d554bf0d28718e8032f98e8d6ec95268f3d1b0efeea6472c3416a6a9c42b3
  - `55686.json` d4c5bcbb212722dceecfe4c097f7c752736d4e311455110aadccfa6c9ed805c8
  - `55687.json` 890fd491e637616703cfbd8680b5a4cd1229c7eccbadc739e9f74bd48d76df50
  - `55688.json` 63bf6c735a915d724b6dedc4038eb0d5246a4b2b2ab17853b0e5ebae6399dda2
  - `55689.json` 6d567923281ed548552352c35bb1c068b43f9ea702eedb1182cc062f6f3b04f6
  - `55690.json` dd2fb59ef6ba80e3fbdf92cd6a4a5fc9e083481cbd5d762bc1476c7b5e01cfc0
  - `55691.json` 278586ccc4cf379c5925e46a65e4debd49fb1c7feaba4719db92b2493175ab3b
  - `55692.json` d3b28aff610ee71096657610322a3c56600a51e56c3bf9435027771afea1936e
  - `55693.json` 6de896b8a113afeaa1c4517c5b23114a54c2c4d173f6a91afa63a66ef7e05010
  - `55694.json` 9c6690b1c34be466619e934224c1ae3588007e183dd807b13c72aa7b8feb3a42
  - `55695.json` 077b05d3391d78887ef07c4d27e5a0a59696c57b3727cc2ba4ef82432d88bc71
  - `55696.json` 3f5a943f910ae936a6c14b01b05276bebaf648cdbdebecce5542198986651be3
  - `55697.json` b4706a1d2c42c7644950815e525f60ddb47aedca4e10d1ac2e64969e3a4ff9b4
  - `55698.json` 7cb528af15b7255e30228792175f8ee40de502eb4e51827bb730636ebbc499f1
  - `55699.json` c7fbbc34f419b4f586eff83b6b8700168d3f1d11356fce3d3b84ffe012804744
  - `55700.json` 317606a87df103600266b8e21974c685bb5485bcc0228580d5e036213b7b76cd
  - `55701.json` 83ccfe4bc17c5d20f7c5497bc8d66b88063753b488c71bb6c0629d5b7b1e599c
  - `55702.json` c203d97515cf24ecb0805de66f03e43a1c33fb52e51e5c016223372dd69a1ead
  - `55703.json` 7579ea4dee766d1143d2323ebaca6e7b19a4668d62b9894feace2e17617df1bf
  - `55704.json` 5def86b390bcb5f090e1cda53b5407ebc50071f28bdfe23ce9bd7facdf0d753a
  - `55705.json` a27ece85268d625f36daa87e052c9c66d5565ec312e8681dede9d217adc976c7
  - `55706.json` 6022bcb13fafdf59ff6013a16fc58e270b3745dbcf571a384929cf19e3239c00
  - `55707.json` 530a3fa40a606755f394868f3701f22dd8c99d0273b9501cb61927d4df32cf04
  - `55708.json` da4d3b9fd3e5ebbef9d22db68b40c476f7a3a4d4f3d8dfa96b9b7390730ca4cf
  - `55709.json` fbb83b54a7020af81c59e4b80b581385215ef7a28067861fb4c90e3939948cc2
  - `55710.json` 1251c2f9c4954d91ff5237abf74835e01ac2aae07d6c0cf62c032b6132c95fec
  - `55711.json` e38c974f58a27658b925f1c47dde261f9397c55ced2fba8cb8de3d7bf122a2f5
  - `55712.json` d37181f797f5cf6b3241788dbe3b361e8c04a1b2120b6d2f9ab92d58f1e63970
  - `55713.json` 9e575c73b405f4f0d3e8e180509bb25ab12a0f8f4931c9c57da7e5702bb93d7f
  - `55714.json` fc87ca70b6e4762460039f891d8f46316e481bb6d00dabb6f0902b818204a915
  - `55715.json` 62a1af4cb4217b7e5e610efe8bfcd8500ec2f7228f1e3fffaac3d51fe72062e3
  - `55716.json` 649c7e837760c9dbf245515ae50bb3f3b70646ca701fa08ec012f55b49bed695
  - `55717.json` 439f80b589b2e129499b67fad8de76899da13c5ae91c407ac4f673749d25b9f0
  - `55718.json` b340145a7e8797304dfd5ab98dc3a136b3688da596666df341d800cad72b993f
  - `55719.json` 4203c59b95605cd676170cc047e7c63704cb12088c3c811758cb2eb00edc0d5b
  - `55720.json` 7a23dc486347df9658b1ccd740ec5337098876369e9fd8acae49058152d78a0a
  - `55721.json` cd954fc07de38e3285a8868947b6a49b393242676fe51143a929efd252222386
  - `55722.json` f2557e024956baeb684ffceaf9c7c135c4948e6b649bb7a9ea81c6f26027f5ea
  - `55723.json` 0158cbd1cae6bf7f968e6ae8fdb1bc42cef36964e32621110474e7931c5095dc
  - `55724.json` 92756ee1483059a1272d973c26eb7207d91ca824f977930f5b1d6857c7c82b41
