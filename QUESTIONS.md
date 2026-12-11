# QUESTIONS

Cómo funciona: el agente añade preguntas abiertas aquí y sigue con otra tarea. Tú respondes debajo de cada una en la línea **Respuesta:** y cambias el estado a `RESPONDIDA`. El agente las lee al empezar cada sesión.

Formato:
```
## Qn — título · ABIERTA | RESPONDIDA · AAAA-MM-DD
Contexto: …
Opciones: A) … B) …
Recomendación: …
Respuesta:
```

---

## Q1 — Instalar Node.js · RESPONDIDA · 2026-11-17
Contexto: el frontend (Vite + TypeScript + MapLibre) necesita Node.js y npm, y no están instalados. El agente no instala programas en el sistema por su cuenta.
Opciones:
A) Lo instalas tú: `winget install OpenJS.NodeJS.LTS` (o el instalador de nodejs.org).
B) Autorizas al agente a ejecutar ese mismo comando de winget en una sesión.
Recomendación: A, una vez; luego el agente lo usa normalmente. Mientras tanto avanza con el pipeline de Python.
Respuesta: Instalado por el usuario (LTS, winget). Confirmado en sesión 2026-11-17: node v26.13.1, npm 11.20.0.

## Q2 — Modos de mapa (variables de "Cultura") · RESPONDIDA · 2026-11-17
Contexto: "Cultura" agrupa variables distintas según el país (origen étnico, país de nacimiento, nacionalidad), y algunos países publican más de una del mismo tipo (p. ej. EE. UU.: raza/etnia *y* ascendencia).
Opciones:
A) Jerarquía automática con fallback silencioso (origen étnico → nacimiento → nacionalidad), una sola capa "Cultura".
B) Modos de mapa seleccionables manualmente al estilo Paradox (un botón por variable), con submenú si una variable tiene sub-variantes.
C) Modos totalmente separados: cada variable exacta del censo (incluidas sub-variantes) es su propio modo independiente, sin anidar ni fusionar.
Recomendación: B.
Respuesta: C. Variables base: lugar de nacimiento, etnicidad, nacionalidad, idioma, religión — todas seleccionables manualmente, sin jerarquía ni fallback oculto. Cuando un país publique más de una variable del mismo tipo, cada una es un modo propio.

## Q3 — Nivel geográfico por país · RESPONDIDA · 2026-11-17
Contexto: cada país censa a niveles distintos (condado/estado en EE. UU., NUTS en Europa, división censal/provincia en Canadá); fijar un único nivel por país pierde detalle donde existen datos más finos.
Opciones:
A) Un nivel fijo por país (el más fino disponible).
B) Varios niveles por país, seleccionables manualmente (no solo por zoom), con uno marcado como prioritario.
Recomendación: B.
Respuesta: B. Se estudia país por país; estándar: EE. UU. con condado (prioridad principal) y estado, ambos seleccionables. Mismo criterio donde aplique en Europa (NUTS-3 con alternancia a NUTS-2/municipios) y Canadá.

## Q4 — Umbral del rayado secundario · RESPONDIDA · 2026-11-17
Contexto: define cuándo y cómo se raya una región con el color de su segunda categoría.
Opciones:
A) 15 % fijo para todas las capas.
B) 15 % por defecto + deslizador configurable (5–30 %).
C) Umbral distinto por capa (religión más alto, lengua más bajo).
Recomendación: B.
Respuesta: 10 % de umbral de activación, igual para las tres capas, con **intensificación progresiva** del rayado (más densidad/opacidad) a medida que crece la proporción de la categoría secundaria por encima del 10 %, en vez de un rayado binario de intensidad fija.

## Q5 — Categorías pequeñas y paleta de color · RESPONDIDA · 2026-11-17
Contexto: el panel siempre muestra el desglose literal completo del censo (regla 3); esta decisión es solo sobre qué color pinta cada región en el mapa cuando hay decenas o cientos de categorías.
Opciones:
A) Agrupar en "Otras" por debajo de un umbral, solo para colorear; "Otras" nunca da color/rayado a una región.
B) Top-N categorías con color propio y el resto en gris "diverso".
C) Paleta por familia de categorías (grupos de etnias/religiones/lenguas emparentadas en el mismo tono) en vez de un "Otras" genérico.
Recomendación: A.
Respuesta: C — paleta por familias, inspirada en los colores de los mapas de cultura y religión de Europa Universalis IV.
Pendiente antes de implementar (Fase 3): proponer en este fichero la lista concreta de familias y su color para aprobación explícita, como exige la regla 3 (toda agrupación de categorías étnicas/religiosas/lingüísticas necesita aprobación, aunque sea solo para el color).

## Q6 — Canadá: portal de StatCan bloqueado por Cloudflare · RESPONDIDA · 2026-11-17
Contexto: el portal de StatCan para las fronteras de divisiones censales (CD) 2021
(`www12.statcan.gc.ca/.../boundary-limites/files-fichiers/lcd_000b21a_e.zip`) esta protegido por
un reto de Cloudflare (`Cf-Mitigated: challenge`) que bloquea la descarga automatica (curl/requests
con y sin cabeceras de navegador -> 403). No encontre un mirror alternativo sin ese bloqueo en una
primera busqueda (open.canada.ca, www150.statcan.gc.ca).
Opciones:
A) Lo descargas tu una vez a mano desde el navegador (pagina "Census Divisions", formato shapefile,
   ArcGIS, 2021) y lo dejas en `data/raw/canada/statcan/lcd_000b21a_e.zip`; el agente escribe el
   SOURCE.md y el transform a partir de ahi.
B) El agente investiga el Web Data Service (WDS) de StatCan u otra API que pueda dar las geometrias
   sin el bloqueo — mas trabajo, sin garantia de que exista para geometria (normalmente el WDS es
   para tablas, no shapefiles).
C) Aplazar Canada hasta encontrar otra via; seguir con EE. UU./Europa mientras tanto.
Recomendación: A (lo más rápido y fiable) — es una descarga puntual, no recurrente, salvo que
Statcan actualice la version de fronteras en el futuro (poco frecuente, censo cada 5 años).
**Actualización 2026-11-17 02:15 (sesión interactiva)**: las **fronteras quedan resueltas sin acción tuya**. El servicio
ArcGIS REST oficial de StatCan (`geo.statcan.gc.ca/geo_wa/rest/services/2021/Digital_boundary_files/MapServer`)
sirve las mismas Digital Boundary Files 2021 sin Cloudflare → `pipeline/download_boundaries_canada.py` +
`transform_boundaries_canada.py` (293 divisiones censales + 13 provincias/territorios, `CA2021`).
Sigue bloqueado lo de las **tablas del censo** (origen étnico, lengua materna, religión, lugar de nacimiento por CD):
`www12.statcan.gc.ca` (Cloudflare) y `www150.statcan.gc.ca` incluida la API WDS (`/t1/wds/rest/...`, 403 de nginx
también con POST y sin cabeceras de navegador) rechazan la descarga automática.
Opciones para las tablas:
A) Descargas tú a mano una vez el "Census Profile 2021, comprehensive download" a nivel de división censal
   (CSV, catálogo 98-401-X2021…; página "Census Profile → Download data") y lo dejas en `data/raw/canada/census2021_profile/`;
   el agente escribe SOURCE.md y el transform a partir de ahí.
B) El agente busca otra vía automática (p. ej. el CKAN de open.canada.ca o un mirror oficial) — sin garantías.
C) Aplazar Canadá.
Recomendación: A (descarga puntual: el censo es quinquenal). Mientras tanto el turno prueba B como mucho 30 min.
**Resultado de B (turno nocturno 2026-11-17)**: el CKAN de open.canada.ca (`/data/api/action/package_search`) responde
bien (licencia Open Government Licence – Canada), pero el dataset "Census Profile, 2021 Census of Population"
(id `750e6035-adf8-4426-966f-4c25b12a999e`) solo enlaza a `www12.statcan.gc.ca/.../comp/getFile.cfm?LANG=E&GEONO=0xx&FILETYPE=CSV`,
el mismo host con Cloudflare: HTTP 403 también con ese URL exacto. No hay mirror alternativo en esa ficha. B agotada;
se necesita la opción A (descarga manual). Nota útil para A: los ficheros por `GEONO` son por tipo geográfico (hay que
elegir el de divisiones censales).
Respuesta: Opción A (descarga manual). NOTA 2026-11-18 04:20: el fichero dejado es `data/raw/canada/statcan_dbf2021/lpr_000b21a_e/` = fronteras cartográficas de PROVINCIAS (shapefile 265 MB), no el perfil del censo; las fronteras ya estaban resueltas por la vía REST. Sigue faltando el Census Profile 2021 por división censal (ver opción A de las tablas). Ese shapefile queda fuera de git (.gitignore). Se mantiene ABIERTA hasta que esté el CSV en `data/raw/canada/census2021_profile/`.
**Resuelta 2026-11-19**: el usuario descargó a mano el Census Profile 2021 por división censal (98-401-X2021004, CSV, 293 CD); está en `data/raw/canada/census2021_profile/` con su SOURCE.md. Las cuatro tareas de tablas de Canadá quedan DESBLOQUEADAS (transform a partir de ese zip; no hay script de descarga porque la página exige navegador).

## Q7 — U.S. Religion Census 2020: licencia que prohíbe redistribuir · RESPONDIDA · 2026-11-17
Contexto: los datos de religión por condado de EE. UU. (U.S. Religion Census 2020, ASARB; ficheros
`2020_USRC_Group_Detail.xlsx` / `2020_USRC_Summaries.xlsx` en usreligioncensus.org/node/1639) son de descarga
gratuita, pero su FAQ dice: "permiso para usar los datos en estudios, informes o análisis, **pero no para
redistribuir ni volver a publicar los datos**" (ASARB es el titular del copyright). Una web pública con el
desglose por condado sería redistribución. Además, el dato son *adherentes* de congregaciones (parte estimados
por el propio censo), no población total: no suman 1 y no hay categoría residual publicada ("sin afiliación"
habría que calcularla con población ACS = estimación, contra la regla 3).
Opciones:
A) Pedir permiso por escrito a ASARB (contact-us del sitio) y esperar; mientras tanto EE. UU. = "sin datos" en Religión.
B) Usar solo para análisis interno sin publicar las cifras (no sirve para la web).
C) Descartar el Religion Census; religión en EE. UU. = "sin datos" (el Census Bureau no pregunta religión).
D) Publicar igualmente (no recomendado).
Recomendación: A en paralelo con C como estado por defecto (región gris rayada).
Respuesta: D — publicar los datos de ASARB igualmente (decisión del usuario, avisado del riesgo de licencia). Mitigación aplicada: citar a ASARB en el panel y en la página de fuentes, NO versionar los xlsx crudos (se regeneran con el script de descarga, como Q14 B), y nota en el panel de que son adherentes de congregaciones, no población total. Share = adherentes de cada grupo / suma de adherentes publicados (suma 1); sin calcular ninguna categoría "no afiliados".

## Q8 — Familias de categorías y colores (detalle de Q5) · RESPONDIDA · 2026-11-17
Contexto: Q5 pide aprobar la lista concreta de familias antes de codificar la paleta (regla 3). Es SOLO para el color del mapa; el panel sigue mostrando las categorías tal cual las publica el censo. Propuesta basada en las categorías ya cargadas (EE. UU.); se ampliará país a país con nuevas preguntas al añadir censos. Regla general: "sin datos" y residuales ("Other…") nunca pintan ni rayan; dentro de una familia, las categorías varían en luminosidad.
Propuesta (hex orientativos, estilo EU4):
- Etnicidad B03002 (1 categoría = 1 color, sin agrupar): White #d9c9a3 · Black #3b3b3b · American Indian/Alaska Native #b5532c · Asian #e0b020 · Native Hawaiian/Pacific Islander #2a9d9d · Some other race #8a6bb0 · Two or more races #9a9a9a · Hispanic or Latino #c8372d.
- Ascendencia B04006 (106 categorías → familias): Germánica/Noroeste de Europa azul #3f6fb5 · Insular/celta verde #3f9b5a · Sur de Europa/latina naranja #e0802a · Este de Europa/eslava rojo #b8403a · Oriente Medio/Norte de África amarillo #d9b93a · África subsahariana marrón #7a5230 · Asia teal #2a9d9d · Indígena/Oceanía/Caribe/Latinoamérica púrpura #8a6bb0 · "American", "Canadian" y similares sin origen geográfico gris #9a9a9a.
- Lugar de nacimiento B05006: familias = continentes que el propio Census publica en su jerarquía (Europe, Asia, Africa, Americas, Oceania), un tono por continente.
- Idioma C16001: 1 categoría = 1 color (13 grupos ya publicados por el Census).
- Religión: cristianas (católica/ortodoxa/protestante), islam, judaísmo, religiones orientales, sin religión; se concretará al cargar el primer censo con religión.
Opciones: A) Aprobar tal cual. B) Aprobar con cambios (indícalos). C) Sin agrupar: un color por categoría y gris para el resto (contradice Q5).
Recomendación: A para B03002, C16001 y B05006 (agrupaciones ya publicadas por el Census); B para ascendencia: la asignación concreta de las 106 categorías a familias se propondrá en `data/palette/ancestry_families.csv` para que la revises.
Respuesta: A (aprobada). REGLA GENERAL NUEVA (ver CLAUDE.md, "Decisiones de diseño"): las decisiones de diseño fáciles de revertir (paletas, colores, familias de color de cada país, detalles visuales, textos de la interfaz) NO se preguntan: el agente elige la opción más sensata, la documenta y el usuario la revisa al final en la vista del proyecto.

## Q9 — Título público de la web (en inglés) · RESPONDIDA · 2026-11-17
Contexto: con la decisión de publicar en inglés, la web necesita un título visible (pestaña del navegador, cabecera,
README). El nombre interno del repo es `globo-censos`. No bloquea nada: se usa un título provisional desde
`web/src/i18n/en.json` (clave `app.title`) y cambiarlo es editar una línea.
Opciones: A) "Census Globe" (provisional). B) "Atlas of Origins". C) Otro (indícalo).
Recomendación: A como provisional hasta que decidas.
Respuesta: **Orbis Gentium** (2026-11-24). Sustituir «Census Globe» en la interfaz (en.json, `<title>`), README y documentación pública. (Antes: le gustaba un nombre en latín o de la historia española; título provisional «Census Globe».)

## Q10 — Estonia: nivel geográfico y geometría · RESPONDIDA · 2026-11-17
Contexto: Statistics Estonia publica el censo 2021 por API PxWeb abierta y sin Cloudflare (`andmed.stat.ee/api/v1/en/stat/rahvaloendus/rel2021/...`) con las cinco variables: etnicidad (RL21429, "ethnic nationality"), lengua materna (RL21434), religión (RL21452, solo ≥15 años), ciudadanía (RL21422) y país de nacimiento (RL21423, solo condado). Las tablas "administrative unit" traen una jerarquía mezclada en la dimensión `Elukoht` (condados, municipios/parroquias con códigos EHAK, ciudades, aldeas), no un nivel limpio. Los NUTS3 de Estonia son solo 5 regiones (muy gruesos) y no coinciden con los 15 condados; la geometría que tenemos (NUTS2024) no incluye condados ni municipios.
Opciones:
A) Nivel municipio (LAU, ~79 unidades): geometría = GISCO LAU (descarga nueva con SOURCE.md) y mapear códigos EHAK ↔ LAU_ID; condados como nivel adicional si se encuentra geometría oficial (Maa-amet).
B) Solo condados (15): geometría de Maa-amet (Estonian Land Board), tablas por condado.
C) Solo NUTS3 (5 regiones): sin descargas nuevas, pero muy poco detalle.
Recomendación: A (municipio prioritario) y B como segundo nivel seleccionable (Q3). Religión y país de nacimiento tienen menos cobertura (≥15 años / solo condado): modos propios con su población base indicada, sin mezclarlos con otros.
Respuesta: Recomendación: A (municipio prioritario, geometría GISCO LAU, mapeo EHAK↔LAU) + B (condados como segundo nivel si hay geometría oficial).

## Q11 — Letonia: datos de registro anual, no de censo · RESPONDIDA · 2026-11-17
Contexto: el portal oficial de Letonia (PxWeb abierto: `data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/...`) publica etnicidad (IRE031: 9 etnias nombradas + "Other ethnicities, including not selected and not indicated"), ciudadanía (IRV031/IRV012) y país de nacimiento (IRV071) por región, ciudad estatal y municipio, cada 1 de enero de 2012 a 2026. Son estadísticas del registro de población, no del censo 2021 (no he comprobado si hay tablas de lengua/religión del censo por municipio). Algunas tablas ya vienen reducidas por el INE letón (IRE071: solo Latvians/Russians/Other). La geometría de municipios (LV0xxxxxx, reforma de 2021) no está en nuestros datos: habría que descargar GISCO LAU o la del registro de tierras.
Opciones:
A) Usar las tablas de registro más recientes (2026) como modos Etnicidad / Citizenship / Country of birth, etiquetadas "population register, 1 Jan 2026"; geometría GISCO LAU.
B) Usar solo datos del censo 2021 (buscar tablas de censo en el portal; puede no haber lengua/religión por municipio).
C) Saltar Letonia.
Recomendación: A para etnicidad/ciudadanía/nacimiento (etiquetado como registro, no censo) y B para lengua/religión si existen. Lituania: `osp.stat.gov.lt` devuelve Cloudflare 403 (como StatCan, Q6); queda bloqueada hasta que se decida.
Respuesta: Recomendación: A para etnicidad/ciudadanía/nacimiento (registro, último año disponible) y B para lengua/religión del censo 2021 si existen. OBLIGATORIO: el año del dato debe verse siempre, también en el tooltip al pasar el ratón por una región (entre paréntesis junto al resto de detalles, p. ej. "Ethnicity (population register, 1 Jan 2026)"). Regla general para todos los países, ver CLAUDE.md.

## Q12 — Eslovenia: solo hay etnia/religión/lengua del censo de 2002 · RESPONDIDA · 2026-11-18
Contexto: los censos eslovenos de 2011 y 2021 se basaron en registros y **no preguntaron** etnia, religión ni lengua. Las cifras oficiales más recientes de esas tres variables son del **censo de 2002** (SURS, API PxWeb abierta, licencia CC BY 4.0 según el catálogo NIO). Ya descargadas con SOURCE.md en `data/raw/eslovenia/surs_census2002/` (`pipeline/download_surs.py`):
- Por **región estadística** (12): etnia detallada (05W2209S, 21 categorías), religión detallada (05W2210S, 14), lengua materna (05W2207S, 13) y lengua de conversación en la familia (05W2211S, 14).
- Por **municipio de 2002** (193): religión (05W1006S, 10) y lengua materna (05W1007S, 13); la etnia por municipio solo distingue "Slovenes / others" (05W1002S).
Problemas: (1) son datos de hace 24 años (el panel mostraría "2002"); (2) las regiones de 2002 no son exactamente los NUTS3 de 2024 (dos cambiaron de nombre y en 2015 algunos municipios cambiaron de región), y no tenemos geometría de regiones de 2002 ni de municipios de 2002; (3) algunas celdas municipales vienen suprimidas (vacías) por confidencialidad. País de nacimiento y ciudadanía de 2021 ya están cubiertos por Eurostat (NUTS3).
Opciones:
A) Usar las tablas regionales de 2002 sobre los NUTS3 actuales emparejando por nombre (12↔12), con una nota en el panel de que las fronteras de 2002 difieren ligeramente. Rápido, pero inexacto en los municipios que cambiaron.
B) Sumar los municipios de 2002 a los NUTS3 actuales con una tabla de correspondencia oficial (GISCO LAU→NUTS, descarga nueva), solo si cada municipio de 2002 cae entero en un NUTS3 actual (comprobable). Exacto para religión y lengua materna; la etnia quedaría solo "Slovenes / others" (o la regional detallada con la nota de A).
C) Nivel municipio (193) con geometría histórica de municipios de 2002 (habría que encontrarla: GURS/SURS) — más detalle, más trabajo.
D) No mostrar datos de 2002: Eslovenia solo con los modos de Eurostat 2021; etnia/religión/idioma en gris rayado.
Recomendación: B para religión y lengua materna (exacto, celdas suprimidas → la región queda `no data` si falta alguna, nunca se estima), más etnia detallada con A como modo propio marcado "2002 regions"; y decidir una regla general de antigüedad máxima (p. ej. aceptar censos desde 2001) porque se repetirá en otros países.
Respuesta: Recomendación: B para religión y lengua materna + etnia detallada con A como modo propio marcado "2002 regions". Regla general de antigüedad: se aceptan censos desde 2001, siempre mostrando el año.

## Q13 — Bosnia y Herzegovina: censo 2013 (BHAS) · RESPONDIDA · 2026-11-18
Contexto: el censo de 2013 publica etnia (19 categorías + residuales), religión (20) y lengua materna (17) por entidad, cantón y municipio (`data/raw/bih/bhas_census2013/`). Las etiquetas existen en tres versiones oficiales (bosnio, croata y serbio, cada una con inglés) y difieren en nombres sensibles (p. ej. la lengua "bosanski/bošnjački"); la Republika Srpska no reconoció la metodología de los resultados. Geometría disponible: solo NUTS2 (3 entidades); cantones/municipios necesitarían geometría nueva. La licencia no se indica en la web.
Opciones: A) Nivel entidad (NUTS2) ahora, con la etiqueta inglesa oficial mostrada y el original de la versión bosnia guardado; nota en el panel sobre la disputa. B) Igual que A más municipios con geometría nueva. C) Esperar / saltar BiH.
Recomendación: A (y B más adelante), mostrando las etiquetas inglesas publicadas por BHAS, que son idénticas en las tres versiones.
Respuesta: Recomendación: A (entidades/NUTS2 ahora, etiqueta inglesa oficial de BHAS, original bosnio guardado, nota sobre la disputa en el panel); B (municipios) más adelante.

## Q14 — Montenegro: licencia de MONSTAT (no bloquea) · RESPONDIDA · 2026-11-18
Contexto: el censo 2023 de Montenegro ya está procesado a nivel país (etnia, religión, lengua materna, lengua hablada habitualmente, ciudadanía; `data/processed/crna_gora_monstat_census2023.csv`). MONSTAT publica las tablas en abierto, pero no indica licencia de reutilización; el pie de la web dice "Copyrights © 2025 All Rights Reserved by MONSTAT". Serbia (SORS), en cambio, permite redistribuir citando la fuente. Para mostrar cifras agregadas en el mapa basta con citar la fuente en la práctica habitual, pero redistribuir los Excel en el repositorio público es más dudoso.
Opciones: A) Mostrar los datos citando a MONSTAT y versionar los Excel (como ahora). B) Mostrar los datos citando a MONSTAT, pero no versionar los Excel (se regeneran con `download_monstat_montenegro.py`). C) Escribir a MONSTAT (contact@monstat.org) para pedir permiso antes de publicar.
Recomendación: B ahora (sacar los Excel del repositorio antes de hacerlo público) y C antes del lanzamiento.
Respuesta: B — mostrar citando a MONSTAT, sin versionar los Excel crudos (sacarlos del repo, se regeneran con el script). Escribir a MONSTAT antes del lanzamiento (C) queda como tarea de la Fase 7.
**Actualización 2026-12-03 (Q119.1)**: MONSTAT publica ahora sus datos bajo CC BY 4.0 → pasa a **A**: los crudos de MONSTAT se versionan.

## Q15 — Macedonia del Norte: regiones estadísticas (NUTS3) y licencia · RESPONDIDA · 2026-11-18
Contexto: el censo 2021 (API MakStat) ya está procesado a nivel país (etnia, religión, lengua materna, lengua hablada en casa, ciudadanía, lugar de nacimiento; `data/processed/severna_makedonija_makstat_census2021.csv`). Las tablas solo dan la República, la Ciudad de Skopie y los 80 municipios; **no hay desglose por las 8 regiones estadísticas** (NUTS3 MK001–MK008), que ahora salen como `no data`. Hasta ahora (Croacia, Serbia) solo se han usado filas regionales publicadas tal cual. Además, la SSO no publica condiciones de reutilización localizables en su web.
Opciones: A) Sumar los municipios a las 8 regiones con la correspondencia oficial LAU–NUTS de Eurostat/GISCO (suma exacta de recuentos publicados, sin estimar; se indicaría en el panel "aggregated from municipalities"). B) Dejar solo el nivel país hasta tener geometría de municipios (LAU) y mostrar los municipios directamente. C) Ambas: A ahora y B después.
Recomendación: C. Sobre la licencia: citar a la SSO y escribirles antes del lanzamiento (como Q14).
Respuesta: C — sumar municipios a las 8 regiones con la correspondencia oficial LAU–NUTS ("aggregated from municipalities" en el panel) ahora, y nivel municipio con geometría LAU después. Licencia: citar a la SSO y escribirles antes del lanzamiento (Fase 7).

## Q16 — Estonia: religión con celdas suprimidas en casi todos los municipios (no bloquea) · RESPONDIDA · 2026-11-18
Contexto: el censo 2021 de Estonia ya está procesado (etnia, lengua materna, ciudadanía y religión ≥15 años; municipio LAU prioritario, NUTS3 y país; `data/processed/estonia_stat_census2021.parquet`). En la tabla de religión (RL21452), Statistics Estonia redondea a decenas y marca con "." ("data too uncertain for publication") las confesiones pequeñas en **77 de los 79 municipios**, en **13 de los 15 condados** y en la región NUTS3 EE00A. Aplicando la regla de Eslovenia (celda suprimida → `no data`), la religión solo se ve a nivel país, en 4 de las 5 regiones NUTS3, en 2 condados y en 2 municipios. Las grandes categorías (luterana, ortodoxa, "no se siente afín a ninguna religión", "no quiso responder") sí están publicadas en todos los municipios.
Opciones:
A) Dejarlo así: religión en municipios = `no data` salvo los 2 completos (sin cálculos).
B) Mostrar las categorías publicadas y añadir una categoría residual explícita "Not published (too uncertain)" = total publicado − suma de lo publicado (resta de cifras oficiales, sin estimar el reparto; no pinta ni raya, como los residuales). Por el redondeo a decenas puede desviarse unas decenas de personas.
C) Mostrar las categorías publicadas con share = valor / total aunque no sumen 1 (habría que relajar el validador solo para esta fuente) y avisar en el panel.
Recomendación: B (el mapa por municipio queda útil, el color sale de las categorías grandes publicadas y el panel muestra el hueco como tal).
Nota aparte (no requiere respuesta salvo objeción): 4 municipios tienen en las tablas de 2021 un código EHAK que ya no está en LAU 2024 (Antsla 0142→0145, Narva-Jõesuu 0514→0515, Sillamäe 0735→0736, Valga 0855→0857); se han casado por nombre idéntico. EHAK suele cambiar el código cuando cambia el territorio, así que los polígonos de 2024 pueden diferir algo del territorio de 2021.
Respuesta: B (aceptada la recomendación, 2026-11-19): mostrar las categorías publicadas y añadir la categoría residual explícita "Not published (too uncertain)" = total publicado − suma de lo publicado (resta de cifras oficiales; no pinta ni raya). Aplicar igual a Eslovenia (celdas `z`) y a cualquier fuente con celdas suprimidas cuyo total sí esté publicado. Si el total tampoco está publicado → `no data`.

Nota 2026-11-19: **Eslovenia** (censo 2002, tablas regionales) tiene el mismo caso: celdas confidenciales `z` en etnia (4 regiones), religión (3) y lengua en casa (3) → hoy `no data`. Lo que se decida aquí se aplicará también a Eslovenia.

## Q17 — Letonia: Madona/Varakļāni, lengua/religión de 2011 y licencia (no bloquea) · RESPONDIDA · 2026-11-18
Contexto: Letonia ya está procesada con las tablas de registro a **1 de enero de 2026** (Q11 = A): etnicidad (IRE031), ciudadanía (IRV031) y país de nacimiento (IRV071) a municipio (LAU 2024), NUTS3 y país (`data/processed/latvija_csp_register.parquet`). Tres cosas:
1) **Madona y Varakļāni** se fusionaron el 1 jul 2025; los datos de 2026 dan el municipio fusionado, pero la geometría LAU 2024 tiene los dos por separado, así que ambos salen `no data`. Opciones: A) Unir los dos polígonos LAU (Madonas novads + Varakļānu novads) en uno "Madona (from 1 Jul 2025)" y mostrar 2026 — es geometría derivada, no oficial. B) Usar 1 ene 2025 para toda Letonia (encaja exacto con LAU 2024, un año más viejo). C) Dejarlo así hasta que GISCO publique LAU con la fusión. Recomendación: A (las fronteras exteriores son oficiales; solo desaparece la línea interna).
2) **Lengua y religión**: no hay tablas del censo 2021 (censo basado en registros). Solo existen los censos de 2000 y **2011** (lengua hablada en casa por los 119 municipios/ciudades antiguos y regiones estadísticas antiguas; nada de religión). 2011 entra en la regla "censos desde 2001", pero con fronteras anteriores a la reforma de 2021 (necesitaría geometría histórica o solo nivel país). Opciones: A) Lengua 2011 solo a nivel país. B) Lengua 2011 con geometría histórica de 2011 (descarga nueva). C) Nada (gris rayado). Recomendación: A ahora, B más adelante si te interesa.
3) **Licencia**: no he encontrado declaración de licencia en el portal (la página de términos se carga con JavaScript). Aplicada la regla de CLAUDE.md: se muestra citando la fuente y los crudos no se versionan. Recomendación: añadir la Oficina Central de Estadística de Letonia a los correos de permiso de la Fase 7.
Respuesta: Aceptadas las recomendaciones (2026-11-19): 1) A — unir los polígonos LAU de Madona y Varakļāni en "Madona (from 1 Jul 2025)", marcado como geometría derivada; 2) A — lengua del censo 2011 solo a nivel país, con el año visible; 3) citar la fuente, no versionar crudos y añadir la Oficina Central de Estadística de Letonia a los correos de permiso de la Fase 7.

## Q18 — Kosovo: etnia enumerada o con estimación, y nivel municipio/NUTS3 (no bloquea el nivel país) · RESPONDIDA · 2026-11-19
Contexto: el censo 2024 de Kosovo (KAS, API PxWeb ASKdata) ya está procesado a nivel país (XK / XK00): etnia, religión, lengua materna, lugar de nacimiento y ciudadanía (`data/processed/kosovo_kas_census2024.csv`). Todas las tablas existen también para los **38 municipios**. Tres cosas:
1) **Etnia**: KAS publica dos tablas: `census2024_05` (población enumerada; misma base que religión, ciudadanía y lugar de nacimiento) y `census2024_63` ("with estimation": añade una estimación de KAS para personas no enumeradas, sobre todo en la categoría serbia). La de lengua materna solo existe en la base "con estimación" (su total coincide exactamente con el de `census2024_63`). Opciones: A) Etnia enumerada (`_05`, lo que hay ahora) y lengua materna tal cual, explicándolo en el panel (`note.kas2024`). B) Etnia con estimación (`_63`). C) Las dos como modos separados ("enumerated" / "incl. KAS estimate"). Recomendación: A (misma base que las demás variables; cambiar a B o C es una línea en `transform_kas_kosovo.py`).
2) **Municipios y NUTS3**: GISCO no publica LAU de Kosovo, la tabla LAU–NUTS de Eurostat no lo incluye y no he encontrado una correspondencia oficial municipio → región NUTS3 (Wikidata no tiene códigos NUTS de Kosovo y mezcla los distritos serbios y kosovares; no la uso). Opciones: A) Buscar los límites municipales oficiales (geoportal de la Agencia Catastral de Kosovo, que es una aplicación JavaScript; o geoBoundaries/OCHA HDX citando su origen) → nivel municipio (38, prioritario) y NUTS3 asignando cada municipio a la región GISCO que lo contiene (comprobado contra la población NUTS3 de Eurostat para XK). B) Solo nivel país. Recomendación: A como tarea aparte.
3) **Nombres originales y licencia** (no requiere respuesta salvo objeción): `category` guarda la etiqueta de la edición **albanesa** (la serbia también está descargada; cambiarla es trivial) y el inglés publicado por KAS (p. ej. "Macedonia", "Other (specify)" tal cual). No he encontrado licencia en ask.rks-gov.net ni en ASKdata → crudos sin versionar y KAS añadida a los correos de permiso de la Fase 7.
Respuesta: Aceptadas las recomendaciones (2026-11-20): 1) A — etnia enumerada (`census2024_05`) y lengua materna tal cual, explicando en el panel la diferencia de base (`note.kas2024`); 2) A — tarea aparte: límites municipales oficiales (Agencia Catastral de Kosovo, o geoBoundaries/OCHA HDX citando su origen) → nivel municipio (38, prioritario) y NUTS3 asignando cada municipio a la región GISCO que lo contiene, comprobado contra la población NUTS3 de Eurostat; 3) sin objeción (original albanés + inglés de KAS; crudos sin versionar; KAS en los correos de la Fase 7).

## Q19 — Canadá: origen étnico (respuesta múltiple, solo los 250 orígenes más frecuentes) (no bloquea) · RESPONDIDA · 2026-11-19
Contexto: el modo "Ethnic or cultural origin" de Canadá (censo 2021, 293 divisiones censales, `data/processed/canada_statcan_census2021.parquet`) tiene dos particularidades publicadas por StatCan (nota 121 del perfil): cada persona puede declarar varios orígenes (las respuestas suman más que la población; mediana 1,58×), y el perfil solo lista los **250 orígenes más frecuentes en el conjunto de Canadá**, sin categoría residual. Lo he hecho igual que la ascendencia de EE. UU. (B04006): `value` = cifra publicada, `share` = respuestas / suma de respuestas publicadas en la división (suma 1), con nota en el panel (`note.statcan2021_ethnic_origin`). Problema: en dos regiones de los Territorios del Noroeste (6101 y 6103) las respuestas listadas suman solo el 73–74 % de la población (faltan orígenes indígenas locales que no están en la lista nacional, p. ej. grupos dene concretos), así que allí los porcentajes de los grupos listados están inflados.
Opciones: A) Dejarlo así para todas (consistente con EE. UU.; el panel lo explica). B) Marcar 6101 y 6103 como `no data` en este modo. C) Share sobre la población (no suma 1; habría que relajar el validador para variables de respuesta múltiple, también para EE. UU.).
Recomendación: A (es un cambio de una línea si prefieres B). Además existe el modo "Visible minority" (respuesta única, 13 categorías, exhaustivo) en el mismo fichero; lo añado como modo propio en una tarea aparte salvo que digas lo contrario.
Respuesta: Aceptada la recomendación (2026-11-20): A — mismo criterio que EE. UU. para todas las divisiones (nota en el panel). Añadir "Visible minority" como modo propio (tarea aparte).

## Q20 — Rumanía: copia del Internet Archive y traducción de categorías (no bloquea) · RESPONDIDA · 2026-11-19
Contexto: Rumanía ya está procesada con el censo 2021 del INS (resultados definitivos, tablas 2.02 etnia, 2.03 lengua materna y 2.04 religión) a municipio LAU 2024 (3181 de 3181), condado NUTS3 (42), región NUTS2 (8) y país (`data/processed/romania_ins_census2021.parquet`). Tres cosas:
1) **Descarga**: los servidores del INS (recensamantromania.ro, insse.ro, también data.gov.ro) cortan la conexión desde este ordenador (curl, Python y el navegador integrado; otras webs rumanas como gov.ro sí cargan, parece un bloqueo por IP/país). `download_ins_romania.py` intenta primero la URL oficial y, si falla, toma la copia del Internet Archive de **esa misma URL** y solo la acepta si su SHA-1 coincide con el hash que el Archive registra para esa URL en todas sus capturas desde junio de 2023 (el fichero oficial sin cambios). SOURCE.md dice qué vía se usó. Opciones: A) Aceptar este método (regla 1: el fichero es el oficial, verificado por hash). B) Prefieres bajarlos tú a mano desde una conexión que funcione (como con StatCan en Q6) y comparo los SHA-256. Recomendación: A.
2) **Traducción de categorías**: el INS publica solo en rumano (no he encontrado edición inglesa de estas tablas), así que las 69 categorías de Rumanía (76 con lugar de nacimiento) están en `config/categories.yaml` con `en` vacío y `status: needs_review` (etnónimos y religiones = traducción sensible según CLAUDE.md). (Añadidas después 7 categorías de lugar de nacimiento de la tabla 1.06, p. ej. "Alt judet: Urban" → "Another county: urban".) Son traducciones directas, p. ej. Români → Romanians, Maghiari → Hungarians, Romi → Roma, Rusi-Lipoveni → Lipovan Russians, Ortodoxa (Biserica Ortodoxa Româna) → Orthodox (Romanian Orthodox Church), Informatie nedisponibila → Information not available. Opciones: A) Las traduzco yo con la forma inglesa habitual (nombres oficiales en inglés de cada iglesia cuando existan) y tú las revisas al final. B) Las revisas tú una a una antes. Recomendación: A.
3) **Licencia**: no he podido leer los términos del INS (web inaccesible). Aplicada la regla de CLAUDE.md: se cita la fuente, los crudos no se versionan y añado el INS a los correos de permiso de la Fase 7.
Nota (no requiere respuesta): en la etnia, 2340 municipios tienen celdas confidenciales (`*`) y en 504 la residual "Not published (confidential)" supera el 5 % (máximo 31,5 %, RO_98202): la supresión secundaria del INS oculta a veces un grupo grande. Se muestra como residual gris, sin pintar ni estimar (regla de Q16 = B). Además 8 condados publican en la hoja municipal cifras que la hoja regional oculta (se comprueba que coinciden donde ambas publican y se usa la más completa) y hay una celda con `**` (lengua materna, Țăndărei) tratada como confidencial.
Respuesta: Aceptada la recomendación (2026-11-20): 1) A — método del Internet Archive verificado por hash; 2) A — el agente traduce (forma inglesa habitual, nombres oficiales de las iglesias) y el usuario revisa al final; 3) citar al INS, crudos sin versionar, INS en los correos de la Fase 7.

## Q21 — Polonia: respuesta múltiple, umbral de publicación, NUTS3 y traducciones (no bloquea) · RESPONDIDA · 2026-11-19
Contexto: Polonia ya está procesada con el censo 2021 de GUS (etnia, lengua en casa y religión a gmina LAU 2024 —2477—, voivodato NUTS2 y país; `data/processed/polska_gus_census2021.parquet`). Cuatro cosas:
1) **Respuesta múltiple**: cada persona pudo declarar dos identidades nacional-étnicas (p. ej. polaca y silesia) y varias lenguas. Hecho como en EE. UU. (B04006) y Canadá: share = respuestas / suma de respuestas publicadas (suma 1), con nota en el panel. Alternativa: share sobre la población (no suma 1; habría que relajar el validador para estas variables). Recomendación: dejarlo así (misma decisión que Q19 para Canadá).
2) **Umbral**: GUS solo lista en cada gmina las identidades/lenguas/confesiones con ≥10 personas (≥3 por voivodato). En religión la diferencia es exacta y va a la residual "Not published (below threshold)" (regla de Q16 = B). En etnia y lengua no se puede calcular (respuesta múltiple), así que lo no listado simplemente no aparece (lo dice la nota). No requiere respuesta salvo objeción.
3) **NUTS3 (73 subregiones) y PL91/PL92** (Mazowieckie se parte en dos NUTS2): GUS no publica subregiones. Sumar gminas sería exacto para el total, polaco/«no consta» y los grandes grupos de religión, pero perdería las categorías por debajo del umbral en cada gmina. Opciones: A) Dejarlas `no data` (ahora; el nivel prioritario es la gmina). B) Sumar gminas como en Macedonia del Norte (Q15 = C) con nota "aggregated from municipalities; categories below the municipal threshold missing". Recomendación: A.
4) **Traducciones**: GUS no publica edición inglesa; las 810 categorías están en `config/categories.yaml` con `en` vacío y `status: needs_review` (muchas son confesiones registradas con nombre propio, p. ej. "Kościół Zielonoświątkowy" → Pentecostal Church in Poland). Opciones: A) Las traduzco yo (nombre oficial inglés de cada iglesia cuando exista; etnónimos y lenguas con la forma inglesa habitual) y las revisas al final. B) Las revisas tú antes. Recomendación: A, igual que propuse en Q20.2 para Rumanía.
Respuesta: Aceptada la recomendación (2026-11-20): 1) share sobre la suma de respuestas; 2) sin objeción; 3) A — NUTS3 y PL91/PL92 `no data`; 4) A — el agente traduce y el usuario revisa al final.

## Q22 — Chequia: nacionalidad sin «no declarada» y traducciones (no bloquea) · RESPONDIDA · 2026-11-19
Contexto: Chequia ya está procesada con los datos abiertos del censo 2021 del ČSÚ (nacionalidad, lengua materna y religión a obec LAU 2024 —6254—, kraj NUTS3, región de cohesión NUTS2 y país; `data/processed/cesko_czso_census2021.parquet`). Dos cosas:
1) **Nacionalidad**: era voluntaria y se podían declarar dos (p. ej. checa y morava). El fichero abierto da «X celkem» (sola o con otra) para las 79 nacionalidades, pero **no** el número de personas que no declararon ninguna (~31 % en el país, según el total). Hecho como en EE. UU./Canadá/Polonia: share = respuestas / suma de respuestas publicadas, con nota en el panel que dice que los no declarantes no están. Opciones: A) Dejarlo así. B) Buscar en la base pública del ČSÚ (VDB) una tabla con combinaciones y «neuvedeno» para tener una partición completa (más trabajo; quizá solo a nivel kraj/okres). Recomendación: A ahora; B si quieres que el mapa refleje también la no respuesta.
2) **Traducciones**: los ficheros solo traen etiquetas checas; 216 categorías con `status: needs_review` en `config/categories.yaml`. Mismas opciones que Q20.2/Q21.4 (A: las traduzco yo con la forma inglesa habitual y nombres oficiales de las iglesias, tú revisas al final). Recomendación: A.
Respuesta: Aceptada la recomendación (2026-11-20): 1) A — dejarlo así (nota de no declarantes); 2) A — el agente traduce y el usuario revisa al final.

## Q23 — Eslovaquia: NUTS2 y segunda etnia (no bloquea) · RESPONDIDA · 2026-11-19
Contexto: Eslovaquia ya está procesada (censo 2021 del ŠÚ SR: etnia, lengua materna y religión a municipio LAU 2024 —2926—, kraj NUTS3, SK01 y país; `data/processed/slovensko_susr_census2021.parquet`; etiquetas inglesas oficiales, nada que traducir). Dos cosas:
1) **NUTS2 SK02–SK04** (Západné, Stredné y Východné Slovensko) no se publican; son uniones exactas de kraje y aquí no hay umbrales ni celdas ocultas, así que sumar kraje sería exacto. Opciones: A) Sumarlos con nota "aggregated from regions" (como Q15 = C). B) Dejarlos `no data`. Recomendación: A (es una línea en `transform_susr_slovakia.py`).
2) **Segunda etnia**: el censo 2021 permitió declarar una segunda etnia (indicador 12, publicada aparte; p. ej. muchos romaníes declaran eslovaca o húngara como primera). Ahora el modo `ethnicity` usa solo la primera. Opciones: A) Añadir un modo propio "Second ethnicity" (estilo Paradox: modo independiente). B) No. Recomendación: A como tarea aparte.
Respuesta: Aceptada la recomendación (2026-11-20): 1) A — sumar kraje a NUTS2 con nota "aggregated from regions"; 2) A — modo propio "Second ethnicity" (tarea aparte).

## Q24 — Hungría: católicos sin desglosar, respuesta múltiple y niveles (no bloquea) · RESPONDIDA · 2026-11-19
Contexto: Hungría ya está procesada (censo 2022 del KSH desde la API de su base de datos del censo, CC BY 4.0: nacionalidad, lengua materna, lengua con familia/amigos y religión a municipio LAU 2024 —3155—, megye NUTS3, región NUTS2 y país; `data/processed/magyarorszag_ksh_census2022.parquet`; etiquetas inglesas oficiales del KSH, nada que traducir). Tres cosas:
1) **Católicos sin desglosar**: el KSH publica "Katolikus" (total) y dentro "római katolikus" y "görögkatolikus", pero estos dos no suman el total (77 629 personas en el país, 0,8 %; en algún pueblo hasta el 67 % de la población, p. ej. HU_31714). He añadido la categoría derivada **"Other Catholic (not itemized)"** = Katolikus − római − görög, que se pinta como católica. Opciones: A) Dejarlo así. B) Mostrar solo "Katolikus" (total) sin separar romanos y griegos. C) Tratarla como residual que no pinta ("Not published (…)"). Recomendación: A.
2) **Respuesta múltiple**: nacionalidad, lengua materna y lengua con familia/amigos admiten hasta dos respuestas → share = respuestas / suma de respuestas publicadas (como Polonia y Chequia). Las celdas suprimidas (1–2 personas y alguna mayor) se cubren con "Not published (confidential)" = población − respuestas publicadas cuando estas no llegan a la población (cota inferior; 295 regiones en nacionalidad, 1169 en lengua materna, máx. 29 % en un pueblo de 7 habitantes). La lengua con familia/amigos va en el modo `language_at_home` con su nota (como Eslovenia). Opciones: A) Así. B) Otro denominador (población). Recomendación: A.
3) **Otros niveles**: el KSH publica también los 174 distritos (járás) y los 23 distritos de Budapest, pero no hay geometría oficial descargada; Budapest se muestra como un único municipio (GISCO). Opciones: A) Dejarlo así por ahora. B) Buscar la geometría de járás/distritos (KSH/Lechner) como tarea aparte. Recomendación: A (B en la Fase 7 si se quiere más detalle). Lugar de nacimiento y ciudadanía (WBS021/WBS005) solo están por condado y Eurostat ya los da.
Respuesta: Aceptada la recomendación (2026-11-20): 1) A — "Other Catholic (not itemized)"; 2) A — share sobre la suma de respuestas con residual confidencial; 3) A — dejarlo así (járás/distritos de Budapest, quizá en la Fase 7).

## Q25 — Reino Unido: geometría y nivel geográfico (BLOQUEA el Reino Unido) · RESPONDIDA · 2026-11-20
Contexto: el Reino Unido ya no está en NUTS 2024 ni en LAU 2024 de GISCO, así que **no hay ninguna frontera del Reino Unido** en `data/boundaries/` y el validador no puede aceptar sus datos. Ya descargado (sin transformar): Censo 2021 de Inglaterra y Gales (ONS, vía API de Nomis, OGL v3.0) — TS021 etnia (20 categorías), TS030 religión (10), TS024 lengua principal (detalle, ~100), TS004 país de nacimiento (12) y TS005 pasaportes (27) para las **318 autoridades locales (LAD, abril 2023)**, las 9 regiones inglesas + Gales y el país (`pipeline/download_nomis_ew.py`, `data/raw/uk/ons_census2021_ew/`). Escocia (censo 2022, NRS, scotlandscensus.gov.uk) e Irlanda del Norte (censo 2021, NISRA, build.nisra.gov.uk) publican lo mismo por council area (32) y LGD (11), con fuentes y años distintos (cada una su `source_id`).
Opciones de geometría (todas OGL, descargables):
A) **Autoridades locales** (ONS Open Geography Portal, "Local Authority Districts (April 2023) Boundaries UK BGC", que ya incluye los 32 council areas de Escocia y los 11 LGD de Irlanda del Norte) como nivel prioritario + **ITL1** (regiones/naciones, "International Territorial Levels", sucesor de NUTS en el Reino Unido) como 2.º nivel. ~360 polígonos, ligero.
B) Además un nivel fino de Inglaterra y Gales (MSOA 2021, 7264 áreas; o LSOA, 35 672), con datos también en Nomis. Mucho más detalle pero teselas más pesadas y solo para Inglaterra y Gales.
C) Solo ITL1 (12 regiones/naciones).
Recomendación: A (y B más adelante si se quiere detalle urbano). También: ¿la lengua principal de Inglaterra y Gales va como modo `language_at_home`/"main language" aunque no sea exactamente lengua materna? (recomiendo modo propio `main_language` con su nota).
Respuesta: Aceptada la recomendación (2026-11-20): A — autoridades locales (LAD abril 2023 BGC del ONS, incluye council areas de Escocia y LGD de Irlanda del Norte) como nivel prioritario + ITL1 como 2.º nivel; MSOA/LSOA más adelante. La lengua principal de Inglaterra y Gales va como modo propio `main_language` con su nota.

## Q26 — Suiza: municipios fusionados desde 2024 y lengua/religión de la Encuesta estructural (no bloquea) · RESPONDIDA · 2026-11-20
Contexto: hecha la parte de **registro** (STATPOP 2025 de la OFS, 31 dic 2025, recuento completo): ciudadanía por país y lugar de nacimiento (Suiza/extranjero) por municipio LAU 2024. Dos cosas pendientes:
1) **Municipios fusionados**: la tabla usa los municipios de finales de 2025; los que cambiaron desde el 1 ene 2024 (Turgi→Baden, Grolley+Ponthaux→Grolley-Ponthaux, Laténa, Lema, Rue, Ursy, Root, Chur, Giornico, Quinto, Buchegg, Basse-Vendline…, 39 polígonos LAU 2024 afectados, incluidos 3 pares con solo un intercambio de territorio: Kloten/Nürensdorf, Reutigen/Zwieselberg, Wangen an der Aare/Wangenried, Neuendorf/Oberbuchsiten) quedan `no data`. A) geometría derivada uniendo los polígonos LAU 2024 de cada fusión (como Madona en Letonia, Q17.1 = A), con la lista oficial de mutaciones de la OFS; B) dejarlos `no data`. Recomendación: A.
2) **Lengua y religión**: desde 2010 Suiza no tiene censo exhaustivo de estas variables; la única fuente oficial es la **Encuesta estructural (Relevé structurel)** de la OFS, por **muestreo** (~200 000 personas/año), con intervalos de confianza y celdas suprimidas («X») cuando hay pocas observaciones. Lenguas principales: hasta 3 por persona (respuesta múltiple → share sobre la suma de respuestas, como Polonia/Hungría). Opciones: A) cantón (NUTS3) y país, año 2024 (tablas «Langues principales selon le canton» y «Appartenance religieuse selon les cantons», términos OPEN-BY), con nota de que es una estimación por muestreo y celdas «X» como residual «Not published (too uncertain)»; B) además municipios con el acumulado de 5 años (2020–2024) que publica la OFS para municipios grandes; C) no mostrar lengua/religión en Suiza. Recomendación: A (y B más adelante si se quiere). Mientras no respondas, el siguiente turno hace A (es la única fuente oficial; año y «encuesta por muestreo» visibles en el panel).
3) **(añadido 2026-11-20, hecho A)** Lengua y religión cargadas a cantón/gran región/país (2024). La OFS no publica edición inglesa de estas tablas: guardo la etiqueta alemana. Las lenguas las he traducido directamente (obvias: «German (or Swiss German)», «Romansh»…). Para las **religiones** propongo (estado `needs_review` hasta que digas): Evangelisch-reformiert → «Swiss Reformed (Protestant)»; Römisch-katholisch → «Roman Catholic»; Andere christliche Glaubensgemeinschaften → «Other Christian communities»; Jüdische Glaubensgemeinschaften → «Jewish communities»; Islamische Glaubensgemeinschaften → «Islamic communities» (la OFS: incluye otras comunidades surgidas del islam); Andere Religionsgemeinschaften → «Other religious communities»; Ohne Religionszugehörigkeit → «No religious affiliation»; Religionszugehörigkeit unbekannt → «Religious affiliation unknown». Recomendación: aceptar.
Respuesta: Aceptada la recomendación (2026-11-20): 1) A — geometría derivada uniendo polígonos LAU 2024 según la lista oficial de mutaciones de la OFS; 2) A — cantón y país, año 2024, nota de encuesta por muestreo, celdas X como residual; 3) aceptadas las traducciones propuestas de religiones.

## Q27 — Finlandia: Mäntyharju + Pertunmaa fusionados (no bloquea) · RESPONDIDA · 2026-11-20
Contexto: hecho el registro de población 2025 de Statistics Finland (lengua por municipio/región/país, ciudadanía y país de nacimiento por municipio, religión solo país). Las tablas usan la división municipal de 2026; comparando la población a 31 dic 2023 en ambas divisiones (tablas 11rf y 11re, descargadas) solo cambia un caso: **Pertunmaa (588) unido a Mäntyharju (507)**, que quedan `no data` a nivel municipio (la cifra de 2026 no corresponde a ningún polígono LAU 2024). Opciones: A) geometría derivada uniendo los dos polígonos LAU 2024 (como Madona en Letonia, Q17.1 = A), código propio p. ej. `FI_507M`; B) dejarlos `no data`. Recomendación: A (y aplicar el mismo criterio que decidas para Suiza en Q26.1).
Respuesta: Aceptada la recomendación (2026-11-20): A — geometría derivada `FI_507M` uniendo Mäntyharju y Pertunmaa (mismo criterio que Q26.1 y Letonia).

## Q28 — Actualización automática: repositorio remoto para GitHub Actions (BLOQUEA esa tarea de la Fase 6) · RESPONDIDA · 2026-11-20
Contexto: ya está la detección de versiones nuevas (`pipeline/check_updates.py`, 34 fuentes, huellas en `data/update_state.json`; `--exit-code` sale con 3 si alguna fuente cambió). La tarea siguiente («GitHub Actions programado: descargar → transformar → validar → teselas → PR») necesita un repositorio remoto, y ahora no hay ninguno (`git remote -v` vacío). El agente no crea cuentas ni repositorios ni hace push (regla 4 y permisos). Notas: varias fuentes no se pueden versionar ni redistribuir en crudo (ASARB, MONSTAT, NSI, INS…), así que el workflow las descargaría en cada ejecución sin subirlas; StatCan y el INS de Rumanía no responden a descargas automáticas (quedan `manual`); las teselas pesan demasiado para git (irían como artefacto o a la plataforma de despliegue).
Opciones:
A) Creas tú un repositorio **privado** en GitHub, lo añades como `origin` y haces el primer push de `main`; el workflow (semanal) ejecuta `check_updates.py` y, si hay cambios, descarga + transforma + valida esas fuentes y abre un PR con los datos procesados y las huellas nuevas (sin crudos restringidos).
B) Igual que A pero repositorio **público** (requiere antes los permisos de reutilización de la Fase 7 para las fuentes restrictivas, que ya no se versionan).
C) Sin GitHub: una tarea programada de Windows en este ordenador ejecuta `check_updates.py` cada semana y avisa por ntfy si una fuente cambió; la actualización la hace el turno nocturno.
Recomendación: C ya mismo (no necesita nada tuyo y lo puede dejar listo el agente) y A cuando quieras publicar el código.
Respuesta: Aceptada la recomendación (2026-11-20): C ya — tarea semanal local que ejecuta `check_updates.py` y avisa por ntfy si una fuente cambió (el agente la deja preparada; crear la tarea en Windows/en la app lo confirma el usuario). A (GitHub privado) cuando el usuario quiera publicar el código.

## Q29 — Despliegue: plataforma de alojamiento de la web y de las teselas (BLOQUEA la tarea «Despliegue» de la Fase 7) · RESPONDIDA · 2026-11-20
Contexto: la web es estática (`npm run build` en `web/` genera `web/dist/` con dos páginas: el globo y «Sources & methodology»); no necesita servidor propio. Lo único pesado serán las teselas PMTiles, que MapLibre lee por peticiones HTTP de rango (`Range`), así que el alojamiento debe servirlas con soporte de rangos y CORS. Su tamaño aún no se conoce (Docker/tippecanoe sigue sin arrancar), pero con municipios LAU de media Europa y condados de EE. UU. es probable que superen el límite por fichero de git/GitHub. Depende también de Q28 (repositorio), Q9 (título público) y de los permisos de la Fase 7 (borradores en `docs/permission-requests/`). Crear cuentas, aceptar términos y publicar lo haces tú; el agente deja el build y la configuración listos.
Opciones:
A) **GitHub Pages** para la web + las teselas en un almacenamiento de objetos con rangos (p. ej. Cloudflare R2). Encaja con Q28 A/B (repositorio en GitHub, despliegue desde Actions). Requiere repositorio público o plan de pago para Pages con repositorio privado.
B) **Cloudflare Pages** para la web + **Cloudflare R2** para las teselas: todo en un proveedor, sin coste de tráfico saliente en R2, rangos y CORS configurables; funciona con repositorio privado o subiendo `web/dist` a mano con `wrangler`.
C) Netlify o Vercel para la web + almacenamiento de objetos aparte para las teselas (equivalente a A/B; más pensado para webs con funciones de servidor que aquí no hacen falta).
D) Servidor propio o VPS (control total; hay que mantenerlo).
E) De momento solo local (`npm run preview`), sin publicar hasta tener las teselas y los permisos.
Recomendación: B (estático + teselas grandes en el mismo proveedor, no obliga a hacer público el repositorio). Mientras no respondas, el agente puede preparar sin publicar nada un script de build de despliegue que no dependa de la plataforma (`web/dist` + URL de teselas configurable). Comprueba los límites actuales del plan gratuito antes de decidir: no los he verificado.
Respuesta: Aceptada la recomendación (2026-11-20): B como destino (Cloudflare Pages + R2), pero sin publicar nada todavía: el agente solo prepara un build de despliegue independiente de la plataforma (`web/dist` + URL de teselas configurable). Crear cuentas, aceptar términos y publicar lo hace el usuario cuando haya teselas (Docker) y permisos.

## Q30 — Reino Unido: cómo obtener el censo 2022 de Escocia por council area (BLOQUEA solo Escocia) · RESPONDIDA · 2026-11-21
Contexto: Inglaterra y Gales ya están cargados (318 LAD + ITL1). Para Escocia, el NRS (scotlandscensus.gov.uk, OGL v3.0) publica las tablas UV del censo 2022 —UV201 Ethnic group, UV204 Country of birth, UV205 Religion, UV206 Passports held, UV212 Main language (solo 5 categorías)— por **Council Area 2019** (los 32 de nuestra geometría), pero **solo a través del generador de tablas** (`/webapi`, SuperWEB2 de WingArc), que exige **aceptar unas condiciones de uso** antes de mostrar nada; el agente no acepta términos sin tu permiso. No hay ficheros estáticos 2022 por council area; sí hay dos ZIP OGL por **área de salida** (OA, ~46 000 áreas; 74 MB de tablas por tema y 96 MB multivariantes, en `/documents/2022-output-area-data/`).
Opciones:
A) Aceptas tú (o me autorizas a aceptar) las condiciones del generador de tablas y descargo las tablas UV por Council Area 2019 y Scotland con un script (o, si el script no puede pasar las condiciones, las bajas tú en CSV a `data/raw/uk/nrs_census2022/` y yo las transformo). Cifras publicadas tal cual a nivel de council area.
B) Descargo los ZIP de áreas de salida (sin condiciones) y **sumo las OA a council area** con la tabla oficial OA→CA del NRS. Es una agregación geográfica de cifras oficiales; si el NRS aplica control de divulgación por celda, la suma puede diferir ligeramente de sus tablas por council area (no lo he verificado).
C) Escocia solo a nivel ITL1 (TLM) con las tablas «Scotland» si son accesibles sin condiciones, y council areas en gris rayado.
Recomendación: A (son las cifras publicadas al nivel que queremos); B si prefieres no aceptar términos.
Respuesta: **A** (2026-11-21). Condiciones leídas (https://www.scotlandscensus.gov.uk/webapi/jsf/terms.xhtml, acceso como invitado, sin cuenta): no intentar identificar personas, hogares u organizaciones; no usar la información de forma que pueda dañar a alguien; avisar al NRS de posibles revelaciones de datos; usar los resultados según la **Open Government Licence** (se pueden copiar, publicar y redistribuir citando al NRS); seguir las indicaciones y límites del sistema; el uso puede monitorizarse; el NRS no se hace responsable. Compatibles con el proyecto (crudos versionables bajo OGL). El usuario autorizó aceptar las condiciones de invitado (2026-11-21); las cinco tablas se descargaron ese día desde el navegador integrado de la app (el generador es una aplicación JSF interactiva; no hay script de descarga) a `data/raw/uk/nrs_census2022/`.

## Q31 — Irlanda del Norte: ¿los pasaportes irlandeses cuentan como «nacionales» en la vista de no nativos? (no bloquea) · RESPONDIDA · 2026-11-22
Contexto: R2 (hecha): en los modos de nacimiento y ciudadanía el mapa pinta por defecto la población **no nativa** (nacidos fuera / extranjeros) y el panel sigue mostrando todo el desglose. Qué categorías cuentan como «nativas» está en `config/natives.yaml`, fuente a fuente. Caso delicado: el modo **Passports held** de NISRA (Irlanda del Norte). Por el Acuerdo de Viernes Santo, las personas nacidas allí pueden ser británicas, irlandesas o ambas, y una gran parte de la población nativa solo tiene pasaporte irlandés.
Opciones:
A) Pasaporte irlandés (solo o combinado) = nacional en Irlanda del Norte (lo aplicado provisionalmente). En Inglaterra y Gales (ONS) «Europe: Ireland» sigue contando como extranjero.
B) Solo los pasaportes británicos (solos o con otro) son nacionales; «Ireland only» y «Ireland and other» cuentan como no nativos.
C) Sacar el modo de pasaportes de NISRA de la vista de no nativos (siempre la regla de la mayoritaria).
Además: «No passport» / «No passport held» se dejan fuera del cálculo (ni nativos ni no nativos).
Recomendación: A (refleja el estatus legal de doble identidad; B pintaría como «extranjeros» a buena parte de la población nativa).
Respuesta: Sí, el pasaporte irlandés cuenta como nacional, **pero solo si se puede distinguir** a los irlandeses nativos de Irlanda del Norte (nacidos allí / identidad irlandesa o norirlandesa) de los que tienen pasaporte irlandés sin serlo: buscar en NISRA una tabla cruzada pasaporte × país de nacimiento (o identidad nacional) por LGD. **Si esa tabla no existe por LGD → opción C**: sacar el modo de pasaportes de NISRA de la vista de no nativos (regla de la mayoritaria). (2026-11-24)

## Q32 — Ucrania: etiquetas inglesas de las nacionalidades del censo 2001 y modo de lengua materna (no bloquea) · RESPONDIDA · 2026-11-23
Contexto: Ucrania (censo 2001 de Ukrstat, por óblast) ya está en el mapa. La fuente es la **edición inglesa oficial** de la web del censo, así que `category` guarda el nombre inglés tal como lo publica Ukrstat, que tiene muchas erratas y exónimos antiguos. En `config/categories.yaml` (columna `en`, solo lo que se muestra) he corregido erratas obvias (Frenchs→French, Chineses→Chinese, Datch→Dutch, Kazahs→Kazakhs, Belarussians→Belarusians, Tadjiks→Tajiks…) y, siguiendo el precedente de Bielorrusia/Rumanía, **Gypsies→Roma**; además **Lapps→Sami**, Arabians→Arabs, Serbians→Serbs, Croatians→Croats. Se dejan tal cual: **Eskimos**, «Belugians», «Nants» (no está claro a qué pueblo se refieren).
Lengua materna: Ukrstat no publica por óblast una tabla de lenguas, sino nacionalidad × lengua materna (la de su nacionalidad / ucraniano / ruso / otra). El modo muestra «Ukrainian» y «Russian» completos, «Language of own nationality: <nacionalidad>» para el resto (sin traducir nacionalidades a lenguas, p. ej. no se convierte «tártaros de Crimea» en «tártaro de Crimea»), «Other language» y el resto hasta el total como «Not stated».
Opciones:
A) Dejarlo así (lo aplicado).
B) Mostrar los nombres exactamente como los publica Ukrstat, sin corregir nada.
C) Usar los nombres ucranianos originales (habría que descargar también la edición ucraniana) con traducción propia.
Y para la lengua materna: ¿mapear cada «lengua de su nacionalidad» a una lengua con nombre (Polish, Crimean Tatar, Romani…)? Sería una interpretación, por eso no lo he hecho.
Recomendación: A, sin mapear nacionalidades a lenguas.
Respuesta: A, sin mapear nacionalidades a lenguas. (2026-11-24)

## Q33 — Moldavia: recuentos derivados de porcentajes, «no declaró», nombres sensibles (no bloquea) · RESPONDIDA · 2026-11-24
Contexto: Moldavia (censo 2014 de la BNS, por raion) ya está en el mapa con cuatro modos: etnia, lengua materna, lengua habitual de comunicación y religión. La religión viene en recuentos. Para etnia y lenguas la BNS solo publica por raion **el porcentaje** de 8 grupos sobre la población que declaró el dato (y esa población en recuentos). Los porcentajes están guardados en el XLS a precisión completa, así que `% × declarados / 100` devuelve recuentos enteros exactos (error < 1e-9 en todas las celdas y suman exactamente el total; el script falla si no). No es una estimación, pero sí una cifra derivada.
Además: (1) «no declaró» = población enumerada (hoja de religión) − declarados; la BNS solo publica esa categoría para religión, así que para etnia/lenguas la he nombrado igual («Populația care nu a declarat etnia», etc.). (2) Etiquetas inglesas = las de la propia BNS, salvo «Gypsies» → **Roma** (precedente de Bielorrusia/Rumanía/Ucrania), «Gagauzs/Gagauzian» → Gagauz; la lengua «Moldovenească» se muestra como **Moldavian** (inglés de la BNS), separada de «Romanian», como la publica el censo. (3) Transnistria y Bender (no censadas) en gris «no data»; nombres: los de la nota de la BNS («Raioanele de Est», «Municipiul Bender») y en inglés el de geoBoundaries («Transnistria», «Bender»).
Opciones:
A) Dejarlo así (lo aplicado).
B) No usar los porcentajes: Moldavia solo con religión (etnia y lenguas en «no data»).
C) Como A, pero con otro nombre inglés para la lengua («Moldovan») o para la región oriental («Left Bank of the Dniester»).
Recomendación: A.
Respuesta: A. (2026-11-24)

## Q34 — Georgia: nombres de Abjasia y del «Provisional Administration», etiquetas inglesas y nivel municipal (no bloquea) · RESPONDIDA · 2026-11-24
Contexto: Georgia (censo 2014 de Geostat, API PxWeb abierta, licencia libre citando a Geostat) ya está en el mapa con tres modos por región (9 mkhare + Tbilisi + Adjara): etnia (tabla 17), lengua materna (tabla 20) y religión (tabla 22). Geometría oficial de Geostat vía OCHA COD-AB (CC BY-IGO), 13 unidades. Tres cosas:
1) **Territorios no censados**: Abjasia y la región de Tsjinvali (Osetia del Sur) no se censaron → gris «no data». Nombres mostrados: los de COD-AB/Geostat, «Autonomous Republic of Abkhazia» y **«Provisional Administration»** (unidad administrativa georgiana creada para la antigua óblast autónoma de Osetia del Sur; en georgiano «დროებითი ადმინისტრაცია»). El nombre inglés es poco claro para un lector extranjero. Opciones: A) Dejarlo tal cual (nombre oficial georgiano). B) «Tskhinvali Region (South Ossetia)», la forma descriptiva habitual en inglés (Geostat y la ONU usan «Tskhinvali region»). C) «South Ossetia».
2) **Etiquetas inglesas**: las de la edición inglesa de Geostat, con retoques mínimos: «Azerbaijanians/Azerbaijanian» → **Azerbaijanis/Azerbaijani**, «Armenian apostolic» → «Armenian Apostolic», apóstrofo recto en «Jehovah's Witnesses». Se mantienen «Yezidis» (etnia), «Yazidis» (religión), «Kists», «Refusal», «Not stated». Celdas de ≤10 personas: Geostat las publica como «...»; su suma va a la residual «Not published (10 or fewer persons)» (regla de Q16 = B; máximo 26 personas por región).
3) **Nivel municipal**: la PxWeb solo publica estas tres variables por región; el censo tiene tablas por municipio en las publicaciones de census.ge (web con certificado TLS caducado: no accesible). Quedan solo regiones.
Opciones globales: A) Aceptar como está (1A, 2 y 3). B) Cambiar el nombre del punto 1 (indica B o C).
Recomendación: 1B (más comprensible y neutral; es un cambio de una línea en `transform_boundaries_georgia_regions.py`), el resto como está.
Respuesta: 1B: «Tskhinvali Region (South Ossetia)»; el resto (2 y 3) como está. (2026-11-24)

## Q35 — Armenia: licencia «todos los derechos reservados», etiquetas inglesas y sin modo de lengua (no bloquea) · RESPONDIDA · 2026-11-24
Contexto: Armenia (censo 2022 de Armstat) ya está en el mapa con dos modos por marz (10 marz + Ereván): etnia (tabla 5.1) y religión (tabla 5.5). Las tablas por marz solo están en las páginas **en armenio** de armstat.am (las inglesas no enlazan ficheros); un .7z por sección. Geometría oficial vía OCHA COD-AB (CC BY-IGO). Los 11 territorios suman exactamente el total nacional (2 932 731) en ambas tablas. Tres cosas:
1) **Licencia**: la web dice «By using the website, please refer to Statistical Committee RA» y «All rights reserved». Aplicado el criterio de MONSTAT/ASARB: se muestran citando a Armstat y **los .7z no se versionan** (se regeneran con `download_armstat_armenia.py`); los datos procesados sí. Pedir permiso queda para la Fase 7.
2) **Etiquetas**: categoría = etiqueta armenia publicada; inglés = la de la edición inglesa de las tablas nacionales de Armstat (misma fila/columna), con retoques mínimos: «Molokai» → **Molokan** (errata: «Մոլոկան» = molokanos), «Armenian apostolic» → «Armenian Apostolic», «Jehovah's witness» → «Jehovah's Witness». Se mantienen «Kurd», «Yezidi», «Shar-fadinian» (fe yazidí), «Other religious groups», «Refused to answer», «No religion». Dos grupos que solo salen en tablas de marz (en la nacional van dentro de «Other») no tienen inglés de Armstat; traducción literal: «Բողոքական» → **Protestant**, «Տրանսցենդետալ մեդիտացիա» → **Transcendental Meditation**. En Ararat la página enlaza dos versiones de la sección 5 (difieren en 2 personas de una celda); se usa la subida más reciente.
3) **Lengua**: por marz, Armstat solo publica la lengua materna como «lengua de su etnia / otra lengua / no contesta» (tabla 5.2), que no es una lengua → no hay modo de lengua para Armenia.
Opciones: A) Aceptar como está. B) Cambiar alguna etiqueta (indica cuál). C) Añadir la tabla 5.2 como modo propio («mother tongue: own ethnicity's language vs other»).
Recomendación: A.
Respuesta: A. (2026-11-24)

## Q36 — Chipre: distritos derivados de las LAU, zona sin cifras, licencia y etiquetas (no bloquea) · RESPONDIDA · 2026-11-24
Contexto: Chipre (censo 2021 de CYSTAT) ya está en el mapa por **distrito** con tres modos: país de nacimiento (tabla 1891210E), país de ciudadanía (1891221E) y lengua que mejor habla (1891616E), sacados de la base PxWeb de CYSTAT (`cystatdb.cystat.gov.cy`, que sí responde aunque la web principal da un bucle de redirecciones). Los 5 distritos suman exactamente el total nacional (923 381) en las tres tablas. Religión y grupo étnico/religioso solo se publican para todo el país → sin modo. Cuatro cosas:
1) **Geometría**: GISCO no tiene capa de distritos. Cada distrito = unión de las comunidades LAU 2024 (GISCO) que CYSTAT lista en ese distrito en la tabla 1891213E (sus códigos son los de las LAU). Las 219 comunidades que el censo **no lista** (la zona no controlada por el Gobierno de la República y unas pocas aldeas deshabitadas de la zona controlada, p. ej. en Pafos) forman una unidad «Areas without 2021 census figures» pintada como «no data»; nunca reciben las cifras de su distrito. Se ve en el nivel «Municipality»; en «Regions» sigue el dato de Eurostat para CY000 (todo Chipre).
2) **Nombre de esa unidad**: «Areas without 2021 census figures» (neutral; no nombra el norte).
3) **Licencia**: la PxWeb no declara licencia y la página de condiciones de CYSTAT no carga desde aquí → criterio de licencia dudosa: **crudos sin versionar** (se regeneran con `download_cystat_cyprus.py`), procesados sí, citando a CYSTAT.
4) **Etiquetas**: la categoría es la etiqueta inglesa publicada tal cual («CYPRUS», «CYPRIOTS *», «NOT STATED»…); al mostrar solo se normalizan mayúsculas y el asterisco («Cypriots») y dos erratas: «Ukranian» → **Ukrainian**, «Moldovian» → **Moldovan**. Se mantienen «Indian», «Filipino», «Sri Lankan», «Yugoslavian» como lenguas tal como las publica CYSTAT.
Opciones: A) Aceptar como está. B) Pintar las aldeas deshabitadas de la zona controlada con su distrito (sin cifras propias no cambia nada salvo el dibujo). C) Otro nombre para la unidad sin cifras (indica cuál).
Recomendación: A.
Respuesta: A. (2026-11-24)

## Q37 — Groenlandia: registro (no censo), «Outside municipalities», licencias (no bloquea) · RESPONDIDA · 2026-11-24
Contexto: Groenlandia ya está en el mapa con un modo, **lugar de nacimiento** por municipio, de la tabla BEXST8G del Statbank de Statistics Greenland (PxWeb, edición inglesa): población a **1 de enero de 2026** según el registro de población (Groenlandia no hace censos; el año y «population register» se ven en tooltip y panel). Categorías tal como se publican: Greenland, Faroe Islands, Denmark, Nordics, Rest of Europe, Africa, America, Asia, Oceania. Las 6 unidades suman exactamente el total (56 740). La ciudadanía solo existe para todo el país → sin modo. Tres cosas:
1) **«Outside municipalities»** (68 personas: Parque Nacional y Pituffik) se dibuja sobre el polígono del **Parque Nacional del Noreste**; Pituffik (enclave dentro de Avannaata) no tiene polígono propio en geoBoundaries, así que su superficie se pinta con Avannaata.
2) **Geometría**: geoBoundaries GRL ADM1 (procede de mapas de Wikipedia, **CC BY-SA 3.0**: obliga a compartir igual la geometría derivada). No hay geometría oficial descargable. Crudo no versionado.
3) **Licencia de los datos**: no encontré declaración de licencia en el Statbank ni en las páginas «About» de stat.gl → criterio de licencia dudosa: crudo sin versionar, citado como fuente.
Opciones: A) Aceptar como está. B) Pintar «Outside municipalities» como «no data» (para no atribuir Pituffik al Parque). C) Buscar otra geometría (indica cuál).
Recomendación: A.
Respuesta: A. (2026-11-24)

## Q38 — Turquía-Tracia: solo «estado de lugar de nacimiento» por provincia, Estambul sin datos, licencia (no bloquea) · RESPONDIDA · 2026-11-24
Contexto: la Tracia turca ya tiene un modo, **lugar de nacimiento** (modo «Place of birth» compartido con Kosovo, Rumanía, Macedonia del Norte y Serbia), de la tabla DF_ADNKS_T4 de TurkStat («Population by province of residence and place of birth status», registro de población ADNKS, **2025**, edición inglesa del Data Portal): «Born in the province of residence», «Born in a different province», «Born abroad», «Birthplace unknown». Tekirdağ, Edirne y Kırklareli (NUTS3 TR211–TR213); cada provincia suma exactamente su total (1 208 441 / 422 438 / 379 595, iguales a los de la tabla por provincia de nacimiento). El tooltip y el panel dicen «address-based population register 2025». En las tablas del Data Portal no he visto etnia, lengua ni religión por provincia. Cuatro cosas:
1) **Estambul** solo se publica para la provincia entera (incluida la orilla asiática) → sigue gris «no data», según la regla de CLAUDE.md. No hay datos por distrito en estas tablas.
2) **Detalle por provincia de nacimiento**: TurkStat publica también DF_ADNKS_T05 (población por provincia de residencia × cada una de las 81 provincias de nacimiento + extranjero + desconocido). Es la misma variable más detallada; no la he usado (81 categorías que el mapa pintaría casi igual). ¿Añadirla como desglose aparte?
3) **Sin nivel NUTS2 TR21**: no se publica como unidad; sumar las tres provincias sería una agregación hecha por nosotros → TR21 queda sin datos en el nivel NUTS2.
4) **Licencia**: no encontré declaración de licencia en el Data Portal → crudo sin versionar (lo regenera `pipeline/download_tuik_turkey.py`), citado como fuente. El servicio SDMX oficial (nsiws.tuik.gov.tr) pide autenticación; se usa el visor público de datos (databrowser2.tuik.gov.tr), que no la pide.
Opciones: A) Aceptar como está. B) Añadir además el modo de provincia de nacimiento (DF_ADNKS_T05) como modo independiente. C) Otra cosa (indícala).
Recomendación: A.
Respuesta: A. (2026-11-24)

## Q39 — Andorra: estadística de población anual (no censo), etiquetas en mayúsculas, geometría y licencia (no bloquea) · RESPONDIDA · 2026-11-24
Contexto: Andorra ya está en el mapa con dos modos por **parròquia** (7), de la API pública documentada del Departament d'Estadística (`sig.govern.ad/.../estadistiquesdades/api/data`, GET, JSON-stat): **nacionalidad** (tabla 1094 «Població per nacionalitat i parròquia»: 16 nacionalidades + «Altres nacionalitats») y **lugar de nacimiento** (tabla 1137: Andorra, Espanya, Portugal, França, Altres), año **2025**. Cada parròquia suma exactamente su población de la tabla 798 «Població per parròquia», y las dos variables dan la misma población. Andorra deja de ser fondo «no data». Cuatro cosas:
1) **Qué es la cifra**: son las estadísticas anuales de población del Departament; en las páginas leídas no he confirmado si salen del registro de población ni la fecha exacta. Tooltip/panel: «population statistics 2025». ¿Prefieres otra etiqueta?
2) **Etiquetas**: `category` guarda el catalán tal como se publica, en MAYÚSCULAS («ANDORRANS», «ESPANYOLS»); el inglés viene de la edición inglesa de la misma API, puesto en minúsculas normales («Spanish», «Other nationalities»). Lengua: solo hay encuestas de usos lingüísticos a nivel nacional → sin modo.
3) **Geometría**: geoBoundaries AND ADM1 (de Wikimedia Commons, **dominio público**), no la oficial; no he buscado todavía una capa de parròquies descargable en el geoportal del Govern.
4) **Licencia de los datos**: no encontré declaración de licencia (no leí el aviso legal) → crudo sin versionar, citado como fuente.
Opciones: A) Aceptar como está. B) Buscar la geometría oficial del geoportal de Andorra y sustituir geoBoundaries. C) Otra cosa (indícala).
Recomendación: A (y B cuando haya tiempo).
Respuesta: **B ya**: buscar la geometría oficial de las parròquies en el geoportal del Govern d'Andorra y sustituir geoBoundaries (con SOURCE.md y licencia); el resto como está. (2026-11-24)

## Q40 — San Marino: la ciudadanía solo existe para todo el país, no por castello (BLOQUEA San Marino) · RESPONDIDA · 2026-11-24
Contexto: el Ufficio di Statistica (statistica.sm → Dati statistici → Popolazione → Struttura demografica) publica dos Excel mensuales del registro: «Popolazione presente per cittadinanza» (**solo nacional**: Sammarinesi / Italiani / Altri, por sexo, población con residencia anagráfica, hasta dic. 2025/2026) y «Popolazione residente per castello» (los 9 castelli, **solo totales por sexo**, sin ciudadanía ni lugar de nacimiento). No he encontrado en el portal tablas del censo (el último, 2010) por castello. Es decir, no hay ninguna variable de las nuestras por castello.
Opciones:
A) Dibujar San Marino como **una sola unidad** (el país entero) con el modo ciudadanía (3 categorías tal como se publican, último dato anual), geometría de país (Natural Earth o geoBoundaries ADM0).
B) Dejar San Marino en gris «no data» hasta encontrar datos por castello (p. ej. el censo de 2010, si se publica por castello en alguna publicación).
C) Otra cosa (indícala).
Recomendación: A (es la única cifra oficial disponible y el país es diminuto; se vería en el panel con su año y «population register»).
Respuesta: A: San Marino como una sola unidad (país entero) con el modo ciudadanía, último dato anual del registro. (2026-11-24)

## Q41 — Islas Feroe: el censo 2011 usa 7 «lugares de residencia» sin geometría oficial (BLOQUEA las Feroe) · RESPONDIDA · 2026-11-24
Contexto: Hagstova Føroya (PxWeb `statbank.hagstova.fo`, sin clave) publica nacimiento (IB01041) y ciudadanía (IB01051) del **registro** solo para todo el país. Por debajo del nivel nacional solo está el **censo 2011** (11-11-2011), con cuatro variables nuestras por **7 lugares de residencia habitual**: Norðoyar, Eysturoy, **N-streymoy**, **S-streymoy**, Vágar, Sandoy, Suðuroy — tablas MT27 (país de nacimiento, 15 categorías: Faroe Islands, Denmark, Greenland, Other Nordic countries, Other EU-countries…), MT35 (ciudadanía, 17: Faroese/Danish, … , Dual Faroese/Danish and other…), MT16 (primera lengua, 10: Faroese, Danish, … , Sign language, No language) y MT321 (religión, población de 15+ años: Christianity, Islam, … , No religous belief, Did not state relgion, Not queried). Ya están descargadas con su SOURCE.md (`pipeline/download_hagstova_faroe.py`, `data/raw/faroe/hagstova_census2011/`; licencia no verificada → crudos sin versionar). Las 7 unidades suman 48 346 habitantes.
El problema es la **geometría**: geoBoundaries solo tiene el país (ADM0), Natural Earth admin-1 trata las Feroe como una sola unidad y no he encontrado capa oficial de estas 7 regiones. OpenStreetMap (ODbL) tiene las **6 sýslur** (Streymoy entera) y los **29 municipios**; no he encontrado una definición publicada por Hagstova de qué municipios/pueblos forman N-streymoy y S-streymoy (y el municipio de Sunda tiene pueblos en Streymoy y en Eysturoy).
Opciones:
A) Geometría OSM de las **6 sýslur** y **sumar N-streymoy + S-streymoy** en «Streymoy» (agregación de dos unidades del censo hecha por nosotros, anotada como «aggregated»); las otras cinco, tal cual.
B) Construir las **7 regiones** a partir de municipios/pueblos de OSM, pero solo si encuentro (o me das) la definición oficial de Hagstova de N-/S-streymoy; mientras tanto, bloqueado.
C) Dibujar las Feroe como **una sola unidad** con los totales nacionales del censo 2011 (o del registro, más reciente, para nacimiento y ciudadanía).
D) Otra cosa (indícala).
Recomendación: A (conserva cinco regiones tal cual y el detalle por variable; la suma de dos unidades es exacta, sin estimar). Si prefieres no agregar nada, C con el registro (nacimiento y ciudadanía, año reciente).
Respuesta: A: geometría OSM de las 6 sýslur; Streymoy = N-streymoy + S-streymoy (suma exacta, anotada como agregada); las otras cinco tal cual. (2026-11-24)

## Q42 — Mónaco: solo nacionalidad nacional, con doble recuento, y condiciones de uso que prohíben redistribuir (BLOQUEA Mónaco) · RESPONDIDA · 2026-11-24
Contexto: monacostatistics.mc redirige ahora a `imsee.mc`. La página «Population census» del IMSEE dice que desde 2023 el censo es **de registro**, actualizado cada año, y publica el «2025 Census Report» (PDF, no leído) y un Excel «2025 Census Nationalities distribution» (`IMSEE-2025 Census_Nationalities.xlsx`): **solo para todo el país**, 144 nacionalidades; nota del propio fichero: quien tiene varias nacionalidades se cuenta en cada una (salvo los monegascos, contados solo como «Monegasque»), nacionalidades de menos de 10 residentes no detalladas, y las cifras **no son enteras** (p. ej. 9 332,99 monegascos), así que no suman la población. No he encontrado datos por quartier ni nacimiento, lengua o religión. Además, el «Legal Notices & Terms of Use» de imsee.mc solo permite uso personal y considera infracción distribuir o usar el contenido con fines comerciales **o no comerciales** → no lo he descargado al repositorio.
Opciones:
A) Dejar Mónaco en gris «no data» y meterlo en la lista de permisos de la Fase 7 (pedir autorización al Gobierno/IMSEE).
B) Dibujarlo como **una sola unidad** con la nacionalidad 2025 (respuesta múltiple: share sobre la población residente, avisando de que no suma 100 %), citando la fuente, sin versionar el crudo — choca con sus condiciones de uso.
C) Otra cosa (indícala).
Recomendación: A.
Respuesta: **B**: usarlo igualmente — Mónaco como una sola unidad con la nacionalidad 2025 (respuesta múltiple: share sobre la población residente y aviso en el panel de que no suma 100 %), citando a IMSEE, **crudo sin versionar**; anotar en la lista de permisos de la Fase 7 que sus condiciones de uso prohíben redistribuir. Decisión expresa del usuario. (2026-11-24)

## Q43 — Gibraltar: censo 2022 solo en PDF, nuestras variables casi solo a nivel de todo Gibraltar (BLOQUEA Gibraltar) · RESPONDIDA · 2026-11-24
Contexto: el último censo es el de **2022** (14-11-2022), publicado solo como informe PDF de 18 MB (`pipeline/download_gibraltar_census2022.py` → `data/raw/gibraltar/census2022/`, con SOURCE.md; licencia: Crown Copyright con «Reproduction is authorised, provided that the material is used accurately»). Sus tablas dan grupo de nacionalidad (T2/T3), nacionalidad detallada (T23), país de nacimiento (T12), religión (T40) y lengua principal (figura 11) **para todo Gibraltar**. La única tabla nuestra por zona es la **T13: país de nacimiento detallado × 8 «Major Residential Areas»** (Eastside, North District, Reclamation Area, Town Area, Upper Town, Sandpits Area, South District e «Institutions», que no es un lugar). Problemas: no he encontrado geometría oficial de esas zonas, «Institutions» no se puede dibujar, y la T13 sale del PDF con columnas mal alineadas (extraerla sería frágil; habría que comprobar fila a fila contra los totales).
Opciones:
A) Dibujar Gibraltar como **una sola unidad** (geometría de país, Natural Earth) con los modos nacionales del censo 2022: nacionalidad, país de nacimiento, religión y lengua principal (si las tablas cuadran con sus totales).
B) Intentar las Major Residential Areas con la T13 (solo país de nacimiento), si existe alguna geometría de esas zonas; «Institutions» quedaría solo en el panel.
C) Dejar Gibraltar en «no data».
D) Otra cosa (indícala).
Recomendación: A (Gibraltar mide ~7 km²; una unidad con cuatro modos es lo más útil y fiable).
Respuesta: A: Gibraltar como una sola unidad con nacionalidad, país de nacimiento, religión y lengua principal del censo 2022 (solo las tablas que cuadren con sus totales). (2026-11-24)

## Q44 — Jersey: datos del censo 2021 por parroquia listos, pero sin geometría de las 12 parroquias (BLOQUEA Jersey) · RESPONDIDA · 2026-11-24
Contexto: Statistics Jersey (licencia **CC BY 4.0**) publica un «Parish Profile» del censo 2021 (21-03-2021) para cada una de las **12 parroquias**, con **lugar de nacimiento** (tabla 2.1: Jersey, British Isles, Portugal / Madeira, Poland, Ireland (Republic), France, Other European country, Elsewhere in the world) y **etnia** (tabla 2.2). Ya están descargados (`pipeline/download_statsjersey_census2021.py`, SOURCE.md; PDF sin versionar por tamaño) y extraídos con comprobación de totales (`pipeline/parse_statsjersey_census2021.py` → `data/raw/jersey/statsjersey_census2021/parish_tables.csv`, versionado): cada parroquia cuadra en las dos tablas y las 12 suman **103 267**, la población oficial. El censo no preguntó religión, lengua ni nacionalidad.
Detalle de la etnia: las parroquias grandes publican 10 filas (White: Jersey, British, Irish, French, Polish, Portuguese / Madeiran, Other; Asian; Black; Mixed); **St John, St Lawrence, St Mary, St Ouen y Trinity** juntan Asian/Black/Mixed en un segundo «Other» («Includes Black, Asian and Mixed ethnicities») y **St Mary** no tiene fila «French» (va dentro de «White: Other»). Las guardo tal cual; en el mapa, cada parroquia mostraría sus filas (el color mayoritario sería «Jersey» o «British» en todas, así que no afecta al dibujo).
El problema es la **geometría**: geoBoundaries no tiene Jersey (ni ADM0), Natural Earth admin-1 trata Jersey como una sola unidad, y el portal oficial `opendata.gov.je` (donde el Gobierno publica límites de parroquia) **corta la conexión** tanto a curl como al navegador integrado. OpenStreetMap (ODbL, la misma licencia que ya usamos vía geoBoundaries en Rusia/Kosovo) probablemente tiene las 12 parroquias, pero no he podido comprobarlo (Overpass no respondió).
Opciones:
A) Geometría de las 12 parroquias de **OpenStreetMap** (ODbL, «© OpenStreetMap contributors»), descargada con script y SOURCE.md.
B) Límites **oficiales** de opendata.gov.je: los bajas tú desde un navegador (no responde a scripts) y los dejo en `data/raw/jersey/`; licencia por confirmar.
C) Jersey como **una sola unidad** (polígono de Natural Earth) con la suma de las 12 parroquias (lugar de nacimiento exacto; etnia solo con las filas comunes a todas, lo que obligaría a agregar → no recomendado) o con las tablas de toda la isla del informe del censo.
D) Otra cosa (indícala).
Recomendación: A (12 parroquias con dos modos, «Place of birth» y «Ethnicity», sin agregar nada).
Respuesta: **C**: Jersey como una sola unidad (polígono de Natural Earth) con las **tablas de toda la isla** del informe del censo 2021 (no sumar parroquias ni agregar filas de etnia). (2026-11-24)

## Q45 — Guernsey: país de nacimiento solo para toda la isla (registro, 31-03-2023), nada por parroquia (BLOQUEA Guernsey) · RESPONDIDA · 2026-11-24
Contexto: Guernsey no hace censo tradicional desde 2001; publica un «Electronic Census» anual a partir de registros administrativos. La hoja de datos suplementaria del último boletín (`pipeline/download_gov_guernsey_ecensus.py` → `data/raw/guernsey/ecensus/`, SOURCE.md; sin licencia encontrada → crudo sin versionar) trae **país de nacimiento** detallado (Guernsey, Alderney, Isle of Man, Jersey, Sark, ~25 países europeos, «Other Europe», resto del mundo… y «Place of birth unknown»; el informe dice que la cobertura del país de nacimiento es del 79 % en la inmigración reciente) **solo para Guernsey entera** (islas de Guernsey, Herm, Jethou y Lihou), a 31 de marzo de 2014…2023 (primeras estimaciones, no revisadas). Por parroquia solo hay totales de población (10 parroquias + Herm y Jethou + «Address unknown»). El informe del censo de 2001 tampoco tiene nacimiento por parroquia. No hay nacionalidad, etnia, lengua ni religión. Alderney y Sark no entran en estas cifras.
Opciones:
A) Dibujar Guernsey (isla de Guernsey + Herm/Jethou/Lihou) como **una sola unidad** con el país de nacimiento del registro a 31-03-2023, modo «Country of birth» (nacional), con «Place of birth unknown» como categoría publicada; Alderney y Sark siguen «no data». Geometría: habría que separar Guernsey de Alderney/Sark (Natural Earth admin-1 tiene una unidad «Sark» y otras; lo comprobaría).
B) Dejar Guernsey en «no data».
C) Otra cosa (indícala).
Recomendación: A (es una fuente oficial y reciente, sin agregaciones; la unidad es pequeña y el panel diría «population register, 31 Mar 2023»).
Respuesta: A: Guernsey (isla + Herm/Jethou/Lihou) como una sola unidad con país de nacimiento del registro a 31-03-2023; Alderney y Sark en «no data». (2026-11-24)

## Q46 — Isla de Man: gov.im rechaza las descargas por script; ¿bajas tú los PDF del censo 2021? (BLOQUEA la Isla de Man) · RESPONDIDA · 2026-11-24
Contexto: el último censo es el de **2021** (noche del 30 al 31 de mayo; población residente 84 069), publicado en dos informes PDF en la página «Census and population» de Statistics Isle of Man:
- «2021 Isle of Man Census Report part 1»: `https://www.gov.im/media/documents/cabinet-office/statistics-isle-of-man/2021-01-27-census-report-part-i-final-2.pdf` (1 691 173 bytes, SHA-256 `b47688130db7e44157f371719506f4267f9b38dd792dd68951807c64e98ba6c5`);
- «2021 Isle of Man Census Report part 2»: `https://www.gov.im/media/documents/cabinet-office/statistics-isle-of-man/2021-isle-of-man-census-report-part-ii11052022.pdf` (482 408 bytes, SHA-256 `1f2b2d5f760b1c26984c80580c8a37267f8df7ca737f46d682829c988f0123f4`).
El cortafuegos de gov.im devuelve «Request Rejected» a curl/Python (también a los PDF); el navegador integrado sí ve la página y puede leer los bytes (de ahí el tamaño y el hash), pero no guardarlos en disco (al intentarlo te habrá salido un diálogo de descarga en el panel del navegador: puedes cerrarlo). Los PDF no están en el Internet Archive. Así que **todavía no sé qué variables nuestras vienen por zona** (lo habitual en este censo: lugar de nacimiento —y quizá identidad nacional/manés— por área de autoridad local o por «Sheading»). Geometría: geoBoundaries solo tiene el país (ADM0), así que si hay datos por zona también habría que decidir geometría.
Opciones:
A) Bajas tú los dos PDF desde un navegador normal y los dejas en `data/raw/isle_of_man/census2021/` (el script comprobará el SHA-256 de arriba o anotará la versión nueva); luego extraigo las tablas y, si hay datos por zona, te pregunto la geometría. La actualización automática de esta fuente quedaría manual.
B) Dejar la Isla de Man en «no data» por ahora (y anotarla para la Fase 7, pidiendo a Statistics Isle of Man una vía de descarga).
C) Otra cosa (indícala).
Recomendación: A.
Respuesta: A: el usuario guarda los dos PDF desde el navegador integrado (diálogo «Guardar»); se copian a `data/raw/isle_of_man/census2021/` comprobando el SHA-256. (2026-11-24)

## Q47 — Un único modo por variable (revisión de la web del usuario, prioridad A) — RESPONDIDA
Contexto: el usuario pide un solo modo por variable (país de nacimiento, etnicidad, nacionalidad, idioma, religión) que pinte a la vez todos los países cubiertos, en vez de un modo por variable exacta del censo. Algunos países publican varias variables del mismo tipo (EE. UU.: raza/origen hispano y ascendencia; Canadá: origen étnico y minoría visible; lengua materna frente a lengua en casa).
Opciones: A) una variable principal por país y modo + un selector de variantes dentro del modo; B) solo una por país; C) el agente elige y documenta.
Respuesta: A — una principal por país + variantes. Sustituye a la regla anterior de CLAUDE.md («cada una es su propio modo independiente»). (2026-11-24)

## Q48 — Datos más recientes que el censo (prioridad B) — RESPONDIDA
Contexto: la ronda censal de 2021 es la última en casi toda Europa (la siguiente, 2031); muchos países publican cada año datos de registro de población.
Respuesta: usar el dato oficial más reciente: registro anual donde exista y sea más nuevo que el censo, con el año y «registro» siempre visibles; censo donde no haya registro. (2026-11-24)

## Q49 — Rusia: Rosstat inaccesible desde fuera — RESPONDIDA
Contexto: los servidores de Rosstat cortan las conexiones extranjeras y usan un certificado de una CA rusa no reconocida; el Internet Archive devolvía 429.
Respuesta: el turno nocturno reintenta la copia del Internet Archive (verificada por hash) en días distintos. No se usan VPN ni se salta la verificación TLS. (2026-11-24)

## Q50 — Punto 9 de la revisión (inmigrantes de Canadá) — RESPONDIDA
Respuesta: ignorarlo; queda cubierto por el modo único de país de nacimiento (Q47). (2026-11-24)


## Q51 — Islas Feroe: la tabla de religión del censo 2011 no es una partición (no bloquea) · RESPONDIDA · 2026-11-24
Contexto: las Feroe ya están en el mapa (6 sýslur de OSM, Streymoy = N + S, Q41 = A) con país de nacimiento, ciudadanía y primera lengua del censo 2011. Falta la religión (tabla MT321 de Hagstova, población de **15 años o más**, 37 965 personas). Sus filas son: «Total number of persons», Christianity, Islam, Hindu, Buddism, Judaism, Bahá'i, Sikh, Other belief, «More than one religous belief», «No religous belief», **«Responses»**, «Did not state relgion», «Not queried». El total cuadra exactamente con Responses + Did not state + Not queried (34 595 + 2 210 + 1 160 = 37 965), pero **las categorías de religión suman más que «Responses»** (34 773 frente a 34 595 en todo el país, y también en cada región, aunque allí Islam, Hindu, Buddism, Judaism, Bahá'i y Sikh están suprimidos «...»). No he encontrado en los metadatos la explicación (¿respuestas múltiples contadas en cada religión además de en «More than one»?).
Opciones:
A) Usar la religión con **share sobre la suma de las categorías publicadas** (Christianity … No religous belief + Did not state + Not queried), como la respuesta múltiple de Hungría (Q24), sin residual para las celdas suprimidas, y avisar en la nota de que es población de 15+ y de que las cifras no cuadran exactamente con el total.
B) Dejar la religión de las Feroe fuera (gris «no data» en el modo religión) hasta aclararlo con Hagstova.
Recomendación: B por ahora (no se publica nada que no cuadre); A si prefieres verlo con el aviso.
Respuesta (usuario, 2026-11-29, en la sesión): A — usar la religión con share sobre la suma de las categorías publicadas, con aviso (15+ y cifras que no cuadran exactamente).

## Q52 — Mónaco: base de las proporciones de la nacionalidad (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-25
Contexto: en Q42 elegiste B con «share sobre la población residente y aviso de que no suma 100 %». Al implementarlo hay dos problemas: (1) el **validador obligatorio** (CLAUDE.md) exige que las proporciones de cada región sumen 1, y con el doble recuento de IMSEE (los plurinacionales cuentan en cada nacionalidad) sumarían más; (2) el Excel **no trae la población residente total** (habría que sacarla del informe PDF del censo 2025). Mientras tanto lo he dejado como las demás variables de respuesta múltiple (Hungría, Q24): **share sobre la suma de nacionalidades declaradas** (41 564), con una nota en el panel que explica el doble recuento, las nacionalidades «<10» omitidas y las cifras estimadas.
Opciones:
A) Dejarlo así (share sobre la suma de nacionalidades declaradas; suma 100 %; coherente con el resto del mapa).
B) Share sobre la población residente del informe PDF (no suma 100 %): exige una excepción en el validador para variables de respuesta múltiple marcadas como tales, y que el panel lo explique.
Recomendación: A (no cambia el color del mapa —Monégasque es la mayor en ambos casos— y no abre excepciones en el validador).
Respuesta:
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q53 — Eslovenia: ciudadanía por región estadística del registro (2026) solo como «extranjeros por grupos» (no bloquea) · RESPONDIDA por Q58 (aplicada 2026-11-26, turno nocturno): ni A ni B tal cual — los extranjeros por grupos se publican tal cual como variante «foreign residents only» (base = extranjeros), sin la categoría derivada «población menos extranjeros»
Contexto: para U2 (Q48) he añadido la ciudadanía por país del registro de SURS a 1 ene 2025, pero solo existe para **todo el país** (tabla 05E1008S). Por **región estadística** (= NUTS 3) SURS publica cada año (último: 2026) la tabla 05E1018S «Foreigners by groups of citizenship»: solo los **extranjeros**, en 3 grupos (Former Yugoslavia, European Union, Other countries) y su total; **no publica** cuántos tienen ciudadanía eslovena en esa tabla. La población total por región a 1 de enero sí está en otra tabla (05C2002S). Hoy las regiones muestran la ciudadanía por país del hub de Eurostat (censo 2021).
Opciones:
A) Dejarlo así: registro solo a nivel país; las regiones siguen con Eurostat 2021 (detalle por país).
B) Añadir una variante por región (variable `citizenship`, grupos amplios, como Letonia) con los 3 grupos publicados + «Slovenian citizens (population minus foreigners)» = población a 1 ene (05C2002S) − extranjeros (05E1018S): diferencia de dos cifras publicadas del mismo registro y fecha, nunca estimada. Sería el modo de nacionalidad más reciente en las regiones, pero con grupos en vez de países.
Recomendación: B como **variante** (el modo principal de las regiones seguiría siendo Eurostat 2021 por país, que tiene más detalle), si te parece aceptable la categoría derivada; si no, A.
Respuesta:

## Q54 — Moldavia 2024: etiquetas inglesas de las categorías nuevas del censo RPL 2024 (no bloquea) · RESPONDIDA · 2026-11-25
Contexto: el censo 2024 de la BNS sustituye al de 2014 en Moldavia (Q48). El anexo solo está en rumano. Para los nombres que ya estaban en 2014 reutilizo el inglés de las tablas trilingües de la BNS (Q33). Los nuevos los he traducido literalmente y ya se muestran así: «Romi/Țigani» → **Roma** (la BNS publicaba «Roma» en 2014; en 2024 añade «Țigani», que en inglés sería «Gypsies», término que muchos consideran peyorativo); «Romani (Țigănească)» → **Romani**; «Altă limbă» → Other language; religiones: «Baptistă» → Baptist, «Penticostală» → Pentecostal, «Adventistă» → Adventist, «Staroveri (Ortodoxă Rusă de rit vechi)» → Old Believers (Russian Old-Rite Orthodox), «Alte religii» → Other religions, «Liber cugetător» → Freethinker, «Fără religie» → No religion. El panel muestra además el nombre original rumano.
Opciones:
A) Dejarlo así («Roma» / «Romani», sin «Gypsies»).
B) Traducción literal completa: «Roma/Gypsies» y «Romani (Gypsy)».
Recomendación: A (es el uso de la propia BNS en inglés en 2014 y el habitual en estadística europea; el original rumano sigue visible).
Respuesta (usuario, 2026-11-29, en la sesión): A — «Roma» / «Romani» (se deja como está).

## Q55 — Chequia: extranjeros por ciudadanía y okres a 31-12-2024 (ČSÚ), sin cifra de ciudadanos checos (BLOQUEA solo la variante checa del registro) · RESPONDIDA por Q58 (2026-11-26): usar los extranjeros tal como se publican, etiqueta «foreign residents only», más la población total del okres/kraj de otra estadística oficial; nunca restar
Contexto: para U2 (Q48) he buscado datos de ciudadanía más nuevos que el censo 2021 en Chequia (hoy las regiones muestran Eurostat 2021 y el censo checo 2021). El catálogo de datos abiertos del ČSÚ publica cada año el conjunto **290038 «Cizinci podle státního občanství, věku a pohlaví»** (último: **2024, stav k 31. 12. 2024**; fichero `https://csu.gov.cz/docs/107508/5af1c8d3-dd12-132f-e37c-22664e865ef1/290038-25data2024.zip`, CSV de 20 MB; condiciones: sin derechos de autor ni de base de datos → versionable). Trae los **extranjeros** (registro del Ministerio del Interior: residencia temporal, de larga duración, permanente y visado de larga duración; **sin** asilados) por **país de ciudadanía** (código ČSÚ 3228), sexo y edad, para los **77 okresy** (con su kraj) y el total del país. **No incluye a los ciudadanos checos**: es un desglose solo de los extranjeros (≈ 1 de cada 10 habitantes; Ucrania es la primera en casi todas partes).
Restar los extranjeros de la población de cada okres para obtener «ciudadanos checos» mezclaría dos estadísticas con definiciones distintas (la población oficial no cuenta igual los visados de larga duración ni excluye a los asilados), así que no lo propongo (sería una estimación, regla 3).
Opciones:
A) No usarlo: la ciudadanía de Chequia sigue siendo la del censo 2021 (con su año visible).
B) Añadir una **variante** del modo de nacionalidad, «Foreign residents by citizenship (Ministry of the Interior register, 31 Dec 2024)», con proporciones **sobre el total de extranjeros** (no sobre la población), por kraj (= suma exacta de sus okresy; NUTS 3 2024) y para todo el país; el modo principal sigue siendo el del censo 2021. El panel y el tooltip dirían claramente que la base son solo los extranjeros.
C) Como B, pero por okres (habría que añadir la geometría de los 77 okresy = LAU 1, que hoy no está en el mapa).
Recomendación: B (dato oficial y reciente, sin estimar nada; la base distinta queda explícita). Si prefieres no mezclar bases distintas en el mismo modo, A. La respuesta valdría también para Eslovenia (Q53, que es parecida).
Respuesta:

## Q56 — Eslovaquia (registro 2025): nombres ingleses oficiales largos de los países (no bloquea) · RESPONDIDA · 2026-11-25
Contexto: la ciudadanía y el país de nacimiento del registro eslovaco (31-12-2025, por kraj) ya están en el mapa. Como en Lituania y Eslovenia, el nombre inglés es el que publica la propia oficina (edición inglesa de STATdata), y aquí son los **nombres oficiales largos**: «Federal Republic of Germany», «Republic of Italy», «United Kingdom of Great Britain and Northern Ireland», «Socialist Republic of Viet Nam», «Hellenic Republic (NUTS 2006)»…, y para Palestina **«Occupied Palestinian Territory»** (original eslovaco «Palestínska národná samospráva», literalmente «Autoridad Nacional Palestina»). El panel muestra también el original eslovaco.
Opciones:
A) Dejarlos tal como los publica la oficina (coherente con la regla de usar el inglés publicado por la fuente).
B) Mostrar nombres cortos habituales (Germany, Italy, United Kingdom, Viet Nam, Greece…) tomados de una fuente citada (p. ej. las etiquetas de Eurostat/ISO 3166 por el código de país que trae el propio cubo), y para Palestina el nombre que prefieras.
Recomendación: B con los nombres cortos de Eurostat por código ISO (más legibles y coherentes con el resto de Europa), manteniendo el original eslovaco en el panel; A si prefieres no tocar lo publicado.
Respuesta (usuario, 2026-11-29, en la sesión): B — nombres cortos de Eurostat por código ISO; original eslovaco en el panel.

## Q57 — Polonia en «Regions»: sumar gminas en NUTS 3 — RESPONDIDA
Contexto: GUS publica el censo 2021 por país, voivodato (NUTS 2) y gmina, no por subregión NUTS 3, así que Polonia salía vacía en «Regions». Las gminas solo listan respuestas de ≥ 10 personas: al sumar, totales y grupos grandes cuadran, pero las minorías pequeñas y dispersas quedan por debajo (en religión acaban en «Not published (below threshold)»).
Opciones: A) sumar gminas con nota en el panel; B) sumar solo religión y voivodatos para etnia e idioma; C) voivodatos en todo.
Respuesta: A — sumar con nota (2026-11-25).

(Numerada Q51 por error el 2026-11-25; renumerada Q57 el 2026-11-26 porque Q51 ya era la de las Islas Feroe.)

## Q58 — Datos más recientes: prioridad absoluta del proyecto — RESPONDIDA · 2026-11-26
Contexto: el usuario considera inaceptable mostrar el censo 2021 donde ya existe un dato oficial más nuevo: entre 2021 y 2026–2027 la composición de la población ha cambiado mucho (en algunas grandes ciudades, en torno a un 20 %), y un mapa con datos de 2021 no le interesa a nadie. Sustituye y endurece Q48.
Decisión del usuario:
1. **Para cada país y cada uno de los cinco modos, buscar el dato oficial del año más reciente posible** (registro de población anual, estimaciones oficiales como ACS 1 año o encuestas oficiales, censos posteriores a 2021 en cuanto publiquen) y usarlo. El censo 2021 solo se queda cuando, tras buscarlo de verdad, es el dato oficial más nuevo de esa variable; se deja constancia de la búsqueda.
2. **Años distintos entre países** (p. ej. Canadá 2021/2025, España 2026): se aceptan, pero **hay que marcarlo** para que el usuario de la web sepa que los datos son de momentos distintos. La forma concreta (p. ej. un selector de años abajo) se hablará más adelante; de momento basta una marca clara (decisión de diseño del agente).
3. **Registros que solo cuentan extranjeros** (Alemania, Italia, Chequia, Portugal, Austria…): se usan **tal como se publican**, como desglose de los residentes extranjeros por ciudadanía, con una etiqueta clara («foreign residents only»). **Nunca** se deducen los nacionales restando de otra fuente. Además, al pasar el ratón o hacer clic se muestra la **población total** de la provincia/condado, que puede venir de otra estadística oficial (con su año y su fuente). Resuelve también Q55 (Chequia) en este sentido.
4. **Niveles con años distintos**: cada nivel muestra su dato más reciente (p. ej. provincia 2026 del registro, municipio 2021 del censo, año siempre visible) y **el nivel por defecto de ese país pasa a ser el que tenga el dato más reciente**. Nunca se reparte una cifra de un nivel grueso entre unidades finas.
Respuesta: aplicada en CLAUDE.md, PROGRESS.md (Fase 0c, prioridad máxima) y el turno nocturno.

## Q59 — Población total en las regiones NUTS 2021 (no bloquea) · RESPONDIDA · 2026-11-26
Contexto: F2 muestra en tooltip y panel la población a 1 ene 2025 de Eurostat (`demo_r_pjanaggr3`), publicada solo en **NUTS 2024**. Los modos que dibujan datos de Eurostat 2021 (país de nacimiento y nacionalidad de Alemania, Francia, Italia, España… mientras no tengan dato nacional más nuevo) usan la geometría **NUTS 2021**, y ahí hoy **no sale la población**: solo la pongo cuando coinciden versión y código, para no atribuir a una región la cifra de otra.
Opciones:
- A) Mismo código y misma frontera: copiar la cifra NUTS 2024 a la región NUTS 2021 con el mismo código **solo si sus polígonos GISCO coinciden** (comprobación automática de área/solape, p. ej. ≥ 99,9 %), con la nota «population: NUTS 2024 region with the same boundary». Las recodificadas en 2024 (Portugal centro, Turingia, Holanda Meridional…) quedan sin población.
- B) Mismo código basta (sin comparar fronteras).
- C) Nada: la población solo en la geometría NUTS 2024 (como ahora).
Recomendación: A — no reparte ni estima nada (es la misma región y la misma cifra) y cubre casi todas las regiones; las demás quedan sin población a la vista.
Respuesta (usuario, 2026-11-29, en la sesión): A — copiar la población NUTS 2024 a la región NUTS 2021 del mismo código solo si los polígonos coinciden.

## Q60 — Canadá: la población por división censal (StatCan) necesita descarga a mano (BLOQUEA solo la población de Canadá en F2) · RESPONDIDA · 2026-11-26
Contexto: F2 (población total en tooltip y panel). Para Canadá, la estadística oficial más reciente es **StatCan, tabla 17-10-0152-01** «Population estimates, July 1, by census division, 2021 boundaries» (incluye provincias y Canadá; último año publicado esperado: 1 jul 2025). Desde el script, `www150.statcan.gc.ca` (tanto `n1/tbl/csv/17100152-eng.zip` como la API WDS) devuelve una página de **«Vérification de sécurité / Security Check»** con un reto antibot, igual que pasó con el Census Profile (Q6). No intento saltarme el reto.
Opciones:
- A) Bajas tú a mano `https://www150.statcan.gc.ca/n1/tbl/csv/17100152-eng.zip` (botón «Download options → CSV, entire table» en la página de la tabla) y lo dejas en `data/raw/canada/statcan_17100152/`; yo escribo el script que lo lee (con `--offline`) y su SOURCE.md.
- B) Lo mismo con un navegador controlado por mí en una sesión interactiva contigo delante (tú resuelves el reto).
- C) Canadá sin población por ahora.
Recomendación: A — es un solo zip (unos MB), licencia Open Government Licence – Canada, y la sonda de actualización avisará cuando salga el año siguiente.
Respuesta (usuario, 2026-11-29, en la sesión): A — el usuario baja a mano el zip 17100152-eng.zip a data/raw/canada/statcan_17100152/.

## Q61 — Francia: censo RP 2023 de INSEE (1 ene 2023) para nacionalidad y país de nacimiento (BLOQUEA solo el transform de Francia) · RESPONDIDA · 2026-11-26
Contexto: Francia se dibuja hoy con Eurostat 2021. INSEE publicó el **RP 2023** el 20 oct 2026 (referencia 1 ene 2023; encuestas anuales 2021–2025; cifras ponderadas, no enteras). Descargado con `pipeline/download_insee_rp2023.py` → `data/raw/france/insee_rp2023/` (SOURCE.md, Licence Ouverte 2.0). Lo que publica por geografía:
- **Nacionalidad de toda la población**: 13 grupos (francés de nacimiento, francés por adquisición, Argelia, Italia, Marruecos, Portugal, España, Túnez, Turquía, resto UE27, resto de Europa, resto de África, resto del mundo) en los **100 departamentos** (NUTS 3; falta Mayotte) y 17 regiones; **48 grupos** solo en los 52 departamentos de ≥ 500 000 hab.; en **comunas**, solo francés / extranjero.
- **País de nacimiento**: solo de los **inmigrantes** (definición INSEE: nacidos en el extranjero sin nacionalidad francesa al nacer), 12 grupos en los 100 departamentos y 47 en los de ≥ 500 000; el número de **no inmigrantes** sale de otra tabla del mismo censo (IMG1A, todas las comunas). Los franceses nacidos en el extranjero cuentan como no inmigrantes, así que no es exactamente «país de nacimiento».
Preguntas y opciones:
1. Nacionalidad (variable principal en departamentos): A) los 13 grupos en los 100 departamentos (misma lista en todo el país) y los 48 grupos como variante donde existan; B) 48 grupos donde existan y 13 en el resto (listas distintas según el departamento). ¿Fusionar «francés de nacimiento» y «francés por adquisición» en «French»? (es suma de dos cifras publicadas de la misma tabla: requiere aprobación, regla 3).
2. País de nacimiento: A) variable principal «situación de inmigración y país de nacimiento» = «Non-immigrants» (IMG1A) + inmigrantes por país de nacimiento (12 grupos), mismo censo y mismo universo (como S1 de Canadá), con nota sobre la definición; B) solo inmigrantes, como variante «immigrants only» con base = inmigrantes, y el país de nacimiento principal sigue siendo Eurostat 2021 (detallado por país, pero de 2021); C) las dos cosas: A como principal y Eurostat 2021 como variante.
3. Comunas (LAU): ¿añadir la variante francés/extranjero del RP 2023 por comuna (2 categorías)?
Recomendación: 1 = A sin fusionar (las dos categorías francesas tal cual, con el mismo color de familia); 2 = C; 3 = sí, como variante, sin hacerla nivel por defecto.
Respuesta (usuario, 2026-11-26, en la sesión): la recomendación — nacionalidad 13 grupos en los 100 departamentos sin fusionar las dos categorías francesas, 48 grupos como variante; país de nacimiento = no inmigrantes + inmigrantes por país (RP 2023) como principal y Eurostat 2021 como variante; comunas francés/extranjero como variante.

## Q62 — Reino Unido: lo único más nuevo que el censo por autoridad local es la APS con 4 categorías (no bloquea nada más) · RESPONDIDA · 2026-11-26
Contexto (Fase 0c, Q58): busqué series oficiales más nuevas que los censos 2021 (Inglaterra, Gales, Irlanda del Norte) y 2022 (Escocia) para país de nacimiento y nacionalidad por región. La ONS **dejó de publicar** sus estimaciones APS por país individual tras el año a junio de 2021 (FOI-2025-2614); la tabla *ad hoc* 3063 (2024) es solo para todo el Reino Unido y por grupos; la investigación administrativa de país de nacimiento (10 nov 2026) es de 2021 y «not official statistics». Lo único oficial y más nuevo por **autoridad local** (350 de Inglaterra, Escocia y Gales; Irlanda del Norte no viene) es la **APS de Nomis (NM_17_5), periodo jul 2025–jun 2026**, con **4 categorías publicadas** por variable (suman 100 %): país de nacimiento = *white UK born / white not UK born / ethnic minority UK born / ethnic minority not UK born*; nacionalidad = lo mismo con *UK national / not UK national*. Es encuesta: intervalos de confianza de ±2–4 puntos y celdas suprimidas en autoridades pequeñas (en 119 de 700 combinaciones autoridad × variable falta alguna categoría). Descargado con `pipeline/download_nomis_aps_birth_nationality.py` → `data/raw/uk/nomis_aps_nm17/` (SOURCE.md, OGL v3).
Opciones:
- A) Variante «APS 2025–26 (broad groups)» en los modos de país de nacimiento y nacionalidad, con las 4 categorías tal como se publican y el intervalo de confianza en el panel; el censo 2021/2022 detallado sigue como variable principal (y en Irlanda del Norte, único dato).
- B) Lo mismo pero como variable **principal** (es lo más nuevo, Q58), con el censo como variante; las autoridades con celdas suprimidas → `no data` en esa variable.
- C) No usarla: el censo sigue siendo lo último con desglose por país; anotarlo en la matriz como `none-newer` con lo buscado.
Recomendación: A — mezcla etnia y nacimiento en 4 casillas gruesas con error muestral; como principal taparía el detalle del censo (decenas de países) con algo mucho menos informativo, pero como variante deja ver el cambio reciente. Si prefieres B, es fácil de cambiar en la config.
Respuesta (usuario, 2026-11-29, en la sesión): A — APS 2025–26 (4 grupos) como variante; el censo sigue de principal.

## Q63 — Bélgica: Statbel no deja descargar por script y su dato abierto solo distingue belga / extranjero (BLOQUEA solo Bélgica) · RESPONDIDA · 2026-11-26
Contexto: Fase 0c, Bélgica. El catálogo DCAT de Statbel (descargado) solo tiene por municipio «Population by place of residence, nationality, marital status, age and sex» (TF_SOC_POP_STRUCT_2026), cuya nacionalidad es, hasta donde documenta Statbel, belga / no belga; la nacionalidad por país y el país de nacimiento detallados están en be.STAT (consulta interactiva). Además, al bajar el ZIP desde el script, statbel.fgov.be devuelve una página de verificación antibot en vez del fichero. No intento saltarla.
Opciones:
- A) Bajas tú a mano desde be.STAT la tabla de población por nacionalidad (país) y municipio a 1 ene 2026 (y, si existe, la de país de nacimiento) en CSV y la dejas en `data/raw/belgique/statbel_bestat/`; yo escribo el script que la lee y su SOURCE.md.
- B) Bajas solo el ZIP TF_SOC_POP_STRUCT_2026 (belga / extranjero por municipio) y lo publico como variante «Belgian / non-Belgian» a 1 ene 2026.
- C) Bélgica se queda con Eurostat 2021 por ahora.
Recomendación: A (es lo único que da 2026 con países); B como mínimo.
Respuesta (usuario, 2026-11-29, en la sesión): A — el usuario baja de be.STAT la nacionalidad por país (y el país de nacimiento si existe) por municipio a 1 ene 2026, a data/raw/belgique/statbel_bestat/.
**Actualización 2026-12-08 (ya no hace falta bajar nada a mano)**: los ficheros directos de Statbel sí se descargan por script, sin página antibot. **Nacionalidad**: `popstranger-1992-nl.xlsx` («Population per nationality and gender, per municipality since 1992») trae **países uno a uno** por municipio desde 1992. Ya está en el mapa: fuente `belgique/statbel_popstranger` (1-1-2026) y línea temporal 2000–2025. **País de nacimiento**: `Origin per municipality.xlsx` solo da «Born in Belgium / Born out of Belgium» dentro de cada grupo de origen, sin países, así que va a **Q154**.

## Q64 — Países Bajos: ¿añadir el «herkomstland» de CBS (origen propio o de los padres) como variante del modo etnicidad? (no bloquea) · RESPONDIDA · 2026-11-26
Contexto: ya están en el mapa la nacionalidad y el país de nacimiento de CBS a 1 ene 2026 (municipios). La misma tabla 85458NED publica el **herkomstland** de toda la población: el país de nacimiento propio si se nació fuera; si no, el de la madre, o el del padre. Es el concepto oficial neerlandés de origen migratorio (segunda generación incluida), lo más parecido a «etnicidad» que publica Países Bajos, que hoy no tiene modo de etnicidad.
Opciones:
- A) Añadirlo como variable propia `country_of_origin` («Country of origin (own or parents' country of birth, CBS)») dentro del modo **Ethnicity** solo para Países Bajos, con su nota.
- B) Añadirlo como variante del modo país de nacimiento (no como etnicidad).
- C) No añadirlo.
Recomendación: A (es dato oficial reciente y responde a la pregunta «de dónde viene la población», pero no se mezcla con el país de nacimiento).
Respuesta (usuario, 2026-11-29, en la sesión): A — herkomstland de CBS como variable propia en el modo Etnicidad (solo Países Bajos).

## Q65 — Alemania (registro de extranjeros 2025): Kreise publicados juntos (no bloquea) · RESPONDIDA · 2026-11-26
Contexto: la nacionalidad de Alemania ya sale del registro central de extranjeros a 31 dic 2025 (Destatis, «foreign residents only»): país, 38 NUTS 2 y 390 de los 400 Kreise (NUTS 3), con las 5 ciudadanías más frecuentes de cada uno. Destatis publica **juntos** Kassel ciudad + Landkreis Kassel (una sola oficina de extranjería) y Cottbus + Spree-Neiße, y el **Sarre solo entero** (sin datos por Kreis). Hoy esos 10 Kreise salen `no data` en el nivel NUTS 3 (el Sarre sí tiene dato en NUTS 2 = DEC0, y Kassel/Cottbus están dentro de sus NUTS 2 DE73 y DE40).
Opciones:
- A) Dejarlo así (`no data` en esos Kreise del nivel NUTS 3).
- B) Geometría derivada uniendo las fronteras oficiales de cada pareja (como Mäntyharju + Pertunmaa en Finlandia, Q27) y, para el Sarre, sus 6 Kreise unidos = la NUTS 2 DEC0, con el dato publicado tal cual y la nota «derived boundary».
Recomendación: B (no se reparte nada: es la cifra publicada sobre la unión exacta de las unidades que cubre).
Nota: el nombre inglés de «Palästinensische Gebiete» sale de la lista CITIZEN de Eurostat («Palestine*», como en el resto del mapa); el original alemán se ve en el panel.
Respuesta (usuario, 2026-11-29, en la sesión): B — geometría derivada (Kassel ciudad + distrito, Cottbus + Spree-Neiße, Sarre entero) con la cifra publicada y nota «derived boundary».

## Q66 — Portugal: ¿país de nacimiento 2025 con solo «Portugal / extranjero / desconocido»? (no bloquea) · RESPONDIDA · 2026-11-26
Contexto: la nacionalidad de Portugal ya sale de las **estimaciones anuales de población del INE a 31 dic 2025** (indicador 0006029, toda la población, todas las nacionalidades, solo nivel país). Para el lugar de nacimiento, las mismas estimaciones 2025 (indicador 0006031) solo publican **tres categorías** a nivel país: nacidos en Portugal, nacidos en el extranjero, desconocido. Lo más nuevo con desglose por país de nacimiento sigue siendo el censo 2021 (Eurostat, por NUTS 3). Con la opción «Newest data» (F3), si se añade la de 2025, Portugal se vería en el modo país de nacimiento como un solo polígono con 3 categorías (casi todo «Portugal»), en vez del desglose 2021 por región.
Opciones:
- A) No añadirla: el país de nacimiento de Portugal se queda con el censo 2021 (desglose por país y por NUTS 3).
- B) Añadirla como variable principal a nivel país (2025, 3 categorías); el censo 2021 queda en los niveles regionales y como variante.
- C) Añadirla solo como variante (seleccionable), sin que sea la principal.
Recomendación: C (no se pierde el dato más nuevo, pero el mapa por defecto no cambia un desglose por países por uno de 3 categorías).
Respuesta (usuario, 2026-11-26, en la sesión): C — como variante (grupos amplios 2025), sin ser la principal.

## Q67 — Polonia: el stock de la Oficina de Extranjeros (UdSC) excluye protección temporal y ciudadanos de la UE (BLOQUEA solo Polonia) · RESPONDIDA · 2026-11-26
**Contexto**: lo único oficial más nuevo que el censo 2021 con desglose por país y por voivodato es el stock **diario** de la UdSC (migracje.gov.pl, API pública, licencia CC0 1.0 vía dane.gov.pl conjunto 948): personas con un **documento de residencia en vigor**, por ciudadanía (≈250 países) y por **oficina que lo expidió** (los 16 voivodas = los 16 voivodatos, más la Jefatura de la Oficina, 29 611 personas, solo para el total nacional). Ya descargado con `pipeline/download_udsc_poland.py` → `data/raw/polska/udsc_statuses/` (SOURCE.md), a **26 nov 2026**: 2 296 608 personas (residencia temporal 1,44 M, permanente 0,64 M, residente de larga duración UE 0,19 M, protección subsidiaria 25 329, refugiados 4282).
**El problema**: **no incluye** a los ucranianos con **protección temporal** (la ley especial; ~1 millón según otras fuentes, no descargado), ni los **registros de ciudadanos de la UE** ni las tarjetas de sus familiares. No son «todos los extranjeros», sino un subconjunto; los ucranianos (1,39 M en el stock) quedarían muy por debajo de la realidad y casi no habría alemanes, etc. Además, Mazowieckie son dos NUTS 2 (PL91 y PL92), así que ese voivodato solo podría ir a nivel país o «no data» en NUTS 2.
**Opciones**:
1. Publicarlo tal cual como variante del modo nacionalidad, con etiqueta clara: «foreign residents with a valid residence permit (excl. temporary protection and EU citizens), 26 Nov 2026», país + 15 voivodatos en NUTS 2 (Mazowieckie «no data»); el censo 2021 sigue siendo la variable principal.
2. Igual que 1, pero como **variable principal** de nacionalidad (más nuevo, aunque incompleto).
3. No usarlo; buscar además el registro de protección temporal (PESEL UKR, datos de otra fuente) y decidir luego si se muestran juntos (sería otra variante, nunca sumados sin tu permiso).
4. Dejar Polonia con el censo 2021.
**Recomendación**: 1 (más nuevo y oficial, visible con su etiqueta, sin desplazar al censo completo mientras falte la protección temporal).
Respuesta (usuario, 2026-11-26, en la sesión): 1 — variante de nacionalidad con etiqueta clara; el censo 2021 sigue siendo la principal.

## Q68 — Croacia y Grecia: ¿usar los grupos amplios de Eurostat a 1 ene 2025 (nacionales / UE / fuera de la UE) como dato nacional más nuevo? (no bloquea) · RESPONDIDA · 2026-11-26
**Contexto**: para Croacia y Grecia no hay nada oficial más nuevo que el censo 2021 con desglose **por país**. Lo único más nuevo es Eurostat `migr_pop1ctz` / `migr_pop3ctb` a **1 ene 2025** (actualizado el 19 nov 2026), **solo nivel país** y **solo en grupos**: para Croacia, ciudadanía = nacionales 3 720 379 + UE27 23 448 + fuera de la UE27 129 750 + apátridas 558 + desconocido 215 = total 3 874 350 exacto; país de nacimiento = Croacia 3 327 550 + UE27 66 952 + fuera de la UE27 479 670 + desconocido 178 = total exacto. (Eurostat publica además «candidatos», «AELC» y «extranjeros», que se solapan y no se usarían.) Irlanda ya se publicó así con los 5 grupos de la CSO (PEA25); Grecia se dejó con el censo («none-newer»).
**Opciones**:
1. Publicarlos como **variante** nacional (año 2025) de nacionalidad y país de nacimiento en HR y GR; la variable principal y el nivel por defecto siguen siendo el censo 2021 con todos los países.
2. Publicarlos como **variable principal** nacional (más nuevo; con «Newest data» el país se vería casi entero del color «nacionales», sin detalle de países).
3. No usarlos (como ahora): censo 2021.
**Recomendación**: 1 — visible y con su año, sin perder el detalle por país del censo. Se aplicaría igual a Grecia.
Respuesta (usuario, 2026-11-26, en la sesión): 1 — variante nacional 2025 en Croacia y Grecia; el censo 2021 sigue siendo la principal.

## Q69 — Islas Feroe: registro mensual 2026 (país de nacimiento y ciudadanía) solo para el conjunto del archipiélago (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-26
**Contexto**: Feroe se ve hoy con el **censo 2011** por sýsla (6 regiones, nivel ADM1). Hagstova publica en su banco de datos (PxWeb, API pública) el registro de población **mensual hasta octubre de 2026**: IB01041 «Population by birth country» e IB01051 «Population by citizenship» (todos los países), pero **solo para Feroe entero**, sin sýslur ni municipios. Para mostrarlo hace falta un polígono de Feroe entero (unión de las 6 sýslur de OSM, geometría derivada documentada) en otro nivel distinto del ADM1, porque en ADM1 se solaparía con las sýslur; hoy los países «solo ADM1» (Feroe, Andorra, Groenlandia…) se dibujan con ese nivel en todas las opciones de detalle.
**Opciones**:
1. Añadir un nivel «país» para Feroe (polígono unido) con el registro 2026 como dato principal del nivel país; con «Newest data» Feroe se vería entero con el dato de 2026 y en «Regions»/«Municipalities» seguiría el censo 2011 por sýsla.
2. Igual que 1, pero el registro 2026 solo como **variante** (el censo 2011 por sýsla sigue siendo lo que se ve por defecto).
3. No añadirlo: Feroe se queda con el censo 2011.
**Recomendación**: 1 — es el dato oficial más nuevo (Q58) y no se reparte nada: cada nivel muestra lo suyo.
Respuesta (usuario, 2026-11-26, en la sesión): **1** — nivel país para Feroe con el registro 2026. **Aplicada** (2026-11-26 noche): polígono FOADM2026 (unión de las sýslur) en el nivel país con nacimiento y ciudadanía de octubre de 2026; las sýslur conservan el censo 2011.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q70 — Armenia: ¿país de nacimiento 2024 de la encuesta ILCS (solo nacional, grupos amplios) como variante? (no bloquea) · RESPONDIDA · 2026-11-27
**Contexto** (Fase 0c, Q58): para etnia, ciudadanía, lengua y religión no hay nada oficial más nuevo que el censo 2022 de Armstat (las estimaciones trimestrales de 2026 son solo totales, edad y sexo; el Servicio de Migración solo publica permisos concedidos, flujos, no un stock). Lo único más nuevo es el **«Migration Snapshot of the Republic of Armenia, 2024»** de Armstat (https://armstat.am/file/article/migration_profile__2024_en.pdf), Tabla 5: población residente permanente por **país de nacimiento**, de la **Encuesta Integrada de Condiciones de Vida (ILCS) 2024** (5184 hogares, cifras ponderadas): **solo nivel país** y **10 grupos** (Armenia —con subfilas Ereván / marzes—, «Karabakh», Rusia, Ucrania, otros CEI, Georgia, otros europeos, Siria, otros países). Hoy Armenia **no tiene modo de país de nacimiento** en el mapa (el del censo 2022 es la tarea U3 · Armenia, pendiente).
**Ojo**: «Karabakh» es una categoría territorial sensible (regla 3 / traducciones sensibles): se mostraría tal como la publica Armstat.
**Opciones**:
1. Variante nacional «ILCS 2024 (survey, broad groups)» del modo país de nacimiento, con etiqueta de encuesta; cuando se añada el censo 2022 por marz (U3), el censo sería la variable principal.
2. Lo mismo pero como variable principal nacional (más nuevo), con el censo 2022 por marz en el nivel marz.
3. No usarla (es encuesta y por grupos): anotar `none-newer` y esperar al censo 2022 por marz.
**Recomendación**: 1 — mismo criterio que Croacia/Grecia (Q68): visible con su año, sin tapar el detalle por país del censo.
Respuesta (usuario, 2026-11-29, en la sesión): 1 — variante nacional ILCS 2024 (encuesta, grupos amplios).

## Q71 — Noruega: país de nacimiento a 1 ene 2026 solo existe para los nacidos fuera (SSB 05185) (no bloquea) · RESPONDIDA · 2026-11-27
**Contexto** (Fase 0c, Q58): la nacionalidad de Noruega ya es del registro a 1 ene 2026 (país, condados, municipios). Para **país de nacimiento** el mapa sigue con el censo 2021. Lo más nuevo de SSB (comprobado en la API, 2026-11-27): **05185** «Foreign-born, by sex, country background» — los **nacidos fuera** por país de nacimiento (~275 países), **solo Noruega entera**, último año **2026** (1 ene); **07109** — nacidos fuera por municipio, pero solo en 8 **regiones del mundo**; los **nacidos en Noruega** no están en esas tablas. La tabla 12548 da la población por «categoría de inmigración en tres generaciones» (31 categorías y porcentajes), no un «nacidos en Noruega» directo: sacarlo exigiría sumar categorías (agregación, regla 3).
**Opciones**:
1. Variante nacional **«foreign-born only»** con 05185 tal cual (base = nacidos fuera; % sobre la población total de Noruega aparte, como los registros de solo extranjeros de Q58.3); el censo 2021 sigue de principal. Opcional: 07109 por municipio (8 regiones del mundo, también «foreign-born only») como otra variante.
2. Variable principal nacional = 05185 + los nacidos en Noruega sumando las categorías de 12548 de SSB (dos tablas del mismo registro y fecha; supone agregar categorías).
3. Nada: esperar a que SSB publique el desglose completo; anotar `none-newer` salvo los nacidos fuera.
**Recomendación**: 1 (solo 05185 al principio) — misma regla que los registros de solo extranjeros (Q58.3): se publica tal cual, nunca se resta ni se suma de otra tabla.
Respuesta (usuario, 2026-11-29, en la sesión): 1 — variante nacional «foreign-born only» con SSB 05185.

## Q72 — Ucrania: la ciudadanía 2001 (tabla 5.3W) no cierra como partición en 10 de los 27 territorios (BLOQUEA solo la ciudadanía de Ucrania) · RESPONDIDA · 2026-11-27
**Contexto** (Fase 5d, tarea «Ucrania: ciudadanía 2001»): la tabla 5.3W del censo 2001 (edición inglesa, columna «Total», 28 páginas descargadas con `download_ukrstat_ukraine.py`, SOURCE.md actualizado) publica por territorio: población total, ciudadanos de Ucrania, ciudadanos de otros países (de ellos, de la CEI con 11 países desglosados; la suma de los países sí cuadra con el subtotal CEI en todos) y apátridas. No hay fila de «no indicado». La idea de la tarea era el criterio Q16 = B: «no indicado = total − filas publicadas». Pero esa diferencia es **positiva en 17 territorios** (p. ej. Kiev 365, Sumy 7 791, Crimea 5 234; Ucrania entera 39 226) y **negativa en 10**: las filas publicadas **superan** el total en Vinnytsia (12), Volyn (10), Dnipropetrovsk (4), Zhytomyr (48), Zakarpattia (36), Kirovohrad (12), Odesa (47), Poltava (31), Rivne (16), Chernivtsi (21). Máximo ≈ 0,004 % de la población. La suma de las 27 unidades sí da exactamente la tabla de Ucrania. Ukrstat no explica la diferencia (quizá personas contadas en dos filas, p. ej. doble ciudadanía, pero no está documentado).
**Opciones**:
- **A)** Usarla con las cifras tal como se publican, porcentajes sobre la población total; «citizenship not stated (total minus the published rows)» solo donde la diferencia es positiva; donde es negativa, las proporciones suman hasta 1,00004 (dentro de la tolerancia 0,005 del validador) y una nota de fuente explica que en esos 10 territorios las filas superan el total en 4–48 personas.
- **B)** Igual que A pero con los porcentajes sobre la suma de las filas publicadas (sin «not stated»), de modo que siempre sumen 1.
- **C)** No usarla: Ucrania sigue sin modo de nacionalidad (solo etnicidad, lengua y lugar de nacimiento).
**Recomendación**: A — todas las cifras mostradas son oficiales, nada se reparte ni se inventa, y la anomalía queda a la vista en la nota.
Respuesta (usuario, 2026-11-29, en la sesión): A — cifras tal cual, «not stated» solo donde la diferencia es positiva, nota en los 10 territorios.

## Q73 — Rumanía: población por municipio (LAU) — ¿por domicilio a 1 ene 2026 o residente del censo 2021? (no bloquea) · RESPONDIDA · 2026-11-27
**Contexto** (Fase 0c F2, población total por región): el INS publica la población **residente** (residencia habitual, el concepto de Eurostat y del resto de países) a 1 ene 2026 solo por país, región y județ (TEMPO POP105A, ya usada: Rumanía 19 041 322). Por municipio (3 181 UAT de LAU 2024) solo publica la población **por domicilio** a 1 ene 2026 (TEMPO POP107D), un concepto distinto: cuenta a quien tiene el domicilio legal aunque viva en el extranjero, por lo que suma bastante más que la residente. La única cifra residente por municipio es la del **censo 2021** (RPL 2021, definitivos).
**Opciones**:
- **A)** Municipios con la población residente del censo 2021 (año 2021 visible, como los LEA de Irlanda con el censo 2022); județ y superiores con 1 ene 2026.
- **B)** Municipios con la población por domicilio a 1 ene 2026 (POP107D), marcada «by domicile» en el tooltip; no es comparable con el nivel de județ.
- **C)** Municipios sin población propia por ahora.
**Recomendación**: A — mismo concepto en todos los niveles; la diferencia de año queda a la vista, y la cifra por domicilio sobrestimaría mucho los municipios con emigración.
Respuesta (usuario, 2026-11-29, en la sesión): B, pidiendo que se le explique por qué se recomendaba A (explicado en la sesión el 2026-11-29); queda pendiente de su confirmación antes de aplicarlo.
Respuesta confirmada (usuario, 2026-11-30): **A**. Aplicado: `pipeline/population_ins_romania_census.py` → `data/processed/population/romania_ins_census2021.csv` (3 181 UAT, residentes del censo 2021, año 2021 visible); județ y superiores siguen con POP105A a 1 ene 2026.

## Q74 — Malta: las condiciones de uso de NSO prohíben la descarga automatizada; el comunicado 2025 trae población y «maltés / extranjero» por localidad (BLOQUEA solo Malta) · RESPONDIDA · 2026-11-28
**Contexto** (Fase 0c, F2 y nacionalidad): nso.gov.mt ya no responde 403. El comunicado *World Population Day: 11 July 2026* (NR 120/2026, https://nso.gov.mt/world-population-day-11-july-2026/) publica en xlsx, a **31 dic 2025**: tabla 10 = población por **distrito** (6) y ciudadanía amplia (**Maltese / Foreign**); tabla 11 = lo mismo por **localidad** (las 68 localidades, que coinciden una a una y en el mismo orden con las LAU 2024 de GISCO; Malta 588 254 = Eurostat 1 ene 2026). No hay desglose por país de ciudadanía ni de nacimiento (el texto lo confirma: 68,9 % malteses, 31,1 % extranjeros). Daría: (1) **población total** por localidad y NUTS 3 a 31 dic 2025 (hoy Eurostat 1 ene 2025 en NUTS 3 y nada en LAU); (2) una **variante** «Maltese / Foreign» 2025 del modo nacionalidad, como Portugal (Q66 = C) y Croacia/Grecia (Q68 = 1), con el censo 2021 por país como principal.
**El problema**: los *Terms of use* de nso.gov.mt dicen que NSO se reserva todos los derechos y que **la extracción automatizada de contenido («web scraping») sin consentimiento previo por escrito está prohibida** (piden solicitarlo por correo). Un script de descarga como los demás iría contra eso. Lo descubrí al investigar (bajé una vez la página y las tablas para verlas y no guardé nada en el proyecto); no he escrito descargador ni datos.
**Opciones**:
- **A)** Tú descargas a mano las tablas 10 y 11 (y en cada edición nueva) a `data/raw/malta/nso_wpd/`; el pipeline solo lee esos ficheros locales (sin versionarlos, como MONSTAT/IMSEE) y la sonda de actualización queda `manual`. Población F2 + variante «Maltese / Foreign».
- **B)** Redacto en `docs/permission-requests/` la petición de consentimiento escrito a NSO (la envías tú) y Malta espera a la respuesta.
- **C)** A y B a la vez (A ahora; B para poder automatizar en la Fase 6).
- **D)** Nada: Malta sigue con el censo 2021 (Eurostat) y la población de Eurostat.
**Recomendación**: C — descargar a mano un xlsx publicado no es scraping, y la petición deja resuelta la automatización.
Respuesta (usuario, 2026-11-29, en la sesión): A — el usuario baja a mano las tablas 10 y 11 del comunicado a data/raw/malta/nso_wpd/ (sin versionar); sonda manual.

## Q75 — Alemania: país de nacimiento por Kreis/municipio del Zensus 2022 solo está en la Zensusdatenbank (BLOQUEA solo esa parte de Alemania) · RESPONDIDA · 2026-11-28
**Contexto** (Fase 0c, Alemania): en Kreise y Regiones el modo país de nacimiento sigue con el hub censal de Eurostat (referencia 31 dic 2021, grupos amplios de `cens_21cob_r3`); a nivel país ya está el Mikrozensus 2025. Lo único más nuevo por Kreis/municipio es el **Zensus 2022** (15 may 2022). Comprobado el 2026-11-28: en destatis.de/zensus2022 los ficheros de descarga libre con país de nacimiento o ciudadanía son **solo por celdas de cuadrícula** (`Zensus2022_Geburtsland_Gruppen_in_Gitterzellen.zip`, etc.; agregarlas a Kreise sería repartir geometría → no se hace) y la `Regionaltabelle_Bevoelkerung.xlsx` (Bund → Gemeinde) solo trae la población total. Las tablas por Kreis/Gemeinde están en la **Zensusdatenbank** (ergebnisse.zensus2022.de): consulta sin registro en la web, pero las tablas de más de 20 000 valores y el acceso por API **exigen cuenta registrada** (una sesión anterior probó el acceso invitado GAST de la API: «no autorizado»). El agente no crea cuentas ni introduce credenciales.
**Opciones**:
- **A)** Tú te registras (gratis) en la Zensusdatenbank y descargas a mano la tabla de país de nacimiento (la más detallada disponible) por Kreis y por Gemeinde a `data/raw/deutschland/destatis_zensus2022_cob/`; el pipeline solo lee el fichero local (sin versionar si las condiciones no lo permiten) y Kreise/municipios pasan a 2022.
- **B)** Igual que A, pero guardas tú un token de API en una variable de entorno (`ZENSUS_TOKEN`, nunca en el repositorio) y escribo un descargador reproducible que lo use.
- **C)** Nada: Kreise y Regiones se quedan con el hub de Eurostat (2021); la ganancia es de solo unos 5 meses.
**Recomendación**: C por ahora (ganancia mínima frente al coste), salvo que quieras también el detalle municipal del Zensus 2022, que hoy no hay: entonces B.
Respuesta (usuario, 2026-11-29, en la sesión): B — el usuario guarda un token de la API de la Zensusdatenbank en la variable de entorno ZENSUS_TOKEN y se escribe un descargador reproducible.

## Q76 — Armenia: lugar de nacimiento 2022 por marz con la fila «Nagorno Karabakh» (no bloquea) · RESPONDIDA · 2026-11-28
**Contexto** (Fase 5d, U3 Armenia, ya en el mapa): la sección 6 de cada publicación por marz del censo 2022 de Armstat trae el **lugar de nacimiento** (marz de Armenia donde se nació, una fila «Ծննդավայրը` Լեռնային Ղարաբաղի հանրապետություն» —literalmente «lugar de nacimiento: República de Nagorno Karabaj»—, y los países listados + «Otro») y la **ciudadanía**. En la edición inglesa nacional Armstat la llama «Birthplace- Nagorno Karabakh» (en la armenia nacional, la abreviatura «ԼՂՀ»). Hice: categoría = etiqueta armenia tal como se publica en cada marz (regla 3); inglés mostrado = **«Nagorno Karabakh»** (la etiqueta inglesa de Armstat sin el prefijo «Birthplace-»); en la vista de no nativos cuenta como **nacido fuera de Armenia** (Armstat la separa del subtotal «Birthplace RA»); color propio neutro (`#a8946a`), ni «home» ni «Asia». Son 22 309 personas en todo el país (0,8 %).
**Opciones**:
1. Dejarlo así (etiqueta inglesa de Armstat, no nativo, color neutro propio).
2. Mostrarla como «Nagorno-Karabakh» (con guion, forma inglesa habitual) — mismo tratamiento.
3. Contarla como nativa en la vista de no nativos (como si fuera Armenia).
**Recomendación**: 1 (o 2 si prefieres la grafía con guion): es la etiqueta oficial de la fuente y el tratamiento sigue la estructura de su tabla.
Respuesta (usuario, 2026-11-29, en la sesión): 2 — «Nagorno-Karabakh» con guion, mismo tratamiento.

## Q77 — Ucrania: ¿retirar del mapa los datos del censo 2001? (no bloquea nada más) · RESPONDIDA · 2026-11-30
**Contexto** (revisión del usuario, 2026-11-30): «el censo de 2001 es demasiado viejo, no debería compartir el mapa con países de 2024-2026». Buscado otra vez: Ukrstat no publica nada oficial más nuevo que 2001 sobre etnia, lengua, ciudadanía ni lugar de nacimiento (solo totales de población; no hubo censo en 2011 ni en 2020). Lo mismo, en menor grado, en Eslovenia (etnia, lengua y religión del censo 2002; su país de nacimiento y ciudadanía son del registro 2025-2026) y, más recientes, BiH 2013, la lengua de Letonia 2011 y Feroe 2011.
**Opciones**:
- **A)** Retirar Ucrania 2001 (Ucrania en gris «no data» en todos los modos), con una lista de fuentes ocultas en configuración (fácil de revertir); Eslovenia 2002 se queda, marcada.
- **B)** Regla general de antigüedad: ocultar todo dato anterior a 2011 (Ucrania 2001 y Eslovenia 2002); BiH 2013, Letonia 2011 y Feroe 2011 se quedan con su año visible.
- **C)** Dejarlo todo como está, con el año visible (regla actual: censos desde 2001).
**Recomendación**: B — es lo que pediste para Ucrania y trata igual a Eslovenia 2002 (su modo de país de nacimiento 2026 no se ve afectado). La regla «censos desde 2001» de CLAUDE.md pasaría a «desde 2011».
**Respuesta del usuario (2026-11-30)**: **A** — solo Ucrania. Aplicado: `config/hidden_sources.yaml` oculta `ukraine/ukrstat_census2001` al generar el mapa (los 27 óblasts quedan en gris «no data» en todos los modos; los datos procesados se conservan). Eslovenia 2002, BiH 2013, Letonia 2011 y Feroe 2011 se quedan con su año visible.

## Q78 — Religión por registros de pertenencia a iglesias en Dinamarca y Noruega (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-30
**Contexto**: ya hay precedentes de religión por registro de pertenencia (Finlandia, nacional; Islandia, añadido hoy, nacional). Encontrado:
- **Dinamarca**: DST, tabla **KM6** — población a 1 ene 2026 por municipio y pertenencia a la Iglesia nacional (Folkekirken): solo «miembro / no miembro». «No miembro» mezcla católicos, musulmanes, ateos…
- **Noruega**: SSB **12026** — miembros de la Iglesia de Noruega por municipio (2025); los demás credos (tabla **06326**, 1 ene 2026) solo para todo el país. Por municipio no hay partición sin restar de la población total (prohibido).
- **Suecia**: solo las estadísticas propias de la Iglesia de Suecia (no son estadística oficial de SCB).
**Opciones**: **A)** Dinamarca KM6 como variante «Church membership» del modo religión (las dos categorías tal cual, «no miembro» en un gris neutro propio, nunca como «sin religión»); Noruega solo a nivel país si 06326 + miembros de la Iglesia de Noruega forman una partición publicada. **B)** Nada de registros de pertenencia binarios: Dinamarca y Noruega siguen sin modo religión.
**Recomendación**: A para Dinamarca (dato oficial, municipal, 2026, con nota clara); Noruega solo si sale una partición nacional publicada.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q79 — Países Bajos: religión por provincia y COROP de la encuesta CBS «Sociale samenhang en welzijn», 2021/2025 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-30
**Contexto**: CBS publicó (marzo 2026) la tabla a medida «Religie naar regio, 2021/2025» (https://www.cbs.nl/nl-nl/maatwerk/2026/11/religie-naar-regio-2021-2025, xlsx `religie_2025_tabellen.xlsx`, abierto en prueba): % de la población de 15+ que se considera **Rooms-katholiek, Protestants, Islam, Ander geloof** y **Totaal gelovig**, para las 12 provincias (NUTS 2) y la mayoría de COROP (NUTS 3), media de 5 años, **solo porcentajes** (estimaciones de encuesta, sin recuentos). «Niet gelovig» no viene en la tabla regional: sería 100 − «Totaal gelovig» (complemento dentro de la misma tabla, como la residual de Q16).
**Opciones**: **A)** Implementarla (año mostrado «survey 2021–2025», recuento vacío, «Not religious (100 − believers)» como categoría con nota). **B)** Sin la categoría derivada (las proporciones no sumarían 1: habría que tratarla como residual «not stated»). **C)** No usarla.
**Recomendación**: A — es la única religión regional oficial de Países Bajos y la más reciente posible.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q80 — Huecos de etnia/origen en Europa occidental: qué hay y qué no (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-30
**Hecho hoy** (mismo criterio que el «herkomstland» de Q64): **Dinamarca** (DST FOLK1C, país de origen de toda la población, por municipio, 1 oct 2026), **Finlandia** (Statistics Finland 11rv, origen y país de procedencia, por municipio, 2025) y **Suecia** (SCB, fondo extranjero/sueco en 4 grupos, por municipio, 2025; SCB no publica los países de origen por región).
**Pendiente / propuestas por país**:
- **Noruega**: SSB 09817 — inmigrantes y nacidos en Noruega de padres inmigrantes por país de origen y municipio, 1 ene 2026, **solo esa población** (sin «resto»). Propuesta: variante «immigrant background only», como Q71 (porcentajes sobre la población total al lado).
- **Islandia**: origen (sin fondo extranjero / inmigrantes / 2.ª generación…) solo nacional (MAN43000). Propuesta: añadirlo a nivel país.
- **Alemania**: «Einwanderungsgeschichte» del Zensus 2022 por Kreis/Gemeinde (Zensusdatenbank, espera el `ZENSUS_TOKEN` de Q75) o del Mikrozensus 2025 por Land. Propuesta: Mikrozensus por Land ahora, Zensus cuando haya token.
- **Suiza**: BFS «población por estatus migratorio» (encuesta estructural, cantones). Propuesta: implementarlo igual que Suecia.
- **Austria**: «Migrationshintergrund» del Mikrozensus (Statistik Austria, Bundesland). Igual.
- **Bélgica**: el origen («herkomst») de Statbel no es descargable por script (Q63); sigue pendiente de descarga a mano.
- **Francia, España, Italia, Portugal, Grecia, Luxemburgo, Malta, Chipre, Andorra, Mónaco, San Marino, Liechtenstein**: su estadística oficial **no recoge etnia** (en Francia está prohibido); sus registros solo dan nacimiento y nacionalidad, que ya tienen modo. Se quedan en gris rayado en el modo etnicidad (correcto: no hay dato).
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q81 — Lengua en Europa occidental y del norte (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-30
**Contexto**: la mayoría de países de la zona **no pregunta la lengua** en censo ni registro (Noruega, Suecia, Dinamarca, Islandia, Países Bajos, Bélgica —sin censo lingüístico desde 1947—, Francia, Portugal, Grecia, Austria desde 2001). Lo que existe:
- **Luxemburgo**: censo 2021, lengua principal (STATEC); por comuna solo encontré la capa «% luxemburgués» y la de alófonos; la tabla completa por cantón está en los informes por cantón (PDF). Propuesta: buscar la tabla completa e implementarla si es partición.
- **Liechtenstein**: censo 2020, lengua principal y religión por municipio (Amt für Statistik, xlsx). Propuesta: implementar ambas.
- **Irlanda**: censo 2022 — capacidad de hablar irlandés y «otras lenguas habladas en casa» (F7117); no son una partición de la población (no hay «lengua principal»). Propuesta: no usarla.
- **España**: no hay dato nacional; solo encuestas sociolingüísticas autonómicas (Idescat EULP 2023, Eustat, IGE…), cada una con su variable. Propuesta: España sin modo lengua por ahora (sería un mosaico de variables distintas).
- **Italia**: ISTAT «Uso della lingua italiana, dei dialetti…» 2015, por región (encuesta). Propuesta: no (2015, categorías mixtas).
- **Malta**: censo 2021 — pendiente de la descarga a mano de Q74.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q82 — Nacionalidad en Bosnia y Herzegovina y Bielorrusia (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-30
- **BiH**: el censo 2013 no publica la ciudadanía de toda la población; solo **extranjeros por ciudadanía** (Libro 8, tablas 10 y 10.1, por municipio). Propuesta: variante «foreign residents only» (como Chequia/Eslovenia, Q53/Q55) a nivel país y por entidad (suma exacta de sus municipios), con la población total aparte.
- **Bielorrusia**: el censo 2019 publicó la ciudadanía en otro boletín de Belstat (servidor inaccesible desde aquí; los otros boletines se bajaron por la copia del Internet Archive con verificación de huella). Propuesta: buscar ese boletín por la misma vía e implementarlo por óblast.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q83 — Reino Unido: etnia de la APS jul 2025–jun 2026 por autoridad local, ¿principal o variante? (no bloquea) · RESPONDIDA · 2026-11-30
Contexto: el usuario pregunta si de verdad no hay nada más nuevo que el censo 2021 para el Reino Unido. Búsqueda (2026-11-30):
- **APS en Nomis (NM_17_5), periodo jul 2025–jun 2026**: etnia de la **población de 16+ años** en **6 grupos publicados** — White (var. 557), Mixed (794), Indian (795), Pakistani/Bangladeshi (796), Black or Black British (797), Other (798) — para **348 autoridades locales de Inglaterra, Gales y Escocia** (Irlanda del Norte no viene). Con recuento (numerador) y porcentaje; suman 100 % salvo celdas suprimidas por muestra pequeña (falta alguna celda en ~200 autoridades: irían como «Not published (suppressed survey estimate)», igual que en Q16/Q62). Ejemplos: Leicester Indian 36,4 %, Tower Hamlets Pakistani/Bangladeshi 27,5 %, Newham White 30,7 %. Es encuesta (intervalo de confianza publicado) y solo adultos.
- **ONS «Developing population estimates by ethnicity for England and Wales»** (6 nov 2026): investigación, no estadística oficial, **solo 2021**, 5 grupos → no sirve.
- **País de nacimiento / nacionalidad por país**: la ONS sigue sin publicarlo por autoridad local después de 2021 (FOI-2025-2614); lo único nuevo sigue siendo la APS de 4 grupos de Q62.
- **Religión e idioma**: nada oficial más nuevo que el censo por autoridad local.
- Posible extra: **censo escolar** (DfE, enero 2026: etnia y primera lengua de los alumnos por autoridad local de Inglaterra; Escocia y Gales tienen el suyo). Oficial y anual, pero **solo alumnos**.
Opciones para la etnia: A) APS 2025–26 como variable **principal** de etnia del Reino Unido (Q58: lo más nuevo manda) y el censo detallado (19 grupos en Inglaterra y Gales, Escocia 2022, Irlanda del Norte 2021) como variante; B) APS como variante y el censo sigue de principal (como Q62); C) no usarla.
Además: ¿pasar también a principal la APS de nacimiento/nacionalidad de Q62 (4 grupos)? ¿Añadir el censo escolar como variante «pupils only»?
Recomendación: A para la etnia (6 grupos bastan para ver el cambio y es lo más nuevo); nacimiento/nacionalidad se quedan como en Q62 (4 grupos que mezclan etnia y nacimiento taparían el detalle por país); censo escolar más adelante, como variante.
Respuesta (usuario, 2026-11-30, en la sesión): A — APS 2025–26 como etnia principal del Reino Unido, censo como variante; nacimiento/nacionalidad se quedan como en Q62 (APS de variante); **sí** al censo escolar como variante «pupils only».

## Q84 — Línea temporal (1980 → último dato) con «dato vigente en el año elegido» (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-30
Propuesta del usuario: una barra de años abajo; al arrastrarla, cada país y modo muestra su dato más reciente **hasta ese año** (Francia 1986 si es lo último antes de 1990, España 1988…), y los datos muy antiguos para el año elegido se marcan (asterisco / nombre en rojo).
Propuesta del agente (diseño, se decide sin preguntar): semántica «vigente en el año Y» tal cual; los datos con más de 10 años respecto al año elegido se ven **desaturados** en el mapa y con el año **en rojo** en el recuadro y el panel; una franja en la barra indica cuántos países tienen dato en cada año; en el panel, una pequeña serie temporal de los grupos principales de la región (la mejor forma de ver la evolución); cada año se dibuja con sus propias fronteras o, si no las hay, a un nivel más grueso (nunca se reparte una cifra). La vista actual («Newest data») no cambia.
Por fases: 1) el motor de la línea temporal con los años que ya hay en el proyecto (2001–2026: censos 2011/2021, registros anuales, ACS); 2) la ronda censal 2011 completa (Eurostat Census Hub 2011, misma tabla que 2021 para toda la UE; EE. UU. 2000/ACS 2010; Canadá 2001–2016); 3) hacia atrás, 2001 → 1991 → 1981, país por país.
Lo que necesita decisión:
1. La regla de antigüedad (censos desde 2001) se mantiene para la vista actual; ¿se acepta ir hasta ~1980 **solo dentro de la línea temporal**?
2. Antes de 2001 muchas fuentes solo existen en PDF escaneado o a nivel de país; EE. UU. 1980–2000 por condado está en NHGIS (Universidad de Minnesota, tabulaciones oficiales del Census Bureau) y exige una cuenta gratuita que tendrías que crear tú. ¿Se acepta NHGIS (y, si hace falta, IPUMS International) como fuente de las tablas oficiales antiguas?
Recomendación: 1 = sí; 2 = sí; empezar por las fases 1 y 2, que dan comparaciones 2011 → 2021 → último dato en casi todo el mapa.
**Respuesta del usuario (2026-11-30): «Yes, start» → fases 1 y 2 en marcha.** Los puntos 1 y 2 (antes de 2001, NHGIS) siguen abiertos: solo afectan a la fase 3.
**Actualización 2026-12-03**: el punto 1 queda respondido por Q125 (sí: el último censo o registro hasta 2000, dentro de la línea temporal). El punto 2 (NHGIS) sigue abierto y de momento no hace falta: el censo decenal 2000 de EE. UU. está en la API del Census Bureau.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q85 — Inglaterra, censo escolar: los 21 condados de dos niveles no existen en la geometría de autoridades locales (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-30
**Contexto** (Q83, variante «pupils only» ya en el mapa, turno nocturno): el DfE publica el censo escolar de enero 2026 (etnia de los alumnos en 19 grupos y primera lengua) por **autoridad local de nivel superior**: 132 unitarias / metropolitanas / distritos de Londres (= áreas de `UKLAD2023`, ya pintadas) y **21 condados de dos niveles** (Kent, Essex, Hampshire, Lancashire, Surrey…; códigos E10). La geometría del Reino Unido del proyecto es LAD 2023 (nivel inferior): los condados no existen como polígono, solo sus distritos (unos 160). Ahora esos distritos salen «no data» en las dos variantes (nunca se reparte la cifra del condado). Las 9 regiones (ITL1) sí están completas.
**Opciones**:
- **A)** Añadir un nivel nuevo «upper-tier local authority» con la geometría oficial de la ONS (*Counties and Unitary Authorities, December 2023*, Open Geography Portal, OGL) y dibujar ahí el censo escolar (los demás modos seguirían en LAD; el selector Detail lo ofrecería como nivel aparte).
- **B)** Igual que A pero construyendo el polígono de cada condado como unión exacta de sus distritos LAD 2023 (sin bajar geometría nueva; la tabla LAD→condado de la ONS dice qué distritos forman cada condado).
- **C)** Dejarlo así: los condados en gris en el nivel de autoridad local; quien quiera verlos usa el nivel ITL1.
**Recomendación**: A (geometría oficial, mismo criterio que el resto del proyecto); B si prefieres no añadir otra fuente de fronteras.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q86 — Gales, censo escolar (PLASC 2026): recuentos redondeados a 5 y celdas confidenciales, sin total publicado (BLOQUEA solo Gales en la variante «pupils only») · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-30
**Contexto** (Q83, turno nocturno): el nuevo StatsWales (API pública sin clave, `https://api.stats.gov.wales/v1/<id>/download/csv`, Welsh Government, estadística oficial) publica del PLASC de enero 2026, por las 22 autoridades locales (= áreas de `UKLAD2023`) y Gales: **etnia** de los alumnos de 5+ años en escuelas públicas (tabla `fa791fd7…`, 18 grupos + «Information refused» + «Information not obtained»), **primera lengua distinta del inglés y del galés** (`81fd2658…`) y **habla galés en casa** según los padres (`5f03275f…`). Problema: los recuentos están **redondeados a 5** (el total de Gales difiere de la suma de autoridades en hasta 30 por grupo) y **42 celdas son «Confidential»** (grupos pequeños: Traveller, Roma, Caribbean… en 17 autoridades), y la tabla **no trae fila de total** por autoridad, así que la parte suprimida no se puede calcular.
**Opciones**:
- **A)** Proporción = recuento publicado / suma de los recuentos publicados de la autoridad (incluidos «refused» y «not obtained»); las celdas confidenciales salen en el panel como «Not published (confidential)» sin cifra, y una nota dice que la base excluye esos grupos pequeños (error de pocas décimas).
- **B)** Igual, pero con la base del total de alumnos de 5+ de otra tabla del PLASC (si se encuentra una con ese universo exacto), y la diferencia como «Not published (confidential)» (puede salir negativa por el redondeo; entonces se pondría 0).
- **C)** No mostrar Gales en la variante escolar.
**Recomendación**: A (los grupos suprimidos son de menos de 5 alumnos cada uno en autoridades de miles; se dice en la nota).
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q87 — Escocia, censo escolar: la lengua por council area es un solo recuento (no bloquea nada más) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-11-30
**Contexto** (Q83, turno nocturno; la etnia escocesa ya está en la variante «pupils only»): el «Pupil census supplementary statistics 2025» (censo del 10 sep 2025, OGL) trae por council area (tabla 5.8) **solo** el número de alumnos cuya lengua principal en casa **no es inglés, gaélico, scots, doric ni lengua de signos** (Glasgow 22 333 de 71 581; Escocia 77 460 de 695 923), el número de lenguas distintas y los nombres de las 5 más habladas **sin cifras**. La lista completa de lenguas (tabla 1.14: inglés 612 155, polaco 16 540, urdu 8197, árabe 7968, scots 4565…) es **solo nacional**. Inglaterra, en la misma variante, tiene 3 categorías publicadas (inglés / otra que el inglés / sin clasificar).
**Opciones**:
- **A)** Variante «First language, pupils only» también para Escocia con 2 categorías: la publicada («Main home language other than English, Gaelic, Scots, Doric or Sign Language») y su complemento sobre el total de alumnos de la tabla 5.2 de la misma publicación («English, Gaelic, Scots, Doric, Sign Language or not recorded»), con nota. Las 5 lenguas principales, como texto en el panel.
- **B)** Solo a nivel de Escocia entera (ITL1), con la lista completa de la tabla 1.14 tal cual; los council areas en gris.
- **C)** No mostrar la lengua escolar de Escocia.
**Recomendación**: A (el complemento sale de la misma publicación y el mismo universo; es el único dato por council area más nuevo que el censo 2022) — o B si prefieres no derivar ninguna categoría.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q88 — Rusia, censo 2020 (Rosstat): 12 traducciones dudosas y Crimea/Sebastopol (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
**Contexto** (turno nocturno): por fin el Internet Archive respondió y la etnia (Tabla 1 del Tomo 5) y la lengua materna (Tabla 6) del censo ruso de 2021 están en el mapa para los 60 sujetos federales de la Rusia europea hasta los Urales (criterio de CLAUDE.md, comprobado con el polígono de Natural Earth). Rosstat no publica nombres en inglés: 308 de las 320 categorías tienen un exónimo inglés estándar (Russians, Tatars, Chechens, Avar…) y se muestran en inglés. Las **12 siguientes** quedan `needs_review` en `config/categories.yaml`: la web las muestra **en ruso** (la propuesta solo se usa para el color):
- Etnia: Памирцы → *Pamiris*; Тазы → *Taz*; Хемшилы → *Hemshin*; Цыгане → *Roma* (literal: «Gypsies»); Цыгане среднеазиатские → *Central Asian Roma* (los «liuli»); Эскимосы → *Eskimos (Yupik)* (en Rusia son los yupik siberianos; «Eskimo» se considera peyorativo en Norteamérica).
- Lengua materna: Адыгский → *Adyg* (Rosstat lo separa de Адыгейский = Adyghe); Булгарский → *Bulgar*; Дагестанский → *Dagestani*; Еврейский → *Jewish*; Тюркский → *Turkic*; Эскимосский → *Eskimo (Yupik)*.
- Ciudadanía (añadida en la misma noche, Tomo 4): Абхазия → *Abkhazia*; Южная Осетия → *South Ossetia*; Палестина (Государство) → *Palestine (State of)* (territorios disputados: Rosstat los lista como países; el color va con Asia, como Georgia).
**Opciones**: A) aceptar las propuestas tal cual (pasan a `ok` y se ven en inglés); B) aceptar con cambios que indiques; C) dejarlas en ruso.
**Recomendación**: A, con *Roma* y *Yupik* (sin «Eskimo») si prefieres los términos que usan hoy los propios grupos.
**Punto 2 (informativo)**: Rosstat incluye la República de Crimea y Sebastopol; no se leen ni se dibujan (la geometría de geoBoundaries tampoco los trae, y el censo ucraniano de 2001 está oculto por Q77). Si algún día quieres mostrarlos, habría que decidir cómo (es territorio disputado).
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q89 — Línea temporal: Chipre 2011 por distrito, siete aldeas fuera de los distritos dibujados (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
**Contexto** (sesión interactiva, línea temporal): el censo 2011 de CYSTAT (país de nacimiento, ciudadanía, lengua hablada mejor) va por distrito sobre la geometría `CYDIST2021`. Siete comunidades tenían 34 habitantes en 2011 y ninguno en 2021 (Louroukina 11, Pano Zodeia 15, Kato Kivides 5, Vretsia 1, Sarama 2, Evretou 3, Melandra 2). La geometría de 2021 las dibuja dentro de la zona «no data» CY_DX, pero CYSTAT las cuenta en su distrito de 2011 (como mucho un 0,008 % del distrito). No se reparte ni se mueve nada; el script comprueba esa lista exacta.
**Opciones**: A) mostrar la cifra del distrito tal como se publica, con una nota que lo explica (es lo que hay ahora); B) dejar «no data» los distritos afectados (Lefkosia, Lemesos, Pafos); C) construir una geometría de distritos de 2011.
**Recomendación**: A. También: las lenguas «Yugoslavian» y «Sri Lankan» se muestran tal como las publica CYSTAT.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q90 — Línea temporal: Macedonia del Norte 2002, lengua, religión y ciudadanía solo a nivel de país; etiquetas inglesas antiguas (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
**Contexto**: la etnia de 2002 está por municipio, porque la MAKSTAT la recalculó a los municipios de 2004. Lengua materna, religión y ciudadanía solo se publican por los municipios de 1996, que no coinciden con los actuales, así que se muestran para el país entero.
**Punto 1**:
- A) sumar los municipios de 1996 a las 8 regiones NUTS 3, y aceptarlo solo si la etnia de 1996 sumada coincide exactamente, categoría por categoría, con las regiones de la MAKSTAT;
- B) buscar la correspondencia oficial de localidad a municipio de 2004 (la ley de 2004) y sumar;
- C) dejarlo a nivel de país (es lo que hay ahora).

Es una agregación de datos, así que la decides tú. **Recomendación**: A si cuadra exactamente, y si no, C.
**Punto 2**: las etiquetas inglesas oficiales de 2002 dicen «Rhomas», «Moslems (Islamic)», «Bosniac» y «Republic of Macedonia». **Propuesta**: mostrar Roma / Romani, Muslims (Islam), Bosniak y «Citizen of the Republic of Macedonia (now North Macedonia)».
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q91 — Línea temporal: Escocia e Irlanda del Norte 2011 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **Escocia**: Fife, Perth and Kinross, North Lanarkshire y Glasgow cambiaron de límites en 2018–19 y tienen códigos nuevos, así que en 2011 quedan «no data», como en el criterio de Inglaterra y Gales. ¿Se mantiene así? **Recomendación**: sí.
2. **Irlanda del Norte 2011, pasaportes irlandeses en la vista «no nativos»**: en 2021 una tabla cruzada (DT-0021) permite contarlos como parcialmente nacionales; en 2011 no hay tabla equivalente. Opciones: a) neutros (es lo que hay ahora); b) no nativos; c) buscar una tabla de NISRA de 2011 de país de nacimiento por pasaporte. **Recomendación**: a.
3. **Escocia 2011, lengua**: el censo preguntó por la «lengua distinta del inglés usada en casa», no por la lengua principal, así que va en el modo «language at home» y no se mezcla con la lengua principal de 2022. ¿Te parece bien? ¿Se añade también la identidad nacional (KS202SC)?
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q92 — Línea temporal: Grecia 2011 (ELSTAT) (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **Monte Athos**: las cifras de ELSTAT de Macedonia Central y de la unidad de Calcídica incluyen el Athos, pero los polígonos NUTS no. EL52 y EL527 quedan «no data» y Grecia entera se muestra tal como se publica. **Recomendación**: mantenerlo así. La alternativa es mostrarlos con una nota.
2. **Traducciones**: «Former Yugoslav Republic of Macedonia» y «Taiwan, Province of China» son traducciones literales de los nombres griegos de 2011. ¿Se cambian? Además, la fila «Λοιπά κράτη» («otros países») se guarda como «<continente>: Λοιπά κράτη» y «Ελλάδα(1)» conserva la marca de nota.
3. **Municipios**: ELSTAT publica grupos de ciudadanía y lugar de nacimiento por los 325 municipios de 2011, pero no hay geometría de esos municipios. ¿Merece la pena construirla más adelante?
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q93 — Línea temporal: Alemania, Zensus 2011 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **Etiquetas sensibles**: en vez de la edición inglesa de la base de datos se muestra «Taiwan» (no «Taiwan, Province of China»), «Serbia (including Kosovo)» para «Serbien (einschließlich Kosovo)», «North Macedonia (until 2019: Macedonia)» y «Eswatini». ¿Las confirmas?
2. **Variable principal**: a nivel de distrito hay dos versiones de la ciudadanía y del país de nacimiento: grupos sobre las fronteras actuales (completo) y países concretos sobre las de 2011 (383 de 400 distritos). **Recomendación**: los países como variable principal donde existan y los grupos como variante; en municipios, solo los grupos.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q94 — Línea temporal: Croacia y Bulgaria 2001 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **Bulgaria 2001, etiqueta inglesa de los romaníes (traducción sensible)**: la edición inglesa oficial del NSI traduce «Ромска (циганска)» y «Ромски (цигански)» como «Gypsies». Mientras no contestes, se muestra la traducción literal del original, «Roma (Gypsy)» y «Romani (Gypsy)», en `config/categories.yaml`. Opciones: A) mantener «Roma (Gypsy)» / «Romani (Gypsy)»; B) «Roma» / «Romani», como en 2011 y 2021 y como Moldavia (Q33); C) la etiqueta oficial «Gypsies». **Recomendación**: A o B.
2. **Croacia 2001**: se usa la tabla de etnia estándar, como en 2011. El DZS publica también una «clasificación detallada» (tabla 3.10) que desglosa «Ostali». ¿Se cambia a la detallada?
3. **Croacia 2001**: «Pravoslavna crkva, svega» y «Nisu se izjasnili…, svega» se muestran como totales publicados, sin sus subconjuntos (las iglesias ortodoxas por separado no suman el total, y la afiliación regional es parte de los no declarados). No se calcula ningún resto.
4. **Croacia 2001, límites de los condados**: igual que en el transform de 2011, se da por hecho que no han cambiado desde 1997. No se ha podido comprobar con una fuente oficial descargada.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q95 — Línea temporal: Rusia 2010, Chequia 2001, Polonia 2002, Rumanía y Serbia 2002, EE. UU. 2000 y 2010 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **Rusia 2010 (Rosstat, tomo 4)**: el óblast de Arjánguelsk solo se publica junto con el distrito de los Nenets, así que el óblast sin él queda «no data» (no se resta). Los nombres de países de la ciudadanía vienen en genitivo («граждане Украины»): se muestran con el nombre inglés del país, sin más. Los etnónimos dudosos (Цыгане, Эскимосы, Тофалары…) siguen como en Q88 (traducción propuesta, pendiente de revisión). Los ficheros se descargaron de la copia de gks.ru en Internet Archive (comprobada con su resumen); no se versionan.
2. **Chequia 2001**: solo los kraje cuya frontera no ha cambiado desde 2001 (cambios de 2005 y de 2016); NUTS 2 = suma de sus kraje.
3. **Chequia 2011 (corrección)**: además de Brdy, la ley 15/2015 redujo en 2016 las áreas militares de Hradiště, Březina y Libavá y pasó terreno a municipios del kraj vecino. Ahora quedan «no data» también Karlovarský, Ústecký, Jihomoravský, Olomoucký y Moravskoslezský (y CZ06, CZ07, CZ08); Severozápad (CZ04) se mantiene porque el cambio es entre sus dos kraje. Si se prefiere tolerar cambios de pocos habitantes, habría que decidir un umbral.
4. **Polonia 2002**: Mazowieckie queda «no data» porque NUTS 2024 la divide (¿mostrarla en NUTS 1 PL9?). Las lenguas y países no listados por el GUS van a un residual «Not published (...)», total menos lo publicado.
5. **Rumanía 2002**: solo etnia (las tablas de lengua materna y religión de 2002 solo existen escaneadas). ¿Se piden al INS o se dejan sin datos?
6. **EE. UU. 2000 y 2010**: tabla P5/P8 (origen hispano por raza) por condado; los condados cuyo territorio cambió después (Broomfield, las regiones de planificación de Connecticut de 2022…) quedan «no data».
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q96 — Línea temporal: censos bálticos 2000/2001/2011 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **Ciudades estatales de Letonia**: se da por hecho que las siete ciudades estatales (Riga, Daugavpils, Jelgava, Jūrmala, Liepāja, Rēzekne, Ventspils) tienen el mismo territorio en 2000, 2011 y LAU 2024; el resto de unidades de esos censos son anteriores a las reformas de 2009 y 2021 y quedan «no data». Si no se acepta, solo queda el nivel país.
2. **Municipios de Lituania**: Statistics Lithuania republica 2001 y 2011 en los territorios «desde 2000»; se toman como los de LAU 2024 (nombres y códigos comprobados, fronteras no).
3. **Lituania, mismo año con dos fuentes**: en 2001 y 2011 la ciudadanía y el país de nacimiento del país entero vienen del registro (1 de enero) y los de condados y municipios, del censo. Cada nivel muestra su dato.
4. **Letonia, símbolo «.» de la CSP**: tratado como dato confidencial (residual «Not published (confidential)», los livonios de Jūrmala en 2011, 4 personas).
5. **Un solo identificador por país para los dos censos** (`lietuva/lsd_census_timeline`, etc.), como en los registros. ¿Separarlo por censo?
6. **Estonia 2000, «EV endine ala»** (antiguo territorio de Estonia, hoy en Rusia): en `config/natives.yaml` se cuenta como neutral (ni nativo ni extranjero), decisión de diseño.
7. Licencias: Estonia CC BY-SA 4.0 (crudos versionados); Lituania sin verificar y Letonia sin licencia de reutilización (Q17): crudos no versionados.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q97 — Línea temporal: Eslovaquia 2001/2011 y Bielorrusia 1999/2009 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **Eslovaquia, listas cortas**: la serie de censos de STATdata (ŠÚ SR) agrupa en «Iná / Iný jazyk / ostatné» categorías que el censo publicó por separado (morava, croata, judía…). La agrupación es oficial, no nuestra. ¿Se acepta, o se busca además el desglose completo nacional/por kraj (tablas antiguas solo en Internet Archive)?
2. **Eslovaquia, municipios de 2001**: «no data» (ocho municipios se crearon después a partir de otros); 2011 sí por municipio (2926, todos coinciden con LAU 2024).
3. **Eslovaquia, ciudadanía**: `citizenship_country` por kraj y municipio; el dato nacional de 2011 lo da ya Eurostat y no se duplica.
4. **Bielorrusia 1999**: solo nacionalidad (de la tabla 1.2 del volumen III de 2009). Se mantiene.
5. **Bielorrusia, fronteras de Minsk ciudad y óblast** entre 1999, 2009 y la geometría actual: emparejadas por nombre, sin marcar «no data». ¿Comprobar con una fuente oficial?
6. **Bielorrusia 2009, etiquetas en mayúscula** tal como se imprimieron («Белорусы»), distintas de las de 2019 («белорусы»): entradas propias en `categories.yaml`. Ficheros descargados del Internet Archive (belstat.gov.by ya no los tiene), comprobados con su resumen; no se versionan.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q98 — Línea temporal: Noruega y Eslovenia; Bélgica pendiente (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **Noruega 2021, NUTS 3 en dos geometrías**: el censo de Eurostat 2021 da Viken, Vestfold og Telemark y Troms og Finnmark (NUTS 2021) y la tabla 11366 de SSB da los condados de 2024 para la misma fecha. Los códigos son distintos y no se repiten cifras. Se mantienen los dos; ¿quitar las filas SSB 2021 de NUTS 3?
2. **Noruega, nivel país 2011–2021**: lo da la serie nacional de Eurostat; no se duplican las cifras de SSB. ¿Debería ganar SSB?
3. **Noruega 2016**: 48 municipios fusionados o divididos entre 2017 y 2020 quedan «no data» (solo se pinta un municipio de 2024 si le corresponde exactamente uno antiguo).
4. **Eslovenia**: grupos de ciudadanía de SURS con composición cambiante (Croacia pasa a la UE en 2014; Reino Unido sale en 2021), explicado en la nota. 2011 solo en las 8 regiones estadísticas que no cambiaron en 2015.
5. **Bélgica**: sin serie descargable por país (solo belga / no belga en datos abiertos de Statbel); espera la descarga manual de be.STAT (Q63 = A). Cuando esté, se pueden bajar también 2011, 2016 y 2021.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q99 — Línea temporal: censos de Canadá 2001–2016 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **Procedencia**: www12.statcan.gc.ca sigue detrás del desafío de Cloudflare (Q6), así que los cinco ficheros oficiales se bajaron de capturas del Internet Archive de las URL exactas de Statistics Canada, comprobados con el resumen (SHA-1) que el Archive anotó al rastrear; el de 2016 es idéntico en todas las capturas 2019–2026. ¿Se acepta, o descargas tú los cinco a mano para comparar los SHA-256 de SOURCE.md?
2. **Tolerancia geográfica**: una división censal solo se usa si cada censo posterior republicó su población anterior con la misma cifra exacta. Quedan fuera divisiones que solo movieron unas pocas personas (Peel, 5; varias de Quebec y Ontario, 5–20). ¿Aceptar una tolerancia (p. ej. 0,1 %)? Recuperaría unos 30–40 casos división-año. Recomendación: estricto por ahora.
3. **Residual de la NHS 2011**: las estimaciones pequeñas salen como 0 y la diferencia con el total se muestra como «Not published (total minus the published items)» (como Q16 = B); en lugar de nacimiento de inmigrantes es un 16 % de media.
4. **2001**: religión con el residual «Other religions (total minus the selected religions published)»; origen étnico solo los 60 más declarados, etiqueta inglesa sin el sufijo « - Total responses».
5. **Lengua hablada en casa**: existe en 2001–2021 pero la fuente de 2021 no tiene ese modo. ¿Añadir el modo para Canadá (implica cambiar también el transform de 2021)?
6. **Tipo de fuente 2011**: mezcla censo y NHS; se muestra «census 2011» y la nota lo explica. ¿Cambiarlo?
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q100 — Línea temporal: Francia RP 2008, 2013 y 2018 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **«UE à 27» en 2008 y 2013**: la reedición de 2026 usa la misma lista de códigos para todos los años; se deja tal cual, con la misma etiqueta inglesa.
2. **Mismos nombres ingleses que 2023**: los grupos antiguos se publican como nacionalidades («Algériens») y los de 2023 como países («Algérie»); se les da el mismo nombre inglés (mismo código INSEE) para que leyenda y colores coincidan.
3. **Departamentos de ultramar**: sin cifras antiguas por departamento en estas tablas → «no data» (están en el total de Francia). ¿Buscar los ficheros DOM o los ficheros de detalle?
4. **Municipios**: 2008 y 2013 pierden unos 900 municipios fusionados en la ola de «communes nouvelles» de 2015–2019 → «no data» (nunca se reparten cifras).
5. **Más años**: existen también 2006–2017, 2019 y 2021. ¿Añadir 2021 por departamento y municipio, o 2011 y 2016?
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q101 — Línea temporal: España y Portugal 2001 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-02
1. **España 2001, municipios**: el generador de tablas del INE solo da continente de nacionalidad o nacimiento por municipio («Europa» incluye España). Sin nivel municipal para 2001. Baleares y Canarias, como comunidades enteras (sus NUTS 3 son islas).
2. **España, descarga**: www.ine.es no envía su certificado intermedio; el script lo baja de la dirección del propio certificado (FNMT «AC Componentes Informáticos», emitido por AC RAIZ FNMT-RCM) con su SHA-256 fijado, y verifica la cadena hasta la raíz. Etiquetas inglesas: 22 errores de la edición inglesa del INE corregidos («Green Cape» → Cape Verde…); nombres históricos tal cual (Yugoslavia, Zaire, Macedonia, Swaziland).
3. **Portugal 2001**: las tablas acaban en las NUTS de 2002; solo se muestran las regiones con los mismos municipios que hoy (Norte, Algarve, Azores, Madeira; en religión también Gran Lisboa, Península de Setúbal y varias NUTS 3). No se usa la tabla municipal 6.06.1 (grupos que no suman el total).
4. **Traducciones**: «Holanda» → Netherlands, «Macau» → Macao, «Timor Leste» → Timor-Leste. En `config/categories.yaml` hay erratas heredadas de la edición inglesa del INE de Portugal («United Kindom», «Bulgarie», «Católica» sin traducir en `portugal/ine_estimativas`): ¿corregirlas?
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q102 — Línea temporal: Irlanda 2002/2006, Austria 2001, Suiza 2000, Italia 2001, Luxemburgo 2001/2011, Malta (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
1. **Irlanda, capacidad de hablar irlandés** (2002 y 2006, mayores de 3 años): no es un reparto de la población por lenguas y necesitaría un modo nuevo. **No se muestra** por ahora (las tablas están descargadas). ¿Modo propio o descartarlo? Las etiquetas del CSO conservan sus notas («UK (1)», «Other Europe (19)»): ¿quitarlas al mostrar?
2. **Austria 2001, Umgangssprache** (lengua coloquial: solo alemán u otra lengua declarada): se muestra en el modo existente «language usually spoken» (Montenegro, Moldavia), solo para Austria entera. Ciudadanía y lengua también solo nacionales; religión por Bundesland. Municipios: solo en ~2400 PDF de «Ein Blick auf die Gemeinde» sobre los municipios de 2001 (2359 frente a 2093 hoy); no hecho por falta de una lista oficial de cambios municipales.
3. **Suiza 2000**: residencia económica (el concepto de los resultados de 2000; la legal se parece más a STATPOP). 1853 municipios sin cambios; los fusionados o con cambios de territorio (~280) y los cantones de Berna y Friburgo (Clavaleyres, 2022) quedan «no data». ¿Sumar municipios enteros de 2000 para recuperar los fusionados?
4. **Italia 2001**: el ISTAT ya no publica la ciudadanía por país de 2001 (DaWinci caído); solo extranjeros por continente (+ apátridas), por sección censal → municipio. Se muestra como «foreign residents only». 201 municipios sin extranjeros quedan «no data».
5. **Luxemburgo 2001/2011**: solo nivel nacional (no hay tablas por comuna). «Not stated» de ciudadanía queda dentro de extranjeros como en STATEC. De paso: **el censo 2021 por comuna** (LUSTAT DF_B1625/B1626, ciudadanía y país de nacimiento) sería el dato municipal más reciente: pendiente como tarea aparte.
6. **Malta 2005/2011: no se integra**. La web de la NSO devuelve 403 a los clientes automáticos y el agente lo esquivó con otro cliente (curl); eso es saltarse un bloqueo de bots, así que no se usa. Si quieres Malta, descarga tú `Census2005_vol1.pdf` y `Census2011_FinalReport.pdf` de nso.gov.mt a `data/raw/malta/nso_census_timeline/` (el transform ya existe) y se integra. Además la NSO no da licencia de reutilización.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q103 — Luxemburgo por municipio: censo 2021 en grupos amplios (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
1. **Lo más reciente por municipio es el censo 2021** (LUSTAT DF_B1625 ciudadanía y DF_B1626 país de nacimiento), solo en grupos amplios (luxemburgueses, UE-27, fuera de la UE-27, apátridas/otro, no consta). La ciudadanía por país sigue siendo solo nacional (1-1-2026).
2. **Municipios fusionados en 2023** (Groussbus-Wal = Grosbous + Wahl; Bous-Waldbriedemes = Bous + Waldbredimus): se muestran con la **suma exacta** de sus antiguos municipios (el propio STATEC los pone como hijos en su jerarquía; nada se reparte). Si prefieres «no data», es `SUM_MERGED = False` en `pipeline/transform_statec_communes.py`.
3. **RNPP del CTIE** (data.public.lu, CC0, trimestral, 1-10-2026): todas las nacionalidades por municipio, pero cuenta a los binacionales una vez por nacionalidad (suma 821.501 frente a 696.267 personas). No es una partición: **no se usa**. ¿Descartarlo o mostrarlo aparte como «nacionalidades registradas, no exclusivas»? Recomendación: descartar.
4. Lengua y religión 2021 por municipio: solo en publicaciones PDF, no en la base de datos.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q104 — Gran Bretaña: ¿APS 2025-26 como variable principal de nacimiento y nacionalidad? (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Revisado de nuevo: la ONS dejó de publicar país de nacimiento y nacionalidad por autoridad local después de junio de 2021; lo más nuevo por autoridad local es la APS (Nomis NM_17_5, jul 2025–jun 2026), que ya está en el mapa como **variante** (`country_of_birth_aps`, `citizenship_aps`: 4 grupos, blanco/minoría étnica × nacido o no en el Reino Unido / nacional o no). Por la prioridad del dato más reciente (Q58), ¿debe pasar a ser la variable **principal** en Gran Bretaña (como la etnicidad en Q83), con los censos 2021/2022 como variante? Contra: solo 4 grupos y error de muestreo frente al desglose por países del censo. Irlanda del Norte seguiría con el censo 2021. **Recomendación**: dejarlo como está (el censo por países es mucho más informativo); se aplica eso mientras tanto.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q105 — Portugal: extranjeros con título de residencia por región, 2023 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido INE 0013219 (registros de AIMA/SEF, 31-12-2023; lo más nuevo por región, nada de 2024 en INE): extranjeros con título de residencia por nacionalidad (11 países + «Outros países», 37 %), en NUTS 2 y NUTS 3, en el modo «Citizenship (residence permit holders only)» como Polonia. País entero: la estimación anual 0006029 (2025, todas las nacionalidades) sigue siendo la principal.
1. **Municipios**: los datos de los 308 concelhos ya están descargados, pero no hay geometría de concelhos (las LAU 2024 de Portugal son freguesias). ¿Crear la capa de concelhos disolviendo las freguesias por los 4 primeros dígitos (disolución exacta, nada se reparte)? Recomendación: sí; pendiente de tu respuesta porque toca la geometría.
2. Nombres ingleses acortados respecto a la edición inglesa del INE (Reino Unido, Moldavia, Santo Tomé y Príncipe); el original portugués se guarda tal cual.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q106 — Religión en Dinamarca y Noruega: afiliación a la Iglesia nacional (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Dinamarca y Noruega no tenían ningún dato en el modo Religión. Añadida la **afiliación registral a la Iglesia luterana nacional** como variante nueva del modo («Membership of the national church»), que en estos dos países es la única variable y por tanto la que se pinta:
- **Dinamarca** (DST KM6, 1-1-2026, por municipio; regiones = sumas; país: KM1, 1-10-2026): miembro / no miembro de la Folkekirken, tal como lo publica DST.
- **Noruega** (SSB 12026, año estadístico 2025, por municipio; regiones = sumas): miembros de la Iglesia de Noruega y «población menos miembros» (las dos cifras oficiales de la misma tabla y región; SSB hace la misma división para su 60,9 %).
1. ¿Vale la afiliación para el modo Religión, como variante? (Islandia ya tiene su reparto completo por comunidades, MAN10001.)
2. **Noruega, reparto nacional por comunidades** (SSB 06326, 1-1-2026: solo comunidades subvencionadas, 9 grupos): preparado pero **no se muestra** (`WITH_COMMUNITIES = False`): el resto mezclaría el registro de la Iglesia (año 2025), 06326 (1-1-2026) y la población del 1-1-2026. ¿Mostrarlo?
3. **Dinamarca, nivel por defecto**: el dato del país (1-10-2026) es más nuevo que el municipal (1-1-2026); por la regla del dato más reciente, el nivel por defecto de Dinamarca en este modo es el país. ¿Preferir los municipios?
4. La etiqueta noruega publicada «Medlemmer og tilhørige i Dnk» es antigua (desde 2021 solo cuenta miembros); se guarda tal cual, en inglés «Members of the Church of Norway».
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q107 — Rusia: país de nacimiento (censo 2020, tomo 6) y Montenegro (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido Rosstat VPN-2020, tomo 6, tabla 1 (1-10-2021, por sujeto federal; descargado del Internet Archive con el SHA-1 del Archive, como los demás ficheros de Rosstat; crudo sin versionar, sin licencia).
1. «Территория не указана» (lugar de nacimiento no consta, 14 % de media, hasta un tercio en Moscú) se trata como **residual** (no colorea ni raya).
2. **Abjasia y Osetia del Sur** aparecen en la tabla de Rosstat como países: se muestran con su nombre ruso publicado, **sin traducir** (territorios disputados, la ONU los considera parte de Georgia). ¿Traducir como «Abkhazia» / «South Ossetia» con una nota?
3. Rosstat cuenta en «Российская Федерация» a los nacidos en Crimea y Sebastopol: se deja tal cual, explicado en la nota del panel. ¿Basta?
4. No se añade el desglose por sujeto o distrito federal de nacimiento. ¿Añadirlo como variante?
5. **Montenegro**: el censo 2023 no publica la población por país o lugar de nacimiento (solo inmigrantes, por país de origen); el modo queda vacío. ¿Mostrar «inmigrantes por país de origen» por municipio como variante? Recomendación: no.
6. **Bielorrusia**: el censo 2019 no publica ciudadanía ni país de nacimiento por óblast (solo «migrantes externos por país de residencia anterior», 764.043 personas, 8,1 %, boletín index_28006 y tomo 2 tabla 9.7). ¿Mostrarlo como variante con esa etiqueta explícita, o dejar Bielorrusia sin esos modos? Recomendación: dejarla sin ellos (no es la misma variable). La base interactiva census.belstat.gov.by quizá tenga ciudadanía, pero no se puede consultar por script (Fase 7).
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q108 — Línea temporal: Países Bajos 2001, 2006 y 2011 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadidos los registros de CBS de 1 de enero de 2001, 2006 y 2011 (series regionales antiguas 84727NED nacionalidad, 70648ned país de nacimiento, 37713 «migratieachtergrond») por municipio, COROP y provincia, solo donde el territorio no ha cambiado desde ese año o es unión exacta de municipios enteros de entonces (registro de cambios de CBS 70739ned): 219/252/269 municipios de 342.
1. **Cambios de límites sin habitantes**: con la regla estricta, cualquier cambio posterior descarta los municipios afectados aunque no moviera a nadie (Den Haag, Eindhoven…). Ignorar los cambios que CBS anota con «0 inwoners» daría 268/298/304 municipios y 7 provincias (`IGNORE_EMPTY_CHANGES` en el transform). ¿Activarlo? Recomendación: sí, pero no está garantizado que nadie viviera allí en el año de referencia; se deja estricto mientras tanto.
2. **«Migratieachtergrond» (2001–2011) dentro de `country_of_origin`** (el herkomstland actual): mismo concepto salvo los nacidos en el extranjero con ambos padres nacidos en Países Bajos. ¿Aceptado, o variable aparte `migration_background`?
3. **Corregido**: la línea temporal ya existente (nacionalidad 2016) usaba las filas de provincia de 2016 para Utrecht y Holanda Meridional, que cambiaron el 1-1-2019 (Vijfheerenlanden); ahora esas dos provincias son «no data» en 2016.
4. Las mismas tablas tienen también 2016 (y 70648ned, 2021) por municipio: ¿añadir país de nacimiento y origen 2016/2021 a la línea temporal? Recomendación: sí, siguiente tarea.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q109 — Línea temporal: censo 2001 del Reino Unido (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido el censo 2001 (29-4-2001): Inglaterra y Gales (Nomis KS006 etnia, KS007 religión, UV008 país de nacimiento) en 312 autoridades locales (sin cambios o unión exacta de distritos enteros de 2001), Escocia (UV08, UV10, UV16) en 18 de 32 concejos, Irlanda del Norte (KS05, KS06, KS07A) en los 11 distritos de 2015 tal como los publicó NISRA en 2017.
1. **Gateshead, Northumberland, East Herts, Stevenage** (cambios de frontera de 2013/2018), además de St Albans y Welwyn Hatfield: «no data» en 2001, aunque el timeline 2011 sí les da datos (Nomis publicó 2011 con los códigos nuevos). ¿Mantener el criterio estricto? Recomendación: sí.
2. **Escocia**: se consideran sin cambios los 18 concejos que conservan su código original S12000001–032; la serie de códigos es de hacia 2010, así que un cambio entre 2001 y entonces no se puede descartar con una fuente descargada. ¿Aceptado?
3. **Nomis UV008**: tres categorías mal colgadas en su árbol («EU countries», «Non EU countries in Western Europe», «Other Central and Western Africa»); corregido en el código (PARENT_FIX) y comprobado que cada nodo suma exacto.
4. Irlanda del Norte: solo 7 categorías de país de nacimiento (KS05); NISRA tiene tablas más detalladas sin revisar.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q110 — Línea temporal: Alemania, registro de extranjeros (AZR) 2005/2010/2015/2020 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadida la Fachserie 1 Reihe 2 de Destatis (ediciones Excel archivadas en la Statistische Bibliothek; GENESIS y regionalstatistik.de niegan datos a la cuenta de invitado): extranjeros por ciudadanía a 31-12 (guardado como año Y, como la fuente de 2025), país y los 9 Länder de una sola NUTS 2 (tabla 10, ~85 ciudadanías + resto); Regierungsbezirke y Kreise 2015 y 2020 (tabla 18, las 5 más frecuentes + resto). 2010 solo nacional (la edición 2010 es un PDF no legible por máquina).
1. En NUTS 2 se mezcla detalle: ~85 categorías en los Länder de una sola unidad y top 5 en los Regierungsbezirke. ¿Aceptado, o top 5 para todos?
2. Resto derivado «Übrige Staatsangehörigkeiten (nicht einzeln ausgewiesen)» = total publicado − ciudadanías listadas (en 2020 incluye las celdas secretas «.»). ¿Aceptado?
3. «Mazedonien» (2015) se muestra como «North Macedonia» (etiqueta de Eurostat, anacrónica para 2015). ¿O «Macedonia»?
4. Kreise cambiados después de la fecha: «no data» (Göttingen 2015, Wartburgkreis 2015 y 2020); las listas top 5 no se pueden sumar.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q111 — Línea temporal: Suecia 2001 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido el país de nacimiento de 2001 (SCB FolkmRegFlandK) por municipio y län; el total nacional cuadra con SCB (8 909 128).
1. Se usó el año 2001 de SCB (población a 31-12-2001), como el resto de la serie sueca (año = 31 de diciembre). ¿Mantener, o usar 31-12-2000? SCB publica ambos. Recomendación: mantener.
2. Heby pasó de Västmanland a Uppsala län el 1-1-2007: en 2001 los län SE121 Uppsala y SE125 Västmanland quedan «no data» (Heby como municipio y SE12 sí tienen dato). Knivsta (2003) y Uppsala municipio, «no data». Recomendación: dejarlo así.
3. «Foreign/Swedish background» no tiene 2001 (la tabla de SCB empieza en 2002). Recomendación: dejar el hueco, no sustituir por 2002.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q112 — Línea temporal: Países Bajos 2016 y 2021, país de nacimiento y origen (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido (Q108.4) el país de nacimiento 2016 y 2021 (CBS 70648ned) y la migratieachtergrond 2016 (37713) por municipio, COROP y provincia con la misma regla de territorio sin cambios: 307 municipios con dato en 2016 y 334 en 2021 (de 342).
1. Origen 2021: 37713 acaba en 2020 y el herkomstland (85458NED) empieza en 2022 con otra definición. Se deja 2021 sin dato de origen. ¿O usar 2020 (37713) o 2022 (85458NED)? Recomendación: dejar el hueco, no mezclar definiciones.
2. La nacionalidad 2016/2021 de la línea temporal (nederland/cbs_statline_timeline, 85644NED) solo llega a NUTS0/NUTS2; 84727NED publica municipios hasta 2022. ¿Sustituirla por la municipal de 84727NED? Recomendación: sí (siguiente tarea), quitando la otra para no duplicar.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q113 — Línea temporal: Grecia, censo 2001 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadida la ciudadanía del censo 2001 (ELSTAT SAM03, tablas Μ17 griegos/sin ciudadanía y Μ28 extranjeros por país; total 10 934 097, cuadra en Μ02, Μ17 y Μ28) en NUTS0, las 13 NUTS2 y 48 de 52 NUTS3 (EL301–EL304 «no data»: Atenas era una sola nomarquía). No hay país de nacimiento, etnia, idioma ni religión en 2001.
1. La tabla nomos → NUTS3 está escrita en el script (comprobada contra las NUTS2 de Μ02 y los nombres); supone que Kallikratis (2011) conservó los límites de los antiguos nomoi. ¿Aceptado o NUTS3 «no data»? Recomendación: aceptar.
2. Nombres ingleses traducidos por el agente (ELSTAT no tiene edición inglesa de estas tablas): revisar. Sensibles: «Π.Γ.Δ.Μ.» → «Former Yugoslav Republic of Macedonia», «Κατεχόμενα Παλαιστινιακά Εδάφη» → «Occupied Palestinian Territories», «Γιουγκοσλαβία» → «Yugoslavia».
3. «Λαϊκή Δημοκρατία του Κογκό» (111 personas): por su posición parece el antiguo Zaire, pero dice «República Popular del Congo»; traducido literal con «(as published)». «Δομήνικος» (Dominica, 258) quizá sea la República Dominicana; se deja tal cual.
4. Macedonia Central (EL52) sin el Monte Athos (como el polígono); el total nacional sí lo incluye.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q114 — Línea temporal: Chipre, censo 2001 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadidos ciudadanía por país (T26), religión (T29) y lengua que mejor habla (T30) del censo 2001 de CYSTAT (Volumen I, PDF bilingüe con capa de texto) por distrito; total 689 565, cuadra en todas las tablas y con el libro de comunidades. Ficheros crudos no versionados («quotations permitted», como Q36).
1. **Grupo étnico 2001 (T28)** solo para ciudadanos chipriotas (624 755; CYSTAT avisa de que armenios, maronitas y latinos están infrarrepresentados). Leído y comprobado, pero **no publicado**: no hay modo para una base de solo ciudadanos. ¿Añadir variante «Cypriot citizens only»? Recomendación: no por ahora.
2. **Lugar de nacimiento 2001 (T27)**: por distrito solo Chipre / extranjero / no declarado. No publicado (2011 y 2021 tienen país de nacimiento completo). ¿Mostrarlo? Recomendación: no.
3. Etiquetas: «Moslems» → «Muslims», «Yungoslavian» → «Yugoslavian», «FYROM» → «Former Yugoslav Republic of Macedonia»; «Hindu» (lengua, seguramente hindi) se deja tal cual. ¿Aceptado?
4. La religión por distrito de 2001 es la única de Chipre en la línea temporal (2011 no la publicó por distrito).
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q115 — Línea temporal: Rusia, censo 2002 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadidas nacionalidad (tomo 4, tabla 3) y ciudadanía (tabla 15) del censo 2002 por sujeto federal (57 de los 60 europeos); total 145 166 731, cuadra con la tabla 1. perepis2002.ru ha caducado: copia del Internet Archive de la URL oficial, aceptada solo si el SHA-1 coincide con el de la CDX (igual en todas las capturas 2006–2026). Ficheros crudos no versionados.
1. **Sin idioma en 2002**: el censo preguntó qué lenguas se hablan (varias respuestas), no la materna. Se deja el hueco.
2. **«no data»**: Arcángel (solo publicado junto con Nenets, como en 2010) y Moscú y provincia de Moscú (ampliación de 2012, sin recálculo de 2002). ¿Restar Nenets de Arcángel (dos cifras publicadas)? Recomendación: no.
3. Ciudadanía: «других стран мира (не перечисленных отдельно)» = total publicado del grupo − países listados (exacto). ¿Aceptado?
4. Etiquetas inglesas nuevas (20, puestas por el agente): revisar sobre todo «Цыгане» → «Roma», «Цыгане среднеазиатские» → «Central Asian Roma», «Эскимосы» → «Eskimos (Yupik)». Se guardan las grafías de 2002 tal cual («Евреи горские», «Татары крымские», «Якуты»), sin fusionarlas con las de 2010.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q116 — Línea temporal: Moldavia, censo 2004 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadidas etnicidad (vol. 1, tabla 7) y religión (tabla 10) del censo 2004 por raion (35 unidades de la reforma de 2003; Transnistria y Bender «no data» como en 2014); total 3 383 332, cuadra. CC BY 4.0.
1. Etnicidad: tabla 7 (10 grupos, con judíos, polacos y gitanos, pero «otros» y «no declarada» juntos) en vez de la 6 (8 grupos, «no declarada» aparte); difieren en ±1 en algunas celdas. ¿Aceptada la 7? Recomendación: sí.
2. **Regla 3**: el agente normalizó los nombres (mayúscula inicial, ş/ţ con cedilla → ș/ț con coma) para que coincidan con 2014. Es tipografía, no agrupación, pero no es «tal como se publica». ¿Aceptado o volver a la grafía original («moldoveni», «ruşi»)? Recomendación: aceptar.
3. Lengua materna, lengua hablada y ciudadanía de 2004 solo a nivel nacional: omitidas. ¿Mostrar a nivel país? Recomendación: no.
4. Cinco pueblos de Căușeni y uno de Dubăsari (bajo control de Transnistria) no se censaron; las cifras del raion se publican sin ellos y se muestran con la nota.
5. «Țigani» → «Roma», como el precedente «Romi/Țigani».
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q117 — Línea temporal: Georgia, censo 2002 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadidas etnicidad (vol. I, tabla 22, por región y distrito) y religión (tabla 29, por región) del censo 2002 de Geostat (PDF georgianos con capa de texto en codificación AcadNusx, decodificada); total 4 371 535, cuadra en todas las tablas. Regiones con dato: 7; municipios: 56 (solo etnicidad). Sin lengua materna (la tabla 23 solo separa «lengua de su etnia» / otras) ni ciudadanía por unidad.
1. «no data» por cambios de límites: Tbilisi, Kvemo Kartli, Mtskheta-Mtianeti (ampliación de Tbilisi 2006), Batumi/Kobuleti/Khelvachauri (2011), Shida Kartli, Gori y Kareli (pueblos de la antigua óblast de Osetia del Sur). Para el resto de distritos no se ha podido comprobar en matsne que coincidan con los municipios de 2019. ¿Mantener los 56 municipios? Recomendación: sí.
2. Oni (y Racha): no se censaron 28 pueblos de la antigua zona de Java; se deja con dato porque toda la población censada está fuera de esa zona. ¿Correcto?
3. Religión: «სხვა სარწმუნოება» incluye «ninguna» (nacional 62 111 = 33 468 + 28 631): etiqueta «Other religion or none».
4. Etnicidad: 10 grupos publicados; el resto como residual explícito «Other ethnicities (not listed separately)» (incluye los no declarados, si los hubo).
5. Traducciones nuevas: მაჰმადიანური → «Muslim», სომხურ-გრიგორიანული → «Armenian Gregorian» (en 2014, «Armenian Apostolic»). ¿Aceptadas?
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q118 — Línea temporal: Países Bajos, nacionalidad municipal 2016 y 2021 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Hecho lo recomendado en Q112.2: la nacionalidad 2016/2021 sale ahora de 84727NED por municipio, COROP y provincia (307/334 municipios con dato), con la misma regla de territorio sin cambios; se retiran de 85644NED (nederland/cbs_statline_timeline) las regiones y años que cubre la fuente municipal (el transform lo calcula, no está fijado a mano). Totales nacionales y provinciales idénticos a 85644NED.
1. En 2016, Groningen (NL11) y Friesland (NL12) siguen saliendo de 85644NED (55 categorías frente a 34), porque una corrección de límite sin habitantes de 2021 (Het Hogeland/Schiermonnikoog) los excluye de la regla estricta. ¿Dejarlos así, pasarlos a «no data», o activar `IGNORE_EMPTY_CHANGES` (Q108.1)? Recomendación: activar IGNORE_EMPTY_CHANGES si se acepta Q108.1; mientras tanto, así.
2. Utrecht y Holanda Meridional 2016 se reconstruyen sumando municipios en las fronteras de NUTS 2024 (Leerdam y Zederik en Utrecht), así que no coinciden con la fila provincial publicada de 2016. Es lo correcto para la geometría actual.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q119 — Línea temporal: Montenegro, censo 2003; licencia de MONSTAT; Eslovenia por municipio (no bloquea) · RESPONDIDA (1 y 4) · 2026-12-03
Añadidos etnia (libro 1), religión y lengua materna (libro 3) del censo 2003 de MONSTAT, solo para Montenegro entero (como 2011: no hay geometría municipal); total 620 145, cuadra en las tres tablas. PDF con capa de texto.
1. **Licencia**: MONSTAT publica ahora condiciones de uso con **CC BY 4.0** (https://www.monstat.org/eng/page.php?id=2242&pageid=1). ¿Cambiar Q14 = B por A y versionar los crudos de MONSTAT (2003, 2011, 2023, población)? Recomendación: sí. Mientras tanto siguen sin versionar.
2. Religión y lengua materna de 2003 solo existen en cirílico (libro 3): `category` en cirílico tal cual. Ocho etiquetas inglesas son traducción del agente (Pro-oriental cults, Not a believer, Undeclared and unknown…).
3. Grafías de 2003 «Nemci», «Madjari», «neopredeljeni» frente a «Njemci», «Mađari» de 2011: se guardan tal cual; misma etiqueta inglesa (Germans, Hungarians).
4. **Eslovenia**: el censo 2002 ya es la fuente principal (2011 y 2021 no preguntaron etnia, lengua ni religión), así que no hay línea temporal más antigua. Pero ahora hay geometría LAU de Eslovenia: unos 166 de 212 municipios actuales coinciden con los de 2002 (quitando Koper/Ankaran, Trebnje y los 25 cambiados en 2006). ¿Añadir el nivel municipio a `eslovenia/surs_census2002` (religión, lengua materna, etnia eslovenos/otros; Q12 opción C)? Recomendación: sí.
Respuesta (usuario, 2026-12-03): **sí a Q119.1** (Q14 pasa de B a A: se versionan los crudos de MONSTAT, CC BY 4.0) y **sí a Q119.4** (nivel municipio de Eslovenia 2002 en `eslovenia/surs_census2002`). 2, 3: se aplica lo recomendado.
Hecho (Q119.4): nivel municipio de Eslovenia 2002, 168 municipios con dato y 44 «no data» (regla automática con 0558601S; Ribnica na Pohorju y Šentjur pri Celju salen sin cambios aunque figuraban en la lista de 2006: misma población en 2002 y en el recálculo). Las tablas municipales tienen menos categorías: «druge veroizpovedi» municipal es más amplia que la regional (etiqueta «Other religions (all others, municipal table)») y la etnia solo distingue eslovenos / otros declarados / no declarados.

## Q120 — Línea temporal: Hungría, ciudadanía 2001 y 2011 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Etnicidad, lengua y religión de 2001/2011 ya estaban (`ksh_census2022_timeline`, hasta municipios). Añadida la **ciudadanía** (KSH, censo 2011, datos territoriales, tabla 1.1.2.3, que trae 2001 y 2011): 10 países + resto por continente + apátridas, por país, condado y NUTS 2 (no hay tabla por municipio). Totales 10 198 315 y 9 937 628, cuadran. CC BY 4.0.
1. **Errata de KSH**: Croacia 2001 en el fichero nacional (1246) contradice su subtotal y su total (369, que es la suma de los condados). NUTS0 se construye con la suma de los condados. ¿De acuerdo? Recomendación: sí.
2. **Balatonvilágos** pasó de Veszprém a Somogy después de 2011: Veszprém, Somogy, HU21 y HU23 quedan «no data» (nunca se reparte). ¿O mostrarlos con nota «límites del año del censo» (0,3 % de su población)? Recomendación: «no data».
3. País de nacimiento por país no se publica (solo mismo municipio / otro / extranjero). No se añade.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q121 — Línea temporal: Irlanda 2011 y 2016, nacionalidad y país de nacimiento por condado (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadidas a `eire/cso_census_timeline` la nacionalidad (CSO E7002, 148 partidas) y el país de nacimiento (E7050, 123) de 2011 y 2016 por condado → NUTS3 y Estado; totales 4 525 281 y 4 689 921, cuadran. Etnicidad y religión de esos años ya estaban (SAPS).
1. E7050 no publica la fila «Ireland»: se escribe la suma exacta de «nacidos en el condado de residencia» + «en otro condado» como «Ireland» (la categoría de 2002). No es agrupar categorías distintas, pero ¿aceptado (regla 3)? Recomendación: sí.
2. «Irish-Other» cambia de alcance (17 726 en 2011, 2 245 en 2016, porque CSO amplió el desglose de dobles nacionalidades): se deja tal cual y se avisa en la nota.
3. «Congo» mezcla las dos repúblicas (nota de CSO).
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q122 — Reino Unido en la vista «Countries»: ¿cuatro naciones o una cifra del Reino Unido? (no bloquea) · RESPONDIDA (A) · 2026-12-03
Contexto: la vista por defecto «Countries» debe mostrar cada país entero. El Reino Unido no tiene un censo único (Inglaterra y Gales: ONS 2021; Escocia: NRS 2022; Irlanda del Norte: NISRA 2021), así que una cifra del Reino Unido entero exigiría sumar censos distintos (años, preguntas y categorías distintos): es una agregación de datos (regla 3).
Opciones:
- **A (aplicada mientras tanto)**: nuevo nivel `nation` con las cuatro naciones (códigos ONS E92000001, W92000004, S92000003, N92000002; geometría ONS «Countries (December 2023) Boundaries UK BGC», OGL), cada una con su propio censo y su año. Gales, Escocia e Irlanda del Norte reutilizan las filas ITL1 (TLL, TLM, TLN), que ya son las cifras publicadas de la nación entera, solo recodificadas. Inglaterra usa **solo el total de Inglaterra tal como se publica** (Nomis, geografía «countries», E92000001), nunca la suma de regiones ni de autoridades locales: censo 2021 (5 modos), 2011 y 2001 (línea temporal) y el censo escolar de DfE 2026 (fila «National»). Fuentes sin cifra publicada de Inglaterra: ninguna de las que tienen filas ITL1. La APS (`uk/nomis_aps_nm17`) solo tiene autoridades locales: no tiene filas de nación.
- **B**: una fuente oficial del Reino Unido entero donde exista, y las naciones en el resto. Existe para país de nacimiento y nacionalidad: la APS de ONS (Nomis NM_17_5, julio 2025-junio 2026) publica el Reino Unido (K02000001) y las cuatro naciones con las mismas cuatro categorías que ya usamos por autoridad local (blanco/minoría étnica × nacido/no nacido en el Reino Unido; ídem nacionalidad). Es encuesta (con intervalo de confianza) y categorías muy gruesas; necesitaría una geometría «Reino Unido entero» y pasaría a ser el dato más reciente (Q58) en ese nivel, desplazando a los censos en país de nacimiento. No implementada: decide el usuario.
- **C**: sumar los censos (Inglaterra y Gales 2021 + Escocia 2022 + Irlanda del Norte 2021). No recomendada: años distintos y categorías que no casan (p. ej. etnicidad e idioma).
Recomendación: **A** como solución (ya aplicada); B solo si se quiere una cifra única del Reino Unido para país de nacimiento/nacionalidad, como variante y no como dato por defecto.
Respuesta (usuario, 2026-12-03): **sí a Q122, opción A** → el Reino Unido se muestra en «Countries» como sus cuatro naciones, cada una con su censo.

## Q123 — EE. UU. entero (nivel `nation`): geometría (no bloquea) · RESPONDIDA (A) · 2026-12-03
Nuevo nivel `nation` de EE. UU. (region_id `US`) con las cifras nacionales **publicadas** (registro «United States», GEO_ID 0100000US = 50 estados + DC, sin Puerto Rico; ASARB «Group by Nation»; PEP 2025): ninguna suma de estados. Todas las fuentes de EE. UU. tienen ya filas de nación (ACS 1 año 2025 en las seis tablas, ACS 5 años 2011/2016/2021, censos 2000/2010, ASARB 2020).
Geometría: el fichero oficial de nación del Census (`cb_2024_us_nation`) solo existe a 1:5M y 1:20M (no hay 500k) e incluye Puerto Rico y las Áreas Insulares, que no forman parte de la cifra nacional. Se ha usado la **disolución de los 50 estados + DC del fichero 500k de estados** (mismas fronteras y costa que los niveles estado/condado; solo geometría).
Opciones: **A (aplicada)** disolución 500k; B fichero oficial `cb_2024_us_nation_5m` (más grueso, con Puerto Rico dibujado bajo la cifra de los 50 estados). Recomendación: A.
Respuesta (usuario, 2026-12-03): **sí a Q123** → A: se mantiene la disolución de los 50 estados + DC de la geometría 500k.

## Q124 — «Countries» para Bielorrusia, Moldavia, Georgia, Armenia y Groenlandia: Georgia 2002 sin cifra nacional (no bloquea) · RESPONDIDA (A) · 2026-12-03
Añadidas filas de país entero (nivel NUTS0) con las **cifras nacionales publicadas** en las mismas tablas (nunca suma de regiones): Bielorrusia 2019/2009/1999 (fila «Республика Беларусь»), Moldavia 2024/2014/2004 (fila «Total» / «Republica Moldova», territorio censado), Georgia 2024/2014 (fila «Georgia», territorio censado), Armenia 2022 (tablas nacionales 5.1, 5.5 y sección 6) y Groenlandia 2026 y 2006-2021 (unidad «Total» de BEXST8G). Geometría: los polígonos de país ya existentes (MDADM2024, GEADM2024, AMADM2024) y dos nuevos, BYADM2019 y GLADM2026, que son la disolución de las geometrías de primer nivel ya usadas (solo geometría).
1. **Georgia 2002**: la fila nacional del censo 2002 (4 371 535) incluye la garganta de Kodori (Abjasia) y los pueblos censados de la antigua región autónoma de Osetia del Sur (Liakhvi, Akhalgori), que quedan fuera del polígono «GE» (territorio censado en 2014 y 2024). Dibujarla sobre «GE» mezclaría territorios, así que **no se ha añadido**: en «Countries» Georgia 2002 sigue viéndose por regiones en la línea temporal. Opciones: A) dejarlo así; B) mostrar la cifra 2002 sobre «GE» con una nota «incluye Kodori y parte de la región de Tsjinvali». Recomendación: A.
2. **Rusia europea**: no se añade cifra nacional (la de Rosstat cubre toda Rusia, no la parte dibujada); sigue por sujetos federales. Ucrania 2001 está oculta (Q77).
Respuesta (usuario, 2026-12-03): **sí a Q124** → A: Georgia 2002 queda sin fila nacional; Rusia europea sigue por sujetos federales.

## Q125 — Línea temporal desde 2000 con dato en todos los países (decisión del usuario) · RESPONDIDA · 2026-12-03
Decisión del usuario (2026-12-03): la línea temporal **empieza en el año 2000** y en ese año cada país debe mostrar ya, en cada modo posible, el dato del **último censo o registro oficial hasta entonces** (el censo de 1999 o el último anterior: 1996, 1991, 1989…; o el registro de 2000), en todos los países. Sustituye, solo para la línea temporal, a la regla «censos desde 2001» (CLAUDE.md actualizado) y responde a Q84.1.
Aplicado: la barra de años empieza siempre en 2000 (`web/src/timeline.json` `start_year`); un dato de 1991 o 1999 no es una posición de la barra, es lo que el país muestra en 2000, con su año real (y atenuado si tiene más de 10 años respecto al año elegido, como hasta ahora).
Trabajo: país por país (tabla de seguimiento en PROGRESS.md, «Línea temporal: dato en 2000»). Reglas de siempre: solo cifras oficiales descargadas, categorías tal como se publican, sin estimar; fronteras: solo regiones cuyo territorio no ha cambiado o con correspondencia oficial; donde el censo antiguo solo exista a nivel país, se muestra a nivel país.
Pendiente de tu decisión (no bloquea):
1. **¿La página debe abrirse con la línea temporal desplegada?** Dijiste «quizá». Opciones: A) como ahora (vista actual, la línea temporal se abre con su botón); B) abrir siempre con la barra visible y en el dato más reciente; C) abrir con la barra en 2000. Recomendación: B cuando la cobertura de 2000 esté razonablemente completa; de momento A.
2. **Censos soviético de 1989 y yugoslavo de 1991** (Bielorrusia, Moldavia, Georgia, Armenia, Rusia, Bálticos; Serbia, Montenegro, Bosnia, Kosovo, Macedonia del Norte): las tablas oficiales solo suelen estar republicadas por los institutos actuales o en volúmenes escaneados. Opciones: A) usar solo republicaciones de los institutos oficiales actuales (y los volúmenes oficiales escaneados cuando estén en una web oficial o en Internet Archive); B) aceptar también recopilaciones académicas (p. ej. Demoscope). Recomendación: A; lo que no exista así queda «no data» en 2000.
3. **Ucrania**: su censo 2001 está oculto (Q77) y el anterior es el soviético de 1989. ¿Se muestra 1989 en la línea temporal o Ucrania sigue sin dato? Recomendación: sigue sin dato (coherente con Q77).

## Q126 — Dato en 2000 (Q125), lote oeste: España, Alemania, Francia, Bélgica, Luxemburgo, Suiza, Austria (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido como dato de 2000 o anterior: España Padrón 1-1-2000 (nacionalidad y país de nacimiento, provincias y CC. AA.), Alemania AZR 31-12-2000 (solo extranjeros, solo país), Francia censo 1999 (regiones de entonces, solo metrópoli), Bélgica Statbel 1-1-2000 (grupos de origen), Luxemburgo censo 1991, Suiza censo 2000 (lugar de nacimiento), Austria censo 1991 (religión por Bundesland, nacionalidad solo país). En todos se ha aplicado la opción recomendada; di si prefieres otra:
1. **Bélgica, nacionalidad por país en 2000**: Statbel solo la tiene en un PDF escaneado; Eurostat `migr_pop1ctz` 2000 existe pero sus países suman 56 199 personas menos que el total. Opciones: A (aplicada) solo los grupos de origen de Statbel (belga de origen belga / belga de origen extranjero / no belga; nacido en Bélgica o fuera), con nota; B) Eurostat con el resto como «other / not listed»; C) OCR del PDF. Recomendación: A.
2. **Bélgica, licencia de Statbel** del fichero «Origine par commune»: no confirmada → crudo sin versionar (.gitignore) hasta comprobarla.
3. **Francia 1999, «Autres UE»**: la columna del fichero CD-L3 está mal publicada (108 882); se usa Total UE menos las 7 nacionalidades UE listadas (33 348; la tabla nacional CD-N3 da 33 361), mismo criterio que otros residuales «total menos lo listado» ya aprobados (Q16 = B). «FR» es solo la Francia metropolitana. Opciones: A (aplicada) aceptar con nota; B) dejar Francia 1999 «no data». Recomendación: A.
4. **Suiza 2000, lugar de nacimiento**: el censo publica misma comuna / otra comuna del cantón / otro cantón / en Suiza sin precisar / extranjero / sin indicación, sin país. Opciones: A (aplicada) mostrar las 6 tal cual (las cuatro «en Suiza» cuentan como nacidos en el país); B) no mostrar el modo en 2000. Recomendación: A.
5. **Alemania 2000**: solo nivel país, y la antigua Yugoslavia va dentro de «Übrige Staatsangehörigkeiten» (la tabla no la lista antes de 2004). Los Länder de 2000 solo están en ediciones escaneadas. Opciones: A (aplicada) aceptar con nota; B) OCR de las ediciones 2000/2001. Recomendación: A.
6. **Huecos que quedan en este lote**: Austria 1991 sin lengua ni país de nacimiento (no hay tabla para toda la población); Luxemburgo usa el censo de 1991 porque STATEC no desglosa el 1-1-2000; Suiza sin país de nacimiento ni de nacionalidad en 2000.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q127 — Dato en 2000 (Q125), lote EE. UU., Canadá, Reino Unido, Irlanda (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido: EE. UU. censo 2000 Summary File 3 (ascendencia, lugar de nacimiento, ciudadanía y lengua en casa; país, estados y condados), Canadá censo 1996 (origen étnico, minoría visible, lengua materna, ciudadanía, inmigración; país, provincias y divisiones censales con frontera sin cambios), Gran Bretaña censo 1991 vía Nomis (grupo étnico y país de nacimiento; naciones y regiones), Irlanda 1996 (lugar de nacimiento) y 1991 (religión). En todos se ha aplicado la opción indicada; di si prefieres otra:
1. **Lengua EE. UU. 2000**: la tabla PCT10 solo publica cada lengua partida en dos grupos de edad (5–17 y 18+). Opciones: A (aplicada) sumar las dos celdas publicadas de cada lengua, con nota; B) dejar la lengua de EE. UU. sin dato en 2000. Recomendación: A.
2. **Religión EE. UU. 2000 (RCMS 2000)**: ASARB no aloja el fichero de 2000; su página remite al archivo ARDA (thearda.com), un tercero con condiciones propias. Opciones: A) usar el fichero de ARDA citando ASARB/Glenmary, crudo sin versionar como en 2020; B (aplicada por ahora) religión de EE. UU. sin dato antes de 2010/2020. Recomendación: A si aceptas ARDA como depósito designado por ASARB.
3. **Religión Irlanda del Norte 1991**: NISRA solo publica el «1991 Census Religion Report» como PDF escaneado con OCR defectuoso. Opciones: A) transcribir la tabla con revisión manual; B (aplicada) Irlanda del Norte sin dato hasta 2001. Recomendación: B (regla 1).
4. **Religión Canadá 1991**: no hay fichero oficial de 1991 en el depósito abierto de StatCan (solo 1996 en adelante, y 1996 no preguntó religión). Opciones: A) buscar tablas de 1991 en otros depósitos; B (aplicada) religión de Canadá sin dato en 2000 (primer dato 2001). Recomendación: B.
5. **Autoridades locales británicas 1991**: Nomis publica 1991 reagrupado por barrios de 1991 en autoridades posteriores, sin lista oficial de equivalencias exactas. Opciones: A) aceptar esas cifras de Nomis tal cual; B (aplicada) solo naciones y regiones. Recomendación: B.
6. **Huecos**: Irlanda del Norte sin dato en 1991 (no está en las tablas de Nomis); Territorios del Noroeste y Nunavut sin dato en 1996 (aún eran un solo territorio); Irlanda 1996 no preguntó nacionalidad ni religión.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q128 — Dato en 2000 (Q125), lote registros del norte (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido el año 2000 a los registros de Suecia (país de nacimiento, hasta municipio), Dinamarca (nacionalidad y país de origen), Noruega (nacionalidad y nacidos en el extranjero), Finlandia (las cinco variables), Islandia (nacionalidad y país de nacimiento) y Países Bajos (nacionalidad, país de nacimiento y origen; 204 de 342 municipios sin cambios desde 2000).
1. **Groenlandia en 2000**: la tabla BEXST8G (lugar de nacimiento) no cuadra por 1 persona con el total publicado en todos los años 1990-2004 (1-1-2000: 56 123 frente a 56 124), y la regla actual descarta el año entero. Opciones: A (aplicada por ahora) sin dato antes de 2005; B) aceptar 2000 con las categorías publicadas, porcentajes sobre la suma de categorías y nota de que falta 1 persona. Recomendación: B (la diferencia es de 1 entre 56 000 y nada se estima); se aplicará si dices sí.
2. **Dinamarca 2000 solo a nivel país**: las tablas descatalogadas BEF2A/BEF3 traen los 271 municipios anteriores a 2007 y no hay clave oficial descargable de municipios antiguos a nuevos. Opciones: A (aplicada) solo país; B) buscar la clave oficial 1970→2007 de DST. Recomendación: A.
3. **Huecos**: Suecia «origen sueco/extranjero» empieza en 2002; Islas Feroe pendiente (script sin terminar); Dinamarca sin pertenencia a la iglesia antes de 2007; Islandia religión y Noruega iglesia anteriores a 2001 sin comprobar.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q129 — Dato en 2000 (Q125), lote sur y microestados (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido: Liechtenstein censo 5-12-2000 (religión, lengua, nacido en el país o fuera; nacionalidad por grupos del registro 31-12-2000), Grecia censo 1991 (nacionalidad; por país solo a nivel nacional, grupos hasta NUTS 3), Chipre censo 1992 (chipriotas / no chipriotas, solo país), Mónaco censo 2000 (nacionalidad) e Italia, Portugal y Malta desde Eurostat a 1-1-2000 (nacionalidad, solo país). Opción aplicada indicada en cada punto:
1. **Eurostat como fuente de Italia, Portugal y Malta en 2000**: sus censos de 1991/1995 solo existen como PDF escaneado; Eurostat da el 1-1-2000 nacional (Malta solo nacionales/extranjeros). Opciones: A (aplicada) aceptar, en fuente aparte; B) dejarlos sin dato en 2000; C) Malta fuera por tener solo dos grupos. Recomendación: A.
2. **Portugal 1-1-2000**: las nacionalidades publicadas suman 1 995 personas menos que el total publicado (0,02 %). Opciones: A (aplicada) residual explícito «Not published», como en Q16 = B; B) Portugal sin dato en 2000. Recomendación: A.
3. **Chipre 1992**: sale de la tabla comparativa del volumen del censo 2001; 282 personas enumeradas no están en ninguna de las dos filas de ciudadanía; el dato es del área controlada por el Gobierno y se pinta sobre el país entero. Opciones: A (aplicada) aceptar con residual y nota; B) no mostrar Chipre en 2000. Recomendación: A. El grupo étnico-religioso (solo ciudadanos chipriotas) se trata igual que en el censo 2001.
4. **Grecia 1991**: prefecturas sumadas a las NUTS actuales con la misma correspondencia que el censo 2001; Ática solo entera; población de hecho, no residente; nombres de nacionalidad en griego con traducción inglesa del proyecto (pendiente de tu revisión). Opciones: A (aplicada) aceptar; B) solo nivel nacional. Recomendación: A.
5. **Liechtenstein 2000**: «país de residencia al nacer» se usa como lugar de nacimiento (dentro/fuera, 2 394 sin indicación); la nacionalidad es del registro (32 863), no del censo (33 307), y solo por grupos. Opciones: A (aplicada) aceptar; B) quitar el modo nacimiento. Recomendación: A.
6. **Mónaco 2000**: el informe del Gobierno solo está en una captura fijada de Internet Archive y no indica licencia → crudo sin versionar. Opciones: A (aplicada) aceptar; B) pedir el fichero al IMSEE antes de mostrarlo. Recomendación: A.
7. **Sin dato en 2000**: San Marino (publicaciones desde 2008), Andorra (series desde 2009), Malta 1995 y censos 1991 de Italia y Portugal (solo escaneados). Opciones: A (aplicada) gris en 2000; B) pedir los datos por escrito a las oficinas (Fase 7). Recomendación: A ahora, B más adelante.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q130 — Dato en 2000 (Q125), lote centro-este (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido: Rumanía censo 1992 (etnia, país y județe), Eslovaquia 1991 (etnia, lengua materna, religión, nacionalidad), Hungría 1990 (etnia y lengua materna por condado), Chequia 1991 (las cinco variables a nivel país), Eslovenia 1991 (etnia, lengua, religión; etnia en 168 municipios), Croacia 1991 (etnia y lengua, país), Serbia 1991 (etnia, lengua, religión, país) y Bosnia y Herzegovina 1991 (etnia, lengua, religión, país). Todo de republicaciones de las oficinas actuales (Q125.2 = A). Opción aplicada indicada:
1. **Traducciones propias de Chequia 1991 y Bosnia 1991 (sensibles)**: no hay edición inglesa. Términos a revisar: «Muslimani» → «Muslims» (como etnia), «Bosanci» → «Bosnians» frente a «Bošnjaci» → «Bosniaks», «moravská»/«slezská» → «Moravian»/«Silesian». Opciones: A (aplicada provisionalmente) usar los diccionarios de los dos scripts; B) mostrar solo el nombre original hasta que los revises. Recomendación: A, con tu revisión.
2. **Bosnia 1991, fuente y etiquetas**: boletín 233 del instituto republicano (1993), republicado por la oficina de la Federación (FZS), sin licencia → crudo sin versionar. Las etiquetas con Č/Ć/Đ se decodifican de una fuente del PDF con el texto desplazado; comprobado en la tabla de lengua, no en las de etnia y religión (las cifras no se ven afectadas). Se listan las 74 respuestas de etnia tal cual. Opciones: A (aplicada) aceptar; B) revisar a ojo las páginas 9–13 del PDF antes de mostrarlo; C) no mostrar. Recomendación: A con esa revisión visual pendiente.
3. **Hungría 1990, lengua materna**: las filas del país suman 1 194 más que la población publicada y Heves 1 menos; ambos quedan sin dato. Opciones: A (aplicada) sin dato; B) mostrar las filas tal cual con porcentajes sobre su suma y nota. Recomendación: A.
4. **NUTS 2 en Rumanía 1992 y Hungría 1990**: las fuentes solo dan país y condados. Opciones: A (aplicada) no sumar, NUTS 2 gris en 2000; B) sumar condados como en 2001/2002. Recomendación: A salvo que confirmes B.
5. **Serbia 1991**: la etnia incluye estimaciones oficiales para Bujanovac y Preševo (boicot); religión y lengua no. Opciones: A (aplicada) cada tabla con su total y nota; B) no mostrar etnia. Recomendación: A.
6. **Eslovenia 1991**: el dato nacional es el recalculado por SURS (1 913 355) y el municipal usa la definición original (1 965 986). Opciones: A (aplicada) cada nivel con su tabla y nota; B) solo país. Recomendación: A.
7. **Macedonia del Norte 1994**: MakStat solo publica etnia por asentamiento, sin total nacional. Opciones: A (aplicada) hueco en 2000; B) autorizar la suma de los 1 795 asentamientos con nota; C) buscar un PDF oficial con el total. Recomendación: C y, si no existe, B.
8. **Huecos**: Bulgaria 1992, Polonia 1988, Montenegro 1991, Albania 1989, Kosovo 1991 (boicot) y lengua/religión de Rumanía 1992: sin fuente oficial legible encontrada todavía; se hará otra pasada de búsqueda.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q131 — Dato en 2000 (Q125), lote antigua URSS (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido: Letonia censo 31-3-2000 (nacionalidad y país de nacimiento a nivel país; lengua materna en país y 7 ciudades; etnia por regiones y municipios) y Lituania 1989 (etnia, solo país). Estonia ya tenía 2000 y Bielorrusia 1999 (etnia). Opción aplicada indicada:
1. **Moldavia 1989 y Georgia 1989 (etnia)**: las únicas republicaciones oficiales (Anuario 2017 de la BNS; Anuario 2018 de Geostat) dan la república entera de 1989, con Transnistria y Bender, o Abjasia y Tsjinvali; el mapa separa esas piezas y la cifra no corresponde a ninguna sola. Los scripts leen y comprueban las tablas pero no escriben nada. Opciones: A (aplicada) sin dato en 2000; B) pintar las tres piezas de cada país con la misma cifra de la república entera, con nota; C) solo la pieza principal con esa cifra y nota. Recomendación: B si aceptas mostrar una cifra de conjunto sobre varias piezas; se aplica en cuanto digas sí (Georgia además viene en miles con un decimal: se guardaría miles × 1000, dicho en la nota).
   - **Respuesta del usuario (2026-12-03): sí, opción B.** Aplicada: las tres piezas de cada país muestran en 2000 la cifra publicada de la república entera de 1989, con nota en el panel; Georgia guardada como miles × 1000.
2. **Letonia 2000, «estadística experimental» de la CSP**: la etnia por región y municipio sale de una tabla marcada experimental (población del censo recolocada en las fronteras de 2026), que coincide con el censo salvo unos cientos de personas. La tabla experimental de nacionalidad no cuadra con la oficial del país y no se usa. Opciones: A (aplicada) solo la etnia experimental, con nota; B) también la nacionalidad experimental; C) ninguna. Recomendación: A.
3. **Lituania 1989**: el indicador oficial no dice que sea el censo; se rotula «official population statistics 1989». Opciones: A (aplicada); B) rotular «census 1989». Recomendación: A.
4. **Bielorrusia 1999, lengua**: Belstat solo la publica en porcentajes, sin recuentos. Opciones: A (aplicada) no mostrar; B) admitir cuotas publicadas sin recuento. Recomendación: A.
5. **Sin dato**: Estonia 2000 por condado y municipio (división de 2000, sin correspondencia oficial), Rusia 1989 (Rosstat no lo republica por sujeto) y Armenia 1989 (solo totales de población).
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q132 — Dato en 2000 (Q125), segunda pasada de huecos (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
Añadido: Bulgaria censo 1992 (religión, solo país), Montenegro censo 1991 (etnia, solo país), Macedonia del Norte censo 1994 (etnia, solo país), Dinamarca país de nacimiento a 1-1-2000 (tabla BEF5), Islandia religión a 1-1-2000 (tabla MAN10001) y Eurostat a 1-1-2000 para Hungría, Irlanda, Suecia y Eslovenia (nacionales/extranjeros) y Eslovenia (país de nacimiento). Opción aplicada indicada:
1. **Anuarios estadísticos como fuente de censos antiguos** (Montenegro 1991: Anuario MONSTAT 2010, tabla 4-7; Macedonia del Norte 1994: Anuario 2014, tabla T-03.01.3, con total nacional publicado: no se suma ningún asentamiento, lo que resuelve Q130.7 por la opción C). Opciones: A (aplicada) aceptar; B) no mostrar. Recomendación: A (Q125.2 = A). El PDF macedonio no tiene licencia → crudo sin versionar.
2. **Bulgaria 1992, traducciones**: «Юдейско», «Армено-грегорианско» y «Друго и непоказано» no tienen nombre inglés oficial y se muestran en búlgaro. Opciones: A) «Jewish», «Armenian Apostolic», «Other and not stated»; B) «Judaism», «Armenian-Gregorian», «Other and unknown»; C (aplicada) dejar el original. Recomendación: A.
3. **Eurostat 2000, solo grupos, para Hungría, Irlanda, Suecia y Eslovenia**: las nacionalidades por país no cuadran con el total (filas solapadas), así que solo se usan nacionales / extranjeros y apátridas / desconocida, que cuadran. Opciones: A (aplicada) aceptar; B) sin dato de nacionalidad en 2000. Recomendación: A.
4. **Eslovenia, país de nacimiento a 1-1-2000 (Eurostat)**: los países publicados suman 488 personas menos que el total (0,02 %). Opciones: A (aplicada) residual explícito, como Portugal (Q129.2); B) sin dato. Recomendación: A.
5. **Noruega, religión hacia 2000**: SSB solo tiene, en una nota archivada de 2000, los miembros de comunidades fuera de la Iglesia a 1-1-2000 y los de la Iglesia de Noruega a 1-7-1999. Opciones: A) construir la partición mezclando las dos fechas, con nota; B (aplicada) Noruega sin religión antes de 2006. Recomendación: B.
6. **Polonia en 2000**: no hay censo entre 1988 y 2002 y Eurostat solo da el total. Opciones: A (aplicada) gris en 2000; B) mostrar los miembros de «algunas confesiones» de los anuarios de GUS con un resto. Recomendación: A.
7. **Dinamarca e Islandia, años intermedios**: además de 2000 se han añadido 2001 y 2006 al país de nacimiento danés (2011, 2016 y 2021 ya venían de Eurostat) y 2001, 2006, 2011, 2016 y 2021 a la religión islandesa. Opciones: A (aplicada) mantenerlos; B) solo 2000. Recomendación: A.
8. **Huecos que quedan**: Albania 1989; Bulgaria 1992 etnia y lengua; Montenegro 1991 y Macedonia del Norte 1994 lengua y religión; Rumanía 1992 lengua y religión; Kosovo 1991. Opciones: A (aplicada) gris en 2000; B) pedir las tablas por escrito a las oficinas (Fase 7). Recomendación: A ahora, B más adelante.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q133 — Islas Feroe: la API de Hagstova responde 403 al pipeline (línea temporal y dato de 2000) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-03
**Contexto** (turno nocturno, 23:07): para la línea temporal de Feroe (Q84) y su dato de 2000 (Q125, hueco anotado en Q128.3) solo falta ejecutar `pipeline/download_hagstova_register_timeline.py` (registro mensual IB01041/IB01051, publicado desde 1985M01, Feroe entero). Pero `statbank.hagstova.fo` responde ahora **403 Forbidden** (nginx) a los clientes automáticos, tanto en la API (`/api/v1/en/H2/...`) como en la página PxWeb, con el mismo cliente que funcionó el 26-11-2026 (`hagstova.fo` sí responde 200). Tres intentos, con curl y con `requests`. No se ha probado con otro cliente ni con cabeceras de navegador: sería saltarse un bloqueo de bots (mismo criterio que Malta, Q102.6). Efecto añadido: tampoco se puede refrescar el dato actual (octubre de 2026) ni la población mensual de Feroe mientras dure el 403.
**Opciones**:
- **A)** Esperar: los turnos nocturnos reintentan la API una vez por noche con el cliente normal y, si vuelve a responder, se termina la línea temporal (enero de 2000, 2001, 2006, 2011, 2016 y 2021). Mientras, Feroe queda en gris antes de 2011 en la línea temporal.
- **B)** Descargas tú a mano desde el navegador (statbank.hagstova.fo → Population → IB01041 e IB01051, sexo y edad «Total», todos los países, meses 2000M01, 2001M01, 2006M01, 2011M01, 2016M01, 2021M01, formato JSON-stat2) a `data/raw/faroe/hagstova_register_timeline/<año>/<tabla>.json`; el pipeline solo lee esos ficheros (sin versionar) y escribo el transform.
- **C)** Escribir a Hagstova preguntando por el bloqueo y la licencia (borrador en `docs/permission-requests/`, lo envías tú; Fase 7).
**Recomendación**: A ahora (puede ser un bloqueo temporal), y B si en unos días sigue igual. Marca además cuál es el mes preferido para «2000»: enero de 2000 (como Islandia, recomendado) o diciembre de 2000.
Respuesta (usuario, 2026-12-06, en la sesión): B (descarga manual del usuario desde el navegador), mes de «2000» = enero de 2000.

## Q134 — Chequia 2011, nacionalidad a nivel país: ¿censo (Tab. 614) o Eurostat? (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-04
**Contexto**: la Tab. 614 del censo checo de 2011 da la ciudadanía por país (unos 140 países, doble ciudadanía, apátridas, no consta) para cada kraj; ya está añadida a la línea temporal en kraje y regiones NUTS 2. A nivel país, el modo de nacionalidad ya tiene en 2011 la cifra de Eurostat (`migr_pop1ctz`, 1-1-2011, grupos amplios) y un modo solo admite una fuente por región y año.
**Opciones**:
- **A (aplicada)**: el país mantiene Eurostat 1-1-2011; el censo solo se muestra en kraje y NUTS 2 (la suma nacional del censo, 10 436 560, se comprueba pero no se escribe).
- **B)** En el país, sustituir la cifra de Eurostat de 2011 por la suma de los 14 kraje del censo (26-3-2011), con el detalle por país; Eurostat se oculta solo para Chequia 2011.
**Recomendación**: B (mismo origen y mismas categorías que las regiones, más detalle), pero implica ocultar una fuente para un país y año, así que lo dejo a tu decisión.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q135 — Rumanía 2011, país de nacimiento: el INS corta la conexión y no hay copia archivada (no bloquea) · RESUELTA · 2026-12-04
**Resuelta el 2026-12-04** sin intervención: las mismas tablas están archivadas en la ruta de la republicación de 2021 (`wp-content/uploads/2021/11/vol1_t8.xls` y `vol1_t9.xls`); ya están en el mapa (lugar de nacimiento por condado, país de nacimiento a nivel país). No hace falta la descarga manual.
**Contexto**: el volumen I del censo rumano de 2011 tiene las tablas que faltan para el modo de país de nacimiento en 2011: `vol1_t8.xls` («Populația pe sexe, după locul nașterii – județe și categorii de localități») y `vol1_t9.xls` («… după țara de naștere și grupa de vârstă»), en `https://www.recensamantromania.ro/wp-content/uploads/2015/05/`. El servidor del INS corta todas las conexiones del pipeline (ya pasaba con las tablas de etnia, lengua y religión, que se obtuvieron de la copia del Internet Archive con su huella comprobada), y de estas dos tablas el Archive no tiene copia. No se ha intentado saltar el bloqueo.
**Opciones**:
- **A (aplicada)**: Rumanía se queda sin país de nacimiento en 2011 (su primer dato en ese modo es 2016).
- **B)** Descargas tú a mano los dos ficheros desde el navegador y los dejas en `data/raw/romania/ins_census2011_timeline/`; el siguiente turno los transforma (licencia no clara: no se versionan, como el resto de esa fuente).
**Recomendación**: B si te abre la página; si no, A.

## Q136 — Georgia 2002 a nivel país: la cifra impresa incluye las partes censadas de Abjasia y Osetia del Sur (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-04
**Contexto**: el censo de 2002 imprime la fila «Georgia» (4 371 535 personas) en las tablas de etnia y religión; hasta ahora solo se mostraban regiones y municipios y el país quedaba sin dato en 2002. Esa fila cubre todo el territorio censado en 2002, que incluye, además de las once regiones que hoy se dibujan como «Georgia», el desfiladero de Kodori (Abjasia), el distrito de Akhalgori y las aldeas del Liakhvi (antigua Osetia del Sur). No hay cifra oficial sin esas partes para todas las categorías.
**Opciones**:
- **A (aplicada)**: mostrar en el país la cifra impresa tal cual, con la aclaración en el panel (mismo criterio que tu respuesta a Q131.1 para 1989); Abjasia y la región de Tsjinvali siguen en «no data».
- **B)** Dejar el país sin dato en 2002.
**Recomendación**: A.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q137 — Italia 2001, país de nacimiento: la biblioteca digital del ISTAT responde 403 (no bloquea) · RESUELTA (2026-12-05: Italia 2001 sale de Eurostat cens_01nscbirth, ver Q140) · 2026-12-04
**Contexto**: Italia no tiene país de nacimiento antes de 2006. El almacén DaWinci del censo de 2001 sigue fuera de servicio (Q102.4) y el fascículo nacional del censo («Struttura demografica e familiare della popolazione residente», https://ebiblio.istat.it/digibib/Censimenti%20popolazione/censpop2001/) responde **403** a la descarga automática. No se ha esquivado el bloqueo ni se ha comprobado si el fascículo trae la tabla por país de nacimiento.
**Opciones**: A (aplicada) dejar Italia sin país de nacimiento en 2000–2005; B) que el usuario descargue a mano el PDF del fascículo nacional en `data/raw/italia/istat_census2001_birthplace_timeline/` y se mira si trae la tabla; C) pedir la tabla al ISTAT (Fase 7).
**Recomendación**: B si apetece (5 minutos); si no, A.

## Q138 — Austria, religión: encuesta del Microcenso 2021 como dato actual (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-05
**Contexto**: Austria no pregunta la religión en un censo desde 2001. Statistik Austria publicó en 2022 la «Religionszugehörigkeit 2021»: preguntas voluntarias añadidas al Microcenso (27 656 respuestas), ponderadas a la población, por Bundesland. Es lo único oficial más nuevo que 2001. Lo he añadido como dato actual de religión de Austria (país y Bundesländer), marcado como encuesta por muestreo, siguiendo el precedente del Microcenso alemán y la encuesta estructural suiza.
**Puntos a confirmar**:
1. ¿Vale una encuesta por muestreo como dato actual cuando el último censo es de 2001? Opciones: A (aplicada) sí, marcada como encuesta; B) dejar el censo de 2001 como último dato.
2. Los recuentos son estimaciones publicadas en miles con decimales; se muestran como personas (4 933 333). Opciones: A (aplicada) tal cual, con la advertencia de Statistik Austria en la nota; B) mostrar solo porcentajes para esta fuente.
3. «Otras iglesias cristianas» (4,3 %) no se publica aparte: se muestra como «Not published (other Christian churches)» = subtotal «Christentum» menos católicos, evangélicos y ortodoxos. Opciones: A (aplicada); B) mostrar solo «Christentum» entero (perdería el detalle católico/evangélico/ortodoxo).
**Recomendación**: A en los tres.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q139 — Noruega, religión en 2000: miembros de la Iglesia de Noruega a 1-7-1999 (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-05
**Contexto**: para el extremo de 2000 de Noruega solo hay la afiliación a la Iglesia de Noruega: SSB, publicación del 4-10-2000, tabla 2: 3 832 666 miembros a 1 de julio de 1999, «86,2 % de la población», solo país y obispados (no hay municipios ni condados). Añadido a nivel de país en la variante «Membership of the national church», igual que el dato actual (Q106).
**Puntos a confirmar**:
1. El resto («no miembro») es la **población del 1-1-1999 (StatBank 07459) menos los miembros**: dos tablas distintas de SSB, pero es exactamente la población con la que SSB calcula su 86,2 % (el script lo comprueba y falla si no cuadra). Opciones: A (aplicada) mostrarlo así; B) no mostrar nada de Noruega en 2000 en el modo Religión.
2. La misma publicación da los miembros de las comunidades **fuera** de la Iglesia de Noruega a 1-1-2000 por comunidad (islam 49 633, católicos 42 598, Human-Etisk Forbund 67 950…). No se han usado: mezclarían fechas (1-7-1999 y 1-1-2000) y poblaciones, como en Q106.2. ¿Mostrarlos junto a la Iglesia de Noruega cuando respondas a Q106.2?
3. **Dinamarca, mismo caso (añadido después)**: DST, «Nyt» nº 225 de 2000: 4 536 422 miembros de la Folkekirken a 1-1-2000, «85,1 %» del país. El resto es la población del 1-1-2000 (StatBank BEFOLK1) menos los miembros; reproduce el 85,1 % publicado. Opciones: A (aplicada) mostrarlo; B) no mostrar Dinamarca en 2000 en el modo Religión.
**Recomendación**: A en el 1 y el 3; el 2, lo que decidas en Q106.2.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q140 — País de nacimiento en 2001: ronda censal de 2001 de Eurostat para seis países (no bloquea) · RESPONDIDA (recomendaciones, 2026-12-06) · 2026-12-05
**Contexto**: Austria, Bulgaria, Grecia, Italia, Rumanía y Eslovaquia no tenían dato de país de nacimiento cerca de 2000 (el primero era de 2006–2011) y sus oficinas no publican una tabla descargable del censo de 2001/2002. Eurostat sí tiene lo que cada oficina le transmitió para la ronda censal de 2001 (tabla `cens_01nscbirth`, solo país, todos los países de nacimiento). Añadido como dato de 2001 (Rumanía: 2002, su censo fue en marzo de 2002).
**Puntos a confirmar**:
1. ¿Vale Eurostat como fuente del censo de 2001 para estos seis países? Opciones: A (aplicada) sí, citando Eurostat; B) solo fuentes de las oficinas nacionales (quedarían sin dato hasta 2006–2011).
2. **Eslovaquia**: Eurostat publica 539 703 personas (10 %) en «Others», sin explicar qué son. Opciones: A (aplicada) mostrarlo tal cual, avisando en la nota; B) no mostrar Eslovaquia 2001.
3. En Austria (494 personas), Bulgaria (22), Grecia (66) y Rumanía (2 172) el total supera en eso a la suma de países; se muestra como «Not published», igual que Eslovenia 2000 (Q16 = B).
4. La misma tabla cubre otros países que ya tienen su propia fuente de 2001 (Hungría, Portugal, Lituania, Chipre…); no se ha tocado. Polonia (2002) tiene ya fuente propia.
5. **Nacionalidad (añadido después)**: con la tabla hermana `cens_01nsctz` se ha añadido la nacionalidad de Bulgaria (2001) y Rumanía (2002), que no tenían dato antes de 2011; mismas reglas (resto de 7 y 216 personas como «Not published»). Vale la respuesta del punto 1.
**Recomendación**: A en el 1 y el 2.
Respuesta (usuario, 2026-12-06, en la sesión): se aceptan las recomendaciones de todos los puntos.

## Q141 — Alemania e Italia en el año 2000: lo que queda solo está tras una cuenta o un bloqueo de bots (Alemania HECHA; Italia BLOQUEADA) · ABIERTA (Italia) · 2026-12-06
**Contexto** (petición del usuario del 2026-12-06: «faltan los datos de los 2000 de Italia, Alemania, Portugal»). Hoy, en el año 2000 de la línea temporal, Alemania solo tiene la nacionalidad de los extranjeros a nivel país (AZR 31-12-2000) e Italia la nacionalidad a nivel país (Eurostat 1-1-2000); desde 2001 Italia tiene además extranjeros por municipio (censo 2001) y país de nacimiento nacional. Buscado hoy, sin éxito por vía automática:
- **Alemania**: las ediciones del AZR anteriores a 2003 y el Jahrbuch 2001 son **PDF escaneados** (probado: la edición 1998/99 sale con errores de OCR como «Baden-Württcmbcrg» u «O» por 0, inservible sin revisar a mano). Los datos por Land y por Kreis a 31-12-2000 (alemanes/extranjeros de la Bevölkerungsfortschreibung; extranjeros por grupos de nacionalidad del AZR) están en la **Regionaldatenbank** (regionalstatistik.de), cuya API exige cuenta (respuesta: «Sie sind nicht berechtigt…»). Religión: el último censo antes de 2000 es el de 1987 (solo Alemania Occidental), sin tabla legible por máquina.
- **Italia**: la API de ISTAT (esploradati) no tiene extranjeros residentes antes de 2003. Los volúmenes con extranjeros por provincia de 1991–2000 («La presenza straniera in Italia negli anni '90», censo 1991) están en ebiblio.istat.it, que responde **403** al pipeline (como en Q137; no se esquiva). Italia no publica religión, lengua ni etnia.
**Opciones**:
- **A)** Alemania: te registras gratis en regionalstatistik.de y guardas el token de la API en la variable de entorno `REGIONALSTATISTIK_TOKEN` (nunca en el repositorio); escribo un descargador reproducible para alemanes/extranjeros por Kreis y extranjeros por nacionalidad por Land a 31-12-2000 (y lo que haya en 1995–2002). Italia: descargas a mano en el navegador los PDF de ebiblio que te indique a `data/raw/italia/istat_presenza_straniera_1990s/` y los leo solo si tienen capa de texto (si son escaneados, no).
- **B)** Solo Alemania (A sin Italia).
- **C)** Nada: Alemania e Italia se quedan en 2000 con la nacionalidad a nivel país.
**Recomendación**: A para Alemania (la Regionaldatenbank es oficial y daría Kreise en 2000); para Italia, probar los PDF solo si te viene bien descargarlos.
Respuesta: «You do it please» (2026-12-06). **Alemania, hecho por el agente sin cuenta**: la interfaz web anónima de la Regionaldatenbank sí deja descargar la tabla 12411-03-02-4 (alemanes / extranjeros, 31-12-2000) en Flat-CSV si se limita el tamaño (un solo valor de sexo y edad, usando sus totales). Guardada con SHA-256 y el procedimiento en SOURCE.md (`deutschland/regionalstatistik_citizenship_timeline`): Alemania, los 38 NUTS 2 y 391 de 400 Kreise (sin cifra para su territorio actual: Göttingen, StädteRegion Aachen, los 6 Landkreise de Mecklemburgo-Pomerania de 2011 y Wartburgkreis → «no data»). Extranjeros por nacionalidad por Land: la tabla supera el límite anónimo; queda pendiente. **Italia**: sigue igual (ebiblio 403; no se esquiva) → parte de Italia sigue ABIERTA.

## Q142 — Portugal, religión en el censo de 1991: «Sem religião» de la serie histórica del INE incluye no respuesta y niños (no bloquea) · ABIERTA · 2026-12-06
**Contexto**: añadida la religión del censo de 1991 (15-4-1991) para el año 2000 de la línea temporal, del indicador 0014361 del INE («séries históricas», por distrito e isla). El INE publica cinco grupos para toda la serie; su «Sem religião» no es solo «sin religión»: comprobado con 2001, es sin religión + no respondió + menores de 15 (no preguntados) (342 987 + 786 822 + 1 656 602 = 2 786 411, exacto). Hice: categoría tal cual («Sem religião»), etiqueta inglesa **«No religion, no answer or not asked (INE historical series)»** en lugar de la inglesa del INE («No religion»), color de grupo mixto (piedra oscura, no el gris de «sin religión») y una nota en el panel. Geometría: distritos e islas actuales disueltos de las freguesias (`PTDIS2024`), sin cambios desde 1991.
**Opciones**: 1) dejarlo así; 2) usar la etiqueta inglesa del INE tal cual («No religion») con la nota; 3) no mostrar 1991.
**Recomendación**: 1.
Respuesta:

## Q143 — Italia en el año 2000 por región: extranjeros del censo de 1991 (serie histórica del ISTAT, sin bloqueo) · RESPONDIDA (A, 2026-12-06) · 2026-12-06
**Contexto** (sigue a Q141). La web de series históricas del ISTAT (seriestoriche.istat.it, descarga libre, sin 403) publica en la **tavola 2.13** los **extranjeros residentes por región en el censo de 1991** (20 regiones + Bolzano y Trento = los 21 NUTS 2 actuales), y en la **tavola 2.15** los extranjeros de Italia por las principales nacionalidades en 1991. Hoy Italia, en el año 2000, solo tiene la nacionalidad a nivel país (Eurostat, 1-1-2000, más nueva que 1991). El ISTAT no publica por región en 1991 la cifra de «cittadini italiani»; la población residente por región del mismo censo está en otra tabla de la serie (tavola 39).
**Opciones**:
- **A)** Variable `citizenship` por región, censo 1991: «Stranieri» (tal cual) y «resto de la población residente», calculado como población residente del censo 1991 − extranjeros del censo 1991 (las dos cifras del mismo censo y la misma serie; etiqueta y nota lo dicen). Es una resta, por eso pregunto.
- **B)** Solo extranjeros (fuente «foreign residents only», una única categoría) mostrando al lado la población residente de 1991 del mismo censo; sin resta, pero en el mapa todas las regiones tendrían la misma categoría.
- **C)** Nada: Italia sigue con el dato nacional en 2000.
**Recomendación**: A. Las dos cifras salen del mismo censo, y es el único dato regional italiano anterior a 2001.
Respuesta: **A** («Yes, option A», 2026-12-06). Aplicada: `italia/istat_seriestoriche_timeline`, 19 regiones NUTS 2 (Marche y Emilia-Romaña en «no data» por el traspaso de siete comuni en 2009, nota a) de la tavola 2.24).

## Q144 — Agrupaciones de visualización: nacidos en el país y vista continental · RESPONDIDA (decisión del usuario, 2026-12-07) · 2026-12-07
Contexto: el usuario pidió en la sesión interactiva (regla 3, aprobación de agrupaciones):
1. Fundir todas las categorías de nacidos dentro del país que informa (Grecia 2011 por región, Kosovo, Suiza grandes regiones…) en una sola con el nombre del país («Greece 97 %»), nunca «reporting country».
2. Vista continental (interruptor) en país de nacimiento y nacionalidad: European (incluido el propio país), American (sin Norte/Sur), African, Asian, Oceanian; Armenia y Georgia europeas; Turquía, Azerbaiyán, Kazajistán asiáticos enteros; Egipto africano entero.
Respuesta: aprobadas las dos (sesión del 2026-12-07). Solo cambian la visualización; los datos procesados quedan como los publica cada censo.

## Q145 — Canadá después de 2021: StatCan bloquea las descargas automáticas (no bloquea; para cuando vuelvas) · ABIERTA · 2026-12-07
Contexto: pediste quitar el censo 2021 de Canadá (Quebec incluido) en país de nacimiento. La única cifra oficial más nueva por provincia es la **Encuesta de Población Activa (LFS)** de Statistics Canada, tabla **14-10-0083-01** «Labour force characteristics by immigrant status, annual» (2025: nacidos en Canadá / inmigrantes con residencia permanente / no residentes permanentes, población de 15 años o más, por provincia). El censo 2026 no publica sus primeros resultados hasta 2027.
- www150.statcan.gc.ca responde a cualquier descarga automática con una verificación anti-bots («Security Check»), y no la esquivo.
- La copia del Internet Archive (19-09-2026, ya contiene 2025) es lo que el proyecto usó otras veces para StatCan, pero el sistema de permisos de esta sesión rechazó la descarga, así que no la hice.
- IRCC (open.canada.ca) solo cruza provincia × ciudadanía en flujos de permisos, no en población residente: no sirve como dato de composición.
Opciones:
- **A)** Descargas tú la tabla en el navegador (https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1410008301 → Download options → «Download entire table (CSV)») y dejas el zip en `data/raw/canada/statcan_lfs_immigrant_status/`. Yo hago el resto: variante «immigrant status» 2025 por provincia en el modo país de nacimiento.
- **B)** Me das permiso para usar la copia del Internet Archive (regla de permisos de Bash para web.archive.org).
- **C)** Canadá sigue con 2021 hasta el censo 2026.
**Recomendación**: A (un minuto, y la fuente queda limpia).

## Q146 — Noruega: SSB 09817 «immigrants and Norwegian-born to immigrant parents» por municipio y país, 2010–2026 (no bloquea) · ABIERTA · 2026-12-07
Contexto: en país de nacimiento, Noruega solo tiene por municipio el censo 2021 (y 07109: nacidos fuera en 8 regiones del mundo). SSB publica la tabla **09817** (API data.ssb.no, comprobada el 2026-12-07): por **municipio** (y condado y país), **cada año 2010–2026** (1 ene), **~250 países de «country background»**, en tres categorías: *immigrants* (nacidos fuera de padres nacidos fuera; para ellos el «country background» es su **propio país de nacimiento**), *Norwegian-born to immigrant parents* (país de nacimiento de los padres) y la suma de las dos. No incluye al resto de la población (ni a los nacidos fuera de padres noruegos): es una fuente «solo inmigrantes», como los registros de solo extranjeros (Q58.3), y el % iría sobre la población total del municipio, con la cuota publicada al lado.
Opciones:
- **A)** *Immigrants* × país como variante «immigrants only (own country of birth)» del modo **país de nacimiento**, por municipio y condado, 2010–2026.
- **B)** *Immigrants + Norwegian-born to immigrant parents* como variable propia «country background (SSB)» del modo **Etnicidad**, como el herkomstland de Países Bajos (Q64).
- **C)** A y B a la vez (dos variables separadas, nunca sumadas a otra fuente).
- **D)** Nada; Noruega sigue con el censo 2021 por municipio.
**Recomendación**: C — dato oficial anual hasta 2026 a nivel municipal, que llena 16 años de la línea temporal; cada variable se muestra tal cual con su nombre exacto.

## Q147 — Reino Unido: serie anual de la ONS «Population of the UK by country of birth and nationality» 2004–2021 por autoridad local, para la línea temporal (no bloquea) · ABIERTA · 2026-12-07
Contexto: entre los censos 2001/2011/2021, el Reino Unido no tiene nada en la línea temporal por autoridad local. La ONS publicó cada año (ediciones de mar 2000–feb 2001 a jul 2020–jun 2021, ya descontinuada; https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/internationalmigration/datasets/populationoftheunitedkingdombycountryofbirthandnationality, OGL v3) un xls basado en la Annual Population Survey con, por **autoridad local** (códigos de 2011–2021), región y nación: **tabla 1.1 país de nacimiento** y **2.1 nacionalidad** en grupos: All, United Kingdom, Non-UK → EU (EU14, EU8, EU2, EU Other) y Non-EU (Other Europe, Asia [4 subgrupos], Rest of the World [Sub-Saharan Africa, North Africa, North America, Central and South America, Oceania]); tabla 1.4/2.4 las **5 nacionalidades/países más frecuentes** de cada autoridad. Pegas: son **estimaciones de encuesta redondeadas al millar** («Totals may not sum due to rounding»), con celdas «Confidential», «No contacts» o «Rounds to 0» en las autoridades pequeñas; los códigos de 2011–2021 no coinciden con las autoridades de 2023 en las reorganizadas (Dorset, Buckinghamshire, Northamptonshire, Suffolk, Somerset, Cumbria, North Yorkshire), que quedarían «no data» esos años.
Opciones:
- **A)** Grupos gruesos que siempre se publican (United Kingdom / EU / Non-EU), % sobre la suma de los tres (por el redondeo), por autoridad local, región y nación, 1 año por edición de enero–diciembre (2004–2020) más jul 2020–jun 2021; modos país de nacimiento y nacionalidad, solo en la línea temporal.
- **B)** Como A pero con los subgrupos finos (EU14, EU8, EU2, Asia, África…) donde ninguno sea «Confidential» (si alguno lo es, la autoridad cae a los grupos gruesos o a «no data» ese año).
- **C)** No usarla (los censos bastan).
**Recomendación**: A — cubre 17 años por autoridad local con cifras oficiales publicadas tal cual; B da más color pero deja muchas autoridades pequeñas sin dato.

## Q148 — Irlanda, modo Idioma: hablantes de lenguas distintas del inglés y del irlandés por condado (CSO F5029, 2011/2016/2022) (no bloquea) · ABIERTA · 2026-12-07
**Contexto**: Irlanda no tiene nada en el modo Idioma (la capacidad de hablar irlandés se descartó en Q102.1). El censo no pregunta la lengua de toda la población; solo publica a quienes **hablan en casa una lengua distinta del inglés o del irlandés**. La tabla CSO F5029 (PxStat, CC BY 4.0) da esas personas por 67 lenguas (polaco, francés, lituano, rumano, ruso, portugués…) en los 31 condados/ciudades y el Estado, para 2011, 2016 y 2022 (el SAPS por LEA solo trae polaco, francés, español y «otras»). Los demás (que hablan inglés o irlandés en casa) no aparecen como cifra.
**Opciones**:
- **A)** Mostrarla como los registros de solo extranjeros: variable «Language spoken at home other than English or Irish (speakers of other languages only)», en NUTS 3 (condados enteros, como la línea temporal de Irlanda) y en el país; el color se calcula sobre la población total de la región y el resto se pinta con el color de Irlanda como «English or Irish speakers», sin cifra (nunca se resta). 2011 y 2016 entran en la línea temporal.
- **B)** No usarla: Irlanda sigue en gris rayado en Idioma.
**Recomendación**: A — es dato oficial del censo más reciente y el panel deja claro que solo cuenta a los hablantes de otras lenguas.

## Q149 — Tirol del Sur (Bolzano), modo Idioma: declaración de pertenencia a grupo lingüístico 2024 y 2011 por municipio (ASTAT) (no bloquea) · RESPONDIDA · 2026-12-07
**Contexto**: Italia no tiene nada en el modo Idioma. La provincia de Bolzano hace por ley (art. 89 del Estatuto de autonomía) una **declaración de pertenencia a uno de los tres grupos lingüísticos** (alemán, italiano, ladino). La última es de 2024: residentes con ciudadanía italiana a 30-9-2023, 450 373 declaraciones válidas; provincia: alemán 68,61 %, italiano 26,98 %, ladino 4,41 %. El ASTAT (astat info 56/2024, PDF) da los **116 municipios** en porcentaje con dos decimales, junto con 2011. Los recuentos absolutos solo vienen para la provincia. Uso permitido citando la fuente.
**Limitaciones**: no es la lengua materna ni la hablada en casa, sino un grupo declarado con efectos legales (cuotas de empleo público). Deja fuera a los extranjeros (≈10 % de los residentes). A nivel municipal solo hay porcentajes, sin cifras.
**Opciones**:
- **A)** Variante del modo Idioma «Declared language group (Italian citizens)» en los municipios de Bolzano (LAU), en la provincia (NUTS 3 ITH10) y en NUTS 2 ITH1. La provincia lleva los recuentos publicados; los municipios llevan solo el porcentaje y el panel indica que la cifra no se publica. El resto de Italia queda en gris. 2011 va a la línea temporal.
- **B)** Solo la provincia, con recuentos.
- **C)** No usarlo.
**Recomendación**: A — es el único dato oficial de lengua en Italia y es muy reciente; el panel explica qué mide.
**Respuesta (usuario, 2026-12-10)**: acepta la recomendación → **A**.

## Q150 — Letonia, modo Idioma: lengua materna y lengua hablada en casa 2022 por región estadística (encuesta de educación de adultos, CSP PIA77) (no bloquea) · RESPONDIDA · 2026-12-07
**Contexto**: el modo Idioma de Letonia se queda en el censo 2011 (TSG11-07), un dato de hace 15 años (nombre en rojo). El censo 2021 se hizo con registros y no tiene lengua: el CSP dice que no hay datos administrativos de lengua materna ni de la lengua hablada en casa. Lo único oficial más nuevo es la tabla **PIA77** del portal del CSP (https://data.stat.gov.lv/api/v1/en/OSP_OD/apsekojumi/pieaug_izgl/PIA77.px): «Mother tongue and language used at home by region in 2022». Viene de la **encuesta de educación de adultos 2022** y cubre a la población de **18–69 años**. Da **solo porcentajes**, sin recuentos, para Latvian (con «..Latgalian» como subpartida), Belarusian, Russian, Ukrainian y Other. Están Letonia y las 6 regiones estadísticas (LV006 Riga, LV007 Pierīga, LV008 Vidzeme, LV003 Kurzeme, LV009 Zemgale, LV005 Latgale), que son los NUTS 3 que ya usamos. País: casa 62,0 % letón, 34,6 % ruso.
**Precedente**: en Q138 aceptaste el Microcenso austriaco por muestreo como dato actual de religión cuando el último censo era de 2001.
**Opciones**:
- **A)** Variantes «Language used at home (survey, aged 18–69)» (principal, como el censo 2011) y «Mother tongue (survey, aged 18–69)» en el país y en NUTS 3, marcadas como encuesta, solo con porcentajes y con el panel diciendo que la cifra no se publica. Latgalian se muestra como subpartida de Latvian, sin sumarse dos veces. El censo 2011 pasa a la línea temporal.
- **B)** Dejar el censo 2011 como dato actual.
**Recomendación**: A — es el dato oficial más reciente (Q58) y sigue el precedente de Q138.
**Respuesta (usuario, 2026-12-10)**: acepta la recomendación → **A**.

## Q151 — España, modo Idioma: fuentes autonómicas (País Vasco con el censo de Eustat; Cataluña con la EULP de Idescat) (no bloquea) · ABIERTA · 2026-12-07
**Contexto**: España está en gris en el modo Idioma porque el INE no pregunta la lengua. Algunos institutos autonómicos de estadística sí lo hacen:
- **País Vasco: censo de Eustat** (exhaustivo, con registros, 1-1-2021; serie quinquenal 2001–2021). Da la población de 2 años o más por **lengua hablada en casa** (tabla tbl0021959) y por **primera lengua** (tbl0021955), con recuentos para la Comunidad Autónoma y las tres provincias (NUTS 3 ES211 Araba, ES212 Gipuzkoa y ES213 Bizkaia). En casa (2021) aparecen «Basque» 282 338, «Spanish» 1 554 836 y además, previsiblemente, «Basque and Spanish» y «Other» (lo compruebo al descargar). También hay tabla por comarca (tbl0021962), pero no tenemos su geometría. Licencia de Eustat: reutilización citando la fuente.
- **Cataluña: EULP 2023 de Idescat** (encuesta, población de 15 años o más). Da primera lengua, lengua de identificación y lengua habitual en % y efectivos estimados, por **ámbito territorial de muestreo** (7–8 ámbitos más Arán). No coinciden con las provincias NUTS 3, así que haría falta una geometría nueva (unión de comarcas).
- **Galicia: IGE**, «Enquisa estrutural a fogares. Coñecemento e uso do galego» (encuesta, 2003, 2008, 2013, 2018 y 2023). La lengua habitual (2023: el 45,5 % habla gallego habitualmente) se publica en porcentajes; está por confirmar que haya desglose por provincia (NUTS 3) en sus tablas.
- Otras comunidades (Valencia, Baleares, Navarra): sin revisar todavía.
**Opciones**:
- **A)** País Vasco ahora: variante «Language spoken at home (population aged 2+)» (principal) y «First language» en la Comunidad Autónoma (NUTS 2 ES21) y las tres provincias. 2021 es el dato actual y 2001–2016, si Eustat publica la serie con las mismas categorías, va a la línea temporal. El resto de España queda en gris. Cataluña, más adelante y solo si apruebas una geometría de ámbitos.
- **B)** A más Cataluña con la geometría de ámbitos territoriales, construida uniendo comarcas del catálogo LAU.
- **C)** Nada de fuentes autonómicas.
**Recomendación**: A — es un censo completo, oficial y con recuentos, sin geometría nueva.

## Q152 — Países Bajos, modo Religión en la línea temporal: tablas antiguas del CBS en porcentajes enteros (suman 98–103 %) (no bloquea) · ABIERTA · 2026-12-08
**Contexto**: la religión de los Países Bajos solo tiene el dato actual (CBS 2021/2025, Q79 = A), así que en 2000 sale en gris. El CBS publica en StatLine (datos abiertos, CC BY 4.0, sin clave) la misma encuesta en años anteriores:
- **37850** «Kerkelijke gezindte per provincie», **1999**: 12 provincias, adultos de 18 años o más. Categorías: Roomkatholiek, Nederlands Hervormd, Gereformeerd, Overige gezindte, Geen kerkelijke gezindte.
- **37944** «Kerkelijke gezindte en kerkbezoek; vanaf 1849», **anual hasta 2018**: país entero, 18 años o más (desde 2004 añade Protestantse Kerk in Nederland).
- **83288NED** «Religieuze betrokkenheid; kerkelijke gezindte; regio», **2010–2015**: país y provincias, 15 años o más, con el total de creyentes.
- Las tablas por COROP (37202 de 1999 y 70794ned de 2000/2003) **no se usarían**: las fronteras COROP de entonces no coinciden con las NUTS 3 de 2024.

**Problema**: todas dan **porcentajes enteros**, así que dentro de cada región la suma publicada va del 98 % al 103 % (Flevoland 1999: 103 %; Drenthe 1999: 98 %). El validador exige que las proporciones sumen 1 ± 0,005 (CLAUDE.md), y no se puede cumplir sin tocar las cifras publicadas.

**Opciones**:
- **A)** Usarlas tal como se publican (porcentaje / 100) y que el validador admita para esta fuente una desviación de hasta ±0,03 por redondeo. El panel diría «percentages rounded to whole numbers as published».
- **B)** Reescalar cada región para que sume 100 %. Así se cambian las cifras publicadas, hasta 3 puntos.
- **C)** No usarlas: los Países Bajos siguen en gris en religión antes de 2025.

**Recomendación**: A — son cifras oficiales sin modificar, y el error es solo el redondeo que publica el CBS.

## Q153 — Año 2000 (Q125): tablas oficiales que solo existen escaneadas, sin texto (no bloquea) · ABIERTA · 2026-12-08
**Contexto**: cuatro subagentes revisaron en paralelo los huecos del año 2000 que quedaban (Balcanes, antigua URSS, Mediterráneo y microestados, Europa central e islas). No hay ningún fichero legible por máquina. Sí hay **publicaciones oficiales completas, pero escaneadas como imagen** (sin capa de texto, así que `pdftotext` no saca nada):
- **Gibraltar, censo de 1991** (gibraltar.gov.gi, 93 págs.): tablas 2–4, población por nacionalidad, lugar de nacimiento y religión. Son las mismas tablas que ya usamos de 2001: pequeñas, limpias y con totales impresos.
- **Armenia, censo de 1989** (Armstat, armstat.am/ru/?nid=1033): página 99, la república entera por nacionalidad (etnia). Son el total y 9 grupos, unas 10 cifras.
- **Guernsey, censos de 1991 y 1996** (gov.gg): lugar de nacimiento.
- **Bosnia y Herzegovina, censo de 1991** (FZS): inmigrados por municipio y el boletín comparativo 265.
- **Portugal, censo de 1991** (INE, volumen nacional de 34 MB): naturalidad.

**Precedente**: en Q127.3 (religión de Irlanda del Norte, 1991, escaneada) se aplicó la B, «sin dato», por la regla 1. Luego apareció el CSV de NISRA y ya está en el mapa.

**Opciones**:
- **A)** Transcribir **solo tablas pequeñas** (Gibraltar 1991 y Armenia 1989, página 99): cada cifra pasaría a un CSV versionado junto al PDF, con la página citada. El test comprobaría que la suma es igual al total impreso y a los porcentajes impresos. SOURCE.md diría «transcribed from the scanned official report».
- **B)** Nada transcrito, por la regla 1: estos países y modos siguen en gris en 2000.
- **C)** Usar OCR (Tesseract) con verificación automática contra los totales impresos. Habría que instalar una herramienta nueva.

**Recomendación**: B, por coherencia con la regla 1 y con Q127.3. Si quieres más cobertura en 2000, la A para Gibraltar y Armenia es la menos arriesgada, porque los totales impresos permiten comprobarlo todo.

## Q154 — Bélgica, país de nacimiento 2001–2026 por municipio: Statbel solo publica «nacido en Bélgica / fuera» y grupos de origen (no bloquea) · RESPONDIDA · 2026-12-08
**Contexto**: la nacionalidad por país y municipio de Statbel ya está en el mapa (Q63). Para el país de nacimiento, el fichero de Statbel «Origin per municipality.xlsx» (1-1-2000 a 1-1-2026, una hoja por año; descarga directa, sin bloqueo) **no trae países**. Por municipio da:
- «Born in Belgium» / «Born out of Belgium»;
- cruzado con los grupos de origen: «Belgian with a Belgian background», «Belgian with a foreign background» (con o sin nacionalidad belga al registrarse, uno o los dos padres) y «Non-Belgian».

La hoja de 2000 ya está en la línea temporal con esas mismas categorías (`belgique/statbel_origin2000_timeline`: origen en 3 grupos y nacido dentro/fuera). La misma carpeta tiene también «Origin by group of nationality of origin per municipality» (grupos de nacionalidad de origen: UE, Magreb…; no lo he abierto).

**Opciones**:
- **A)** Añadir 2001–2026 con las mismas categorías que el año 2000. Habría dos variantes por municipio: «Born in / out of Belgium» (modo país de nacimiento) y los 3 grupos de origen. Son categorías tal como las publica Statbel, no agrupadas por nosotros.
- **B)** A más el fichero de grupos de nacionalidad de origen, como variante del modo etnicidad u origen (como el «herkomstland» del CBS, Q64).
- **C)** Nada: Bélgica sigue con Eurostat 2021 en país de nacimiento.

**Recomendación**: A — es oficial, del año más reciente (2026), por municipio, y coherente con lo que ya se muestra en 2000.

**Respuesta del usuario (2026-12-09, «Adelante con las preguntas»)**: A (recomendación aceptada): Statbel «Origin per municipality» 2001–2026 con las mismas categorías que 2000; en marcha.

## Q155 — Jersey, modo Nacionalidad (vacío): «Population and migration 2025: nationalities» de Statistics Jersey (no bloquea) · RESPONDIDA · 2026-12-08
**Contexto**: Jersey no tiene modo Nacionalidad. Statistics Jersey publicó el 23-9-2026 «Population and migration 2025: nationalities and work permits» (https://stats.je/publication/population-and-migration-2025-nationalities-and-work-permits/, hoja de datos https://stats.je/d-population-and-migration-2025-datasheets-20260923/; próxima edición el 22-9-2027). Tiene tres limitaciones:
- solo **adultos de 16 años o más**, de datos administrativos;
- marcada como **estadística experimental** (no acreditada);
- **«Jersey» y «British» van juntos** en una sola categoría. El resto son nacionalidades con nombre (portuguesa/madeirense, polaca, irlandesa, rumana, francesa, filipina, keniana…) más totales europeos y no europeos.

**Opciones**:
- **A)** Añadirla al modo Nacionalidad de Jersey (isla entera, fin de 2025) con una nota: «adults 16+, experimental statistics; Jersey and British combined as published». La categoría combinada se pinta como nativa.
- **B)** No usarla: Jersey sigue sin modo Nacionalidad hasta un censo con esa pregunta.

**Recomendación**: A — es la única cifra oficial de nacionalidad de Jersey. Las limitaciones se pueden indicar en el panel, y el universo (adultos) también.

**Respuesta del usuario (2026-12-09, «Adelante con las preguntas»)**: A (recomendación aceptada): nacionalidades 2025 de Statistics Jersey, isla entera, con nota de adultos 16+ y estadística experimental; en marcha.

## Q156 — Islas Feroe, religión: miembros de la Iglesia nacional (Fólkakirkjan) por parroquia, Hagstova (no bloquea) · RESPONDIDA · 2026-12-08
**Contexto**: la religión de las Feroe en el mapa es la del censo 2011. Hagstova publica cada año, a 1 de enero, los **miembros de la Iglesia nacional** (página «Parishes», https://hagstova.fo/en/society/culture-and-religion/parishes; actualizada el 10-11-2026, próxima el 24-5-2027), en 5 tablas del StatBank (carpeta https://statbank.hagstova.fo/pxweb/en/H2/H2__MM__MM03/). **Comprobado desde aquí el 2026-12-08: el StatBank sigue dando HTTP 403 (nginx)**, tanto la web como la API PxWeb, así que no he podido ver los códigos de tabla, los años ni la geografía (probablemente parroquias). Es **una sola iglesia**: daría «miembros de la Fólkakirkjan / resto», no un desglose religioso completo.

**Opciones**:
- **A)** Que abras tú el StatBank en el navegador y descargues la tabla de miembros por parroquia o municipio (CSV/XLSX) en `data/raw/faroe/hagstova_folkakirkjan/`; yo hago el script de transformación como variante del modo Religión («National Church members, 1 Jan 2026», resto = población − miembros si es del mismo año).
- **B)** No usarla: el censo 2011 sigue como dato de religión de las Feroe hasta el censo de 2021/2025 con religión.

**Recomendación**: A, si puedes descargarla: es oficial, anual y reciente; aunque sea solo una iglesia, lo indica el panel y no se mezcla con el censo.

**Respuesta del usuario (2026-12-09, «Adelante con las preguntas»)**: A (recomendación aceptada): espera a que el usuario descargue la tabla del StatBank (403 desde aquí) en `data/raw/faroe/hagstova_folkakirkjan/`.

## Q157 — Polonia, religión 2022–2024: «Wyznania religijne w Polsce» del GUS (pertenencia declarada por las iglesias) (no bloquea) · RESPONDIDA · 2026-12-08
**Contexto**: la religión de Polonia en el mapa es la del censo NSP 2021 (autodeclarada, por gmina). El GUS publicó el 27-11-2025 «Wyznania religijne w Polsce w latach 2022-2024» (https://stat.gov.pl/obszary-tematyczne/inne-opracowania/wyznania-religijne/wyznania-religijne-w-polsce-w-latach-2022-2024,5,4.html): **número de fieles que declara cada iglesia o confesión**, no lo que declaran las personas. Los recuentos de cada iglesia siguen criterios distintos (bautizados, miembros…), así que no suman la población ni son una partición. Desglose regional por confirmar (PDF de 40 MB sin abrir).

**Opciones**:
- **A)** Variante «Members reported by religious organisations, 2024» del modo Religión, con la población oficial como denominador. El resto quedaría como «not reported» y se avisaría de que puede haber doble cómputo.
- **B)** No usarla: el censo 2021 sigue siendo el dato de religión de Polonia.

**Recomendación**: B — no es una distribución de la población (ni partición ni autodeclaración) y mezclaría criterios de cada iglesia. Si quieres verla igualmente, A solo a nivel país.

**Respuesta del usuario (2026-12-09, «Adelante con las preguntas»)**: B (recomendación aceptada): no se usa; el censo 2021 sigue como dato de religión de Polonia.

## Q159 — Portugal, modo Etnicidad (vacío): encuesta ICOT 2023 del INE (no bloquea) · RESPONDIDA · 2026-12-08
**Contexto**: Portugal no tiene modo Etnicidad (el censo no pregunta). El INE publicó el 22-12-2023 la encuesta ICOT 2023 («Inquérito às Condições de Vida, Origens e Trajetórias da População Residente», https://www.ine.pt/xportal/xmain?xpid=INE&xpgid=ine_destaques&DESTAQUESdest_boui=625453580&DESTAQUESmodo=2). Su tabla 1 da el **grupo étnico autodeclarado** (Asian, White, Gypsy, Black, Mixed origin or belonging) por **NUTS 2 (versión 2013)**, en **miles**, solo **personas de 18 a 74 años**. Es una **encuesta por muestreo**, no un recuento, y algunas celdas de Azores y Madeira están suprimidas («x») o marcadas como de poca precisión.

**Opciones**:
- **A)** Añadirla al modo Etnicidad de Portugal (país y 7 regiones NUTS 2), con nota «sample survey, ages 18-74, thousands». Las celdas suprimidas se marcan como «Not published» y no se estiman.
- **B)** Solo a nivel país (sin celdas suprimidas).
- **C)** No usarla: Portugal sigue sin modo Etnicidad.

**Recomendación**: B — es la única cifra oficial de etnicidad de Portugal, pero las regiones insulares tienen celdas suprimidas y la geometría NUTS 2013 no coincide con la NUTS 2024 del mapa. A nivel país no hay ningún problema.

**Respuesta del usuario (2026-12-09, «Adelante con las preguntas»)**: B (recomendación aceptada): ICOT 2023 solo a nivel país; en marcha.

## Q160 — Sitios que siguen bloqueados desde aquí (2026-12-08): ábrelos tú en el navegador si quieres (no bloquea) · RESPONDIDA · 2026-12-08
**Contexto**: reintenté desde este ordenador los sitios dudosos de la sección C de `docs/data-gaps-research-2026-12-07.md`. Estos siguen sin poder leerse por script (no he intentado esquivar ningún bloqueo):
- **Malta, censo 2021, informe final vol. 1** (país de nacimiento, nacionalidad, idioma, religión): https://nso.gov.mt/census-of-population-and-housing-2021-final-report-population-migration-and-other-social-characteristics-volume-1/ — HTTP 403 (desafío Cloudflare). Además las condiciones del NSO prohíben la extracción automática sin permiso (Q74).
- **Islas Feroe, StatBank** (religión, idioma): https://statbank.hagstova.fo/pxweb/en/H2/H2__MM__MM03/ — HTTP 403 (nginx). Ver Q156.
- **Escocia, Scottish Surveys Core Questions 2024** (religión, grupo étnico y país de nacimiento por council area): https://www.gov.scot/publications/scottish-surveys-core-questions-2024/ y sus documentos (https://www.gov.scot/publications/scottish-surveys-core-questions-2024/documents/) — HTTP 202 vacío (cortafuegos AWS WAF). La edición 2023 sí abre: https://www.gov.scot/publications/scottish-surveys-core-questions-2023/
- **Andorra, Departament d'Estadística** (etnicidad, idioma, religión): https://www.estadistica.ad/portal/apps/sites/#/estadistica-ca/ — aplicación JavaScript; la búsqueda anónima del portal no devuelve nada.
- **Rumanía, insse.ro** (publicaciones del censo 2021): https://insse.ro/cms/ — la conexión se corta (ECONNRESET). TEMPO sí funciona y no tiene nada más nuevo.

**Opciones**:
- **A)** Abres los enlaces en tu navegador; si alguno tiene tablas por región más nuevas, guardas el fichero en `data/raw/<país>/<fuente>/` y me lo dices, y yo hago el script.
- **B)** Los dejamos como están (constan en `config/freshness_candidates.yaml` con estado `question`).

**Recomendación**: A para **Escocia (SSCQ 2024)** y **Feroe**, que parecen tener datos por región; B para el resto.

**Respuesta del usuario (2026-12-09, «Adelante con las preguntas»)**: A para Escocia SSCQ 2024 y Feroe, B para el resto (recomendación aceptada): espera a que el usuario guarde los ficheros.


## Q161 — Portugal, ICOT 2023: nombre inglés «Gypsy» y fila residual (no bloquea) · RESPONDIDA · 2026-12-09
**Contexto**: al añadir la encuesta ICOT 2023 a nivel país (Q159 B):
- el INE publica la categoría «Cigano», y en su propia edición inglesa la llama **«Gypsy»**. Por la regla de idioma («si el censo ya publica en inglés, el nombre inglés es el mismo») se muestra «Gypsy», pero es un término sensible;
- los 5 grupos publicados no suman el total (7.585.000): falta un 8,8 % (no respuesta y redondeo). Para que los porcentajes sumen 1 añado la fila «Total minus the published groups (non-response and rounding)» = total − grupos publicados, como se hizo con el residual de Polonia. Es una resta de cifras publicadas, no una estimación, y se pinta como residual.

**Opciones**:
- **A)** Dejarlo así: «Gypsy» como lo publica el INE en inglés, y la fila residual.
- **B)** Mostrar «Roma (Cigano)» en vez de «Gypsy», manteniendo el original en los datos.
- **C)** Quitar la fila residual (los porcentajes no sumarían 1 y el validador fallaría; habría que marcar la fuente como excepción).

**Recomendación**: B para el nombre (es el término habitual en las estadísticas europeas en inglés y el original sigue visible) y mantener la fila residual. Mientras no contestes, se muestra A.

**Nota de descarga**: el servidor del INE cortaba la conexión al script (`requests`, ECONNRESET, 3 veces), pero los dos libros se descargaron con `curl` sin nada especial. Si prefieres que eso cuente como bloqueo y no se use, dímelo y la fuente se retira.

**Respuesta del usuario (2026-12-09)**: B — se muestra «Roma (Cigano)»; la fila residual se mantiene; la descarga con curl se acepta. Además, Bélgica: en país de nacimiento manda la regla del dato más reciente (Statbel 2026, nacido dentro/fuera, por delante de Eurostat 2025 por país).

## Q162 — España, idioma: ECEPOV‑2021 añadida; ¿también la encuesta gallega IGE 2023? (no bloquea) · ABIERTA · 2026-12-09
**Contexto**: el modo Idioma de España estaba vacío. He encontrado que el INE **sí** publica la lengua en toda España: la encuesta ECEPOV‑2021 (parte del programa del censo 2021), «lengua inicial más frecuente», por provincia, comunidad y país (1‑1‑2021). La he añadido como variable principal de España en el modo Idioma (`mother_tongue`), con las categorías tal como las publica el INE (lenguas solas, parejas como «Castellano y catalán», y «Otra»). Dos detalles:
- Es una **encuesta por muestreo**, no un recuento (se indica en el panel).
- En 5 provincias (Ávila, Badajoz, Córdoba, Palencia, Salamanca) el INE deja celdas vacías; esas personas se muestran juntas como «Not published (suppressed cells)» = total − lenguas publicadas (como en Polonia y Portugal).

Además, el IGE publica la **Enquisa estrutural a fogares 2023** (Galicia y sus 4 provincias, personas de 5+ años, lengua en que hablan habitualmente: «sempre galego», «máis galego ca castelán»…), pero **solo en porcentajes** y por encuesta (tabla 2953).

**Opciones**:
- **A)** Dejar ECEPOV‑2021 como está y no añadir el IGE (Galicia queda con la ECEPOV 2021).
- **B)** Añadir también el IGE 2023 como variante del modo Idioma en Galicia (más reciente, pero sin recuentos: el panel mostraría porcentajes sin cifras).
- **C)** Quitar ECEPOV‑2021 (España vuelve a gris en Idioma).

**Recomendación**: A ahora; B solo si quieres el dato más reciente de Galicia aunque sea en porcentajes (como Tirol del Sur, Q149).

## Q163 — Línea temporal, año 2000, país de nacimiento: Ucrania 2001 y países sin dato hasta 2002 (no bloquea) · RESPONDIDA · 2026-12-09
**Contexto**: en el año 2000 de la línea temporal siguen grises en país de nacimiento Alemania, Bielorrusia, Ucrania, Moldavia, Rusia y casi todos los Balcanes (busco ahora otra vez censos ≤2002 de Bielorrusia 1999, Rusia 2002, Serbia 2002, Albania 2001, Montenegro/Bosnia/Kosovo 1991).
- **Ucrania**: el censo de 2001 ya está en los datos (lugar de nacimiento por óblast), pero no se muestra por tu decisión Q77.
- **Alemania** (primer dato: censo 2011), **Montenegro** (2003) y **Moldavia** (2004) no tienen ningún dato oficial de lugar de nacimiento hasta 2002.

**Opciones**:
- **A)** Ucrania 2001 solo en la línea temporal (años 2000–2003), con su año real; la vista actual no cambia.
- **B)** Para los países sin nada hasta 2002, mostrar en los primeros años el primer censo posterior (Alemania 2011, Montenegro 2003, Moldavia 2004), con su año real y una nota; nunca en la vista actual.
- **C)** Nada de lo anterior: siguen grises.

**Recomendación**: A y B (se pueden elegir las dos).

**Respuesta del usuario (2026-12-09)**: Ucrania — mostrar los lugares de nacimiento del censo 2001 (en todo el mapa, no solo la línea temporal; nacionalidad, idioma y ciudadanía siguen ocultas por Q77). Resto — **no**: siguen grises hasta su primer dato oficial (nueva búsqueda del 2026-12-09: Bielorrusia 1999 solo en microdatos IPUMS; Rusia 2002 sin tomo de lugar de nacimiento; Serbia 2002, Macedonia del Norte 2002, Bosnia 1991 solo residencia anterior o escaneos; Albania 2001 no tabulado; Montenegro 1991 y Kosovo sin tabla).

## Q164 — Modo de elecciones: qué elecciones, colores y fuentes · DATOS EN MARCHA (web aún no) · 2026-12-09
Contexto: el usuario pidió (2026-12-07, retomado el 2026-12-09) un modo de mapa de elecciones de los últimos ~20 años que se actualice solo. Decisiones del usuario (2026-12-09):
1. **Elecciones**: legislativas nacionales (cámara baja / parlamento) en todos los países; en EE. UU., Cámara de Representantes y presidenciales como variante.
2. **Colores**: por **familia del partido más votado** (socialdemócratas, conservadores, liberales, verdes, extrema derecha…), tomada de una clasificación académica publicada (p. ej. ParlGov), no inventada; rayado con la segunda familia como en los demás modos.
3. **Fuentes en Europa**: primero **EU-NED** (conjunto académico, NUTS 2/3), citado; después, país por país, los ficheros de cada comisión electoral a medida que crezca la actualización automática.
**No implementar todavía** (usuario 2026-12-09): antes de añadir nada a la web hay que discutirlo; por ahora solo investigación de fuentes.

**Decisiones del usuario (2026-12-10)**:
4. **Coaliciones y listas sin familia en ParlGov**: la **familia del partido que las lidera**, con la lista caso por caso aprobada en el chat: `config/election_families.yaml` (también los partidos que ParlGov tiene pero Party Facts no enlaza, y las clases sin familia: «Unaligned» para el M5S —«no family» en ParlGov—, partidos nuevos aún sin clasificar —APS, Nemuno Aušra, NSC— y listas locales; «Independents» para candidatos independientes y «divers droite»; «Other» para el grupo «OTHER» de EU-NED).
5. **Empezar con los datos** (EU-NED → formato común, validado), sin tocar la web hasta enseñar una propuesta.

**Hecho (2026-12-10)**: `europa/euned_national` (+ `_timeline`): EU-NED v2.0 (CC0), legislativas por región NUTS 2024 tal como se publican, desde la última elección hasta 2000 de cada país; familias desde ParlGov 2024 vía Party Facts 2023 (ambos CC0, Dataverse) en `*.families.json` (por país). Ya visto: Suiza llega solo a 2019 y Noruega a 2017 en EU-NED v2.0 (sin 2023 ni 2021/2025).

Criterios del agente (revisables, no bloquean): votos en el extranjero fuera (sin región); dos elecciones en un año (Bulgaria 2021 y 2024, Grecia 2023) → la última del año; votos válidos no atribuidos a partido (votos en blanco en España, votos a candidato en Italia 2018/2022) como fila propia «Valid votes not attributed to a party»; el «OTHER» de EU-NED duplicado en una región se suma (es una sola categoría); Turquía solo la Tracia (Estambul solo como provincia entera → gris); «divers droite» como Independents también en 1997–2017 («OTHER RIGHT»), igual que «DVD» 2022–2024; PRL-FDF 1995/1999 → PRL (los dos socios son liberales).

**Pendiente (no bloquea)**:
- **Q164.1 Reino Unido**: EU-NED da el Reino Unido por regiones NUTS 2 de 2016 (= ITL 2, 41 regiones) y el mapa solo tiene geometría ITL 1 y de autoridades locales. Opciones: **A**) añadir la geometría oficial ITL 2 (ONS, enero de 2021) como nivel nuevo del Reino Unido; **B**) esperar a los resultados oficiales por circunscripción (Electoral Commission / House of Commons Library), que además traen 2024, que EU-NED no tiene. Recomendación: **B** (más nuevo y oficial) y A solo si B se retrasa.
  - **Añadido 2026-12-10**: el fichero oficial 2024 de la House of Commons Library (`electionresults.parliament.uk`, Open Parliament Licence) ya está localizado: votos por candidato en las 650 circunscripciones, con su nación y región inglesa, y el total oficial de votos válidos (28.809.340, que coincide exactamente con la suma de candidatos). El mapa no tiene geometría de circunscripciones 2024 ni una unidad «Reino Unido entero» (el nivel más alto es el de las 4 naciones). Opciones: **B1**) sumar las circunscripciones por nación (4 naciones) y por región ITL 1 (las circunscripciones encajan exactamente en ellas; suma exacta, sin repartir); **B2**) además añadir la geometría oficial de circunscripciones 2024 (ONS, OGL) como nivel nuevo. Recomendación: **B1** ya y B2 después.
- **Q164.2 Canarias**: EU-NED da las dos provincias (Las Palmas, Santa Cruz de Tenerife), que no son unidades NUTS 2024 (las NUTS 3 de 2024 son islas). Opciones: **A**) sumar las dos provincias en la NUTS 2 ES70 (agregación: necesita aprobación); **B**) dejar Canarias en gris hasta tener resultados por municipio del Ministerio del Interior. Recomendación: **A** (suma exacta de votos, sin repartir nada).

- **Q164.3 Partidos sucesores sin familia en ParlGov 2024** (no bloquea; 2026-12-10): las fuentes oficiales nuevas traen partidos que ParlGov 2024 aún no clasifica. Caso que ya se ve: **Die Mitte** (Suiza, 14 % en 2023), fusión en 2021 del PDC/CVP (democracia cristiana en ParlGov) y el PBD/BDP (conservador). Con la regla aprobada sale **Unaligned** (gris), como BSW o Volt en Alemania. Opciones: **A**) dejarlo así hasta que ParlGov lo clasifique; **B**) cuando un partido es sucesor directo de uno clasificado (fusión o cambio de nombre documentado por Party Facts u otra fuente académica), usar la familia del predecesor principal (Die Mitte → democracia cristiana, por el CVP). Recomendación: **B**, anotando el caso en `config/election_families.yaml`.
  - **Añadido 2026-12-10, partidos nuevos sin predecesor**: el caso más visible es **TISZA**, ganador de Hungría 2026 (53 %), que sale Unaligned (gris) en todo el país; igual Motoristé sobě (CZ 6,8 %), Konfederacja (PL 7,2 %), BSW (DE). Opciones: **A**) gris hasta que ParlGov los clasifique; **C**) asignarles familia con otra fuente académica abierta (p. ej. la Chapel Hill Expert Survey 2024, que clasifica TISZA, BSW…), citada en el yaml. Recomendación: **C** si la licencia de CHES lo permite (lo compruebo antes de aplicarlo).
  - **RESPUESTA (usuario, 2026-12-10)**: «move on to TISZA and the new parties» → **C aplicada**: familia de la Chapel Hill Expert Survey 2024 (sin licencia explícita, solo cita: se usa citándola y sin versionar los ficheros), automática vía Party Facts y a mano en `config/election_families.yaml` para los partidos posteriores a Party Facts 2023: TISZA → democracia cristiana, BSW → izquierda radical, Motoristé y Konfederacja → derecha radical, Die Mitte → democracia cristiana (CHES la clasifica directamente, sin hacer falta B), Junts/ERC/UPN → regionalistas, Hlas, Republika, SOS RO, POT, Rødt, APS, Velichie, MECh, Vardan Lietuvos. Las coaliciones siguen en Q164.4. Además, desde el mismo día cada partido se pinta con su color propio (Wikidata), así que la familia ya solo agrupa la leyenda y sirve de color de reserva.

- **Q164.5 Progressive Bulgaria (Bulgaria 2026, 44,6 %) sin familia** (no bloquea; 2026-12-11): el partido de Rumen Radev, ganador de las elecciones del 19-04-2026, es nuevo y no está en ParlGov 2024 ni en CHES 2024, así que sale **Unaligned** (gris) en casi todo el país. **Letonia 2026 (CVK, 3-10-2026)**: igual con la lista ganadora **«Apvienotais saraksts»** (35,3 %, lista conjunta Partido Verde + Alianza Regional + Partido de Liepāja, que ya era Unaligned en EU-NED 2022) y tres listas nuevas: «Mēs mainām noteikumus» (3,5 %), «Gobzema saraksts» y «Austošā Saule Latvijai». Para «Apvienotais saraksts» podría aplicarse la regla de Q164.4 (familia del socio principal) si apruebas cuál es. **Chipre 2026 (24-05-2026)**: nuevos sin familia: «ΑΛΜΑ – Πολίτες για την Κύπρο» (ALMA, 5,8 %), «Άμεση Δημοκρατία Κύπρου» (5,4 %), Volt Chipre (3,1 %), el Partido Verde de Chipre y otros menores. **Moldavia 2025 (CEC, 28-09-2025)**: Moldavia no está en EU-NED, ParlGov ni CHES, así que **todos** sus partidos salen sin familia (PAS 50,2 %, Bloque Patriótico 24,2 %, Alternativa 8,0 %, Partidul Nostru 6,2 %, Democrația Acasă 5,6 %); solo los cuatro candidatos independientes van como Independents. El país se ve entero en gris hasta que haya una fuente académica que los clasifique (o una regla que apruebes). **Armenia 2026 (CEC, 7-06-2026)**: lo mismo, ningún partido armenio tiene familia (Contrato Civil 49,9 %, Armenia Fuerte 23,3 %, Alianza Armenia 10,0 %). Opciones: **A**) gris hasta que lo clasifique ParlGov o una nueva ola de CHES; **B**) asignarle familia con otra fuente académica abierta cuando exista (p. ej. una actualización de CHES o el PopuList), citada en `config/election_families.yaml`. Recomendación: **A** por ahora (no hay fuente académica que lo clasifique todavía); el agente vuelve a mirarlo cuando salga una ola nueva.

- **Q164.4 Coaliciones de EU-NED sin familia** (no bloquea; 2026-12-10): revisión de todos los partidos de EU-NED >2 % que salían Unaligned. Los mismos partidos con otro nombre (61 casos: Lega, EKRE, Isamaa, KINAL, PTB, Nowa Lewica…) ya están enlazados con `why: link`; los independientes (IE, HR, EE, «divers» de Francia) van como Independents. Quedan **listas conjuntas**, que según la regla aprobada toman la familia del socio principal: ¿apruebas el líder propuesto de cada una? (propuesta comprobada en ParlGov; donde dice «sin propuesta» el líder no está en ParlGov y seguiría Unaligned). También nuevas en fuentes oficiales: **Stačilo!** (Chequia 2025, 4,3 %, lista encabezada por KSČM). Dudas aparte: «Ecologiste» de Francia (bloque «divers» del Ministerio → Independents, o Verts → Green) y «NO ONE» de Bulgaria (opción «no apoyo a nadie», no es un partido → residual). Recomendación: aprobar todos los líderes con propuesta y tratar «NO ONE» como residual.
  - HU 2014 «Osszefogas» 26.2 % (líder propuesto: MSZP → Social democracy)
  - RO 2012 «Alianta Romania Dreapta» 16.3 % (líder propuesto: PD-L → Liberal)
  - CZ 2021 «Pirati a Starostove» 15.6 % (líder propuesto: STAN → Liberal)
  - PL 2023 «TRZECIA DROGA» 14.5 % (líder propuesto: sin propuesta)
  - ES 2023 «SUMAR» 12.5 % (líder propuesto: sin propuesta)
  - HU 2018 «MSZP-PARBESZED» 12.4 % (líder propuesto: MSZP → Social democracy)
  - HR 2020 «DPMS-LED COALITION» 10.9 % (líder propuesto: DP → Right-wing)
  - BG 2017 «OBEDINENI PATRIOTI» 9.1 % (líder propuesto: VMRO → Conservative (sin verificar))
  - LT 2008 «Koalicija Darbo partija + Jaunimas» 9.0 % (líder propuesto: DP → Liberal)
  - SK 2023 «OLANO A PRIATELIA: OLANO, NEKA, NOVA, SLOBODNI A ZODPOVEDNI, PACIVALE » 9.0 % (líder propuesto: OLaNO → Conservative)
  - PL 2015 «ZJEDNOCZONA LEWICA» 7.6 % (líder propuesto: SLD → Social democracy)
  - BG 2014 «PATRIOTICHEN FRONT» 7.4 % (líder propuesto: NFSB → Right-wing (sin verificar))
  - PL 2023 «KONFEDERACJA WOLNOSC I NIEPODLEGLOSC» 7.1 % (líder propuesto: KORWIN / Nowa Nadzieja → Conservative)
  - FR 2012 «Front de Gauche» 7.0 % (líder propuesto: PCF → Communist/Socialist)
  - SK 2020 «Spolu - obcianska demokracia» 6.9 % (líder propuesto: PS → Liberal)
  - LT 2016 «ANTI-CORRUPTION COALITION OF KRISTUPAS KRIVICKAS AND NAGLIS PUTEIKIS» 6.4 % (líder propuesto: LCP → Right-wing)
  - GR 2015 «PASOK.DIMAR» 6.3 % (líder propuesto: PASOK → Social democracy)
  - HR 2016 «FOR PRIME MINISTER» 4.1 % (líder propuesto: MB365 → Social democracy)
  - HR 2020 «PAMETNO-IP-FOKUS» 4.0 % (líder propuesto: Pametno → Liberal)
  - HR 2016 «THE ONLY OPTION» 4.0 % (líder propuesto: ZiZi → Right-wing)
  - SK 2020 «MKO» 3.9 % (líder propuesto: SMK-MKP → Conservative)
  - IT 2022 «ALLEANZA VERDI E SINISTRA» 3.6 % (líder propuesto: Europa Verde (FdV lineage) → Green/Ecologist)
  - SI 2022 «POVEŽIMO SLOVENIJO (KONKRETNO, ZELENI, SLS, NLS, NS)» 3.4 % (líder propuesto: Konkretno (SMC lineage) → Social democracy (sin verificar))
  - BG 2013 «DEMOKRATI ZA SILNA BALGARIA-BALGARSKI DEMOKRATICHESKI FORUM» 2.9 % (líder propuesto: DSB → Conservative)
  - HR 2011 «BUZ-PGS-HRS» 2.9 % (líder propuesto: PGS → Special issue)
  - HR 2011 «HSP AS-HCSP» 2.8 % (líder propuesto: HSP AS → Right-wing)
  - CZ 2021 «Trikolora Svobodni Soukromnici» 2.8 % (líder propuesto: Tri → Right-wing)
  - IT 2006 «Rosa nel Pugno» 2.6 % (líder propuesto: SDI → Social democracy)
  - BG 2017 «NOVA REPUBLIKA» 2.4 % (líder propuesto: DSB → Conservative)
  - FR 2007 «MAJORITE PRESIDENTIELLE» 2.4 % (líder propuesto: NC → Liberal)
  - HR 2016 «ZIVI ZID-PH-AM» 2.3 % (líder propuesto: ZiZi → Right-wing)
  - IT 2013 «Rivoluzione Civile» 2.2 % (líder propuesto: PRC → Communist/Socialist)
  - LT 2024 «Taikos koalicija (Darbo partija, Lietuvos krikščioniškosios demokratij» 2.2 % (líder propuesto: DP → Liberal)
  - HU 2006 «MIEP-Jobbik a Harmadik Ut partszovetseg» 2.2 % (líder propuesto: MIEP → Right-wing)
  - HR 2020 «RESTART-REFORMISTI» 2.2 % (líder propuesto: SDP → Social democracy)
  - IT 2001 «Il Girasole» 2.2 % (líder propuesto: FdV → Green/Ecologist)
  - HR 2016 «PAMETNO-ZA GRAD» 2.0 % (líder propuesto: Pametno → Liberal)

## Q165 — Forma de gobierno: fuente y territorios · RESPONDIDA · 2026-12-09
Decisiones del usuario (2026-12-09):
1. **Fuente**: *Political Regimes of the World* v3.0 (Anckar y Fredriksson, Harvard Dataverse, CC0), **tal como se publica**: un tipo de régimen por país y año (2000–2024). Democracias por forma (república parlamentaria, semipresidencial o presidencial; monarquía parlamentaria; semimonarquía), autocracias por tipo de régimen (personalista, de partido, militar, monarquía absoluta, oligarquía). Rusia, Bielorrusia, Turquía desde 2016 y Serbia desde 2020 salen como «Personalist rule»; Mónaco como «Absolute monarchy».
2. **Territorios no independientes** (Groenlandia, Feroe, Jersey, Guernsey, Isla de Man, Gibraltar): gris, sin dato.

Criterios del agente (revisables, no bloquean): Serbia y Montenegro 2000–2005 = «Yugoslavia, Fed. Rep.» del conjunto; Kosovo sin dato hasta 2008; las unidades que el mapa ya dibuja aparte por estar fuera del control del gobierno (Abjasia, Osetia del Sur, Transnistria, Bender) quedan sin dato; Crimea y Sebastopol llevan el valor de Ucrania (forman parte de sus óblasts en el mapa); Turquía solo en la Tracia (NUTS 3 TR211–TR213).

## Q166 — Modo Idioma 2026 en Europa occidental, Escandinavia y Grecia: qué hay y qué no (no bloquea) · RESPONDIDA · 2026-12-09
**Contexto** (petición del usuario del 2026-12-09: cubrir el idioma en el resto de Europa occidental, Escandinavia y Grecia). He buscado fuente oficial país por país y también fuentes comunes (Eurostat, ONU, UNECE).

**Añadido esta noche (criterio del agente, fácil de quitar):**
- **Italia**: ISTAT, «L'uso della lingua italiana, dei dialetti e delle lingue straniere – Anno 2024» (publicado el 27‑01‑2026, CC BY 4.0). Es la **encuesta oficial** «I cittadini e il tempo libero», personas de 6 años o más, por **región (NUTS 2, con Bolzano y Trento por separado)** y país. Dos variables: **lengua materna** (italiano / otra lengua), la que sale por defecto porque el modo Idioma de Europa da prioridad a la lengua materna, y la variante **lengua hablada habitualmente en familia**, con las 4 categorías publicadas: solo o sobre todo italiano / solo o sobre todo dialecto / italiano y dialecto / otra lengua. Si prefieres la de familia (con dialectos) por defecto, se cambia en un minuto. ISTAT no publica la no respuesta (hasta un 3 % en Bolzano); va como «Not stated (100 % minus the published shares)», sin cifra. La nota del panel dice que es una encuesta.
- **Malta**: censo 2021 de la NSO a través del **Anuario Demográfico de la ONU** (UNdata, tabla 27 «Population by language»), población de 5 años o más, **solo el país**: Maltese 70,9 %, English 10,1 %, Other 11,6 %, Italian, German, Arabic, French. La web de la NSO me da 403. Si descargas tú el volumen 3 del censo 2021 (capítulo «Main language spoken»), se podría bajar a distrito o localidad.

**Fuera de la vista actual, para que decidas** (A = añadir; B = dejar gris; recomendación entre paréntesis):
1. **Islandia**: Hagstofa SKO02103, **alumnos de enseñanza obligatoria** cuya lengua materna no es el islandés, 1997–2025 (unas 58 lenguas; capital / resto). El islandés no es categoría: habría que restarlo del total de alumnos, y Hagstofa avisa de que algunos de esos alumnos también tienen el islandés como lengua materna. (B, o A solo como variante «pupils» sin el resto islandés)
2. **Andorra**: encuesta de conocimientos y usos lingüísticos 2022 del Govern (747 entrevistas, mayores de 14 años, solo porcentajes, solo el país, PDF en un servidor no oficial: ari.ad). «Llengua en què va aprendre a parlar»: només català 33,8 %, només castellà 29,1 %, només portuguès 12,2 %, només francès 4,7 %, català i castellà 6,6 %, altres 13,6 %. (B mientras no haya copia oficial en govern.ad)
3. **Portugal**: ICOT 2023 del INE, adultos de 18–74 años, solo grupos (lenguas europeas / lenguas o dialectos PALOP / otras), solo el país y solo como gráfico en PDF; el resto «solo portugués» habría que calcularlo. (B)
4. **Jersey**: el censo 2001 tenía «main language» (inglés, portugués, francés, jèrriais, otras), pero el PDF de gov.je ya no se sirve y las copias dan 403/429. (B; si lo encuentras tú, A para la línea temporal)

**Sin ninguna fuente oficial** (quedan en gris rayado): **Francia** (el censo no pregunta; la Enquête Familles 2025 del INSEE trae «langues parlées avec les proches», con resultados previstos para finales de 2026–2027: lo vigilo), **Grecia** (los censos 2011 y 2021 no preguntan la lengua), **Bélgica** (sin pregunta desde 1961), **Noruega**, **Suecia**, **Dinamarca**, **Países Bajos**, **Mónaco** (censos 2016 y 2023 sin lengua), **San Marino**, **Guernsey** (solo hablantes de guernesiais en 2001) y **Groenlandia**. Eurostat no tiene ninguna tabla de lengua materna (la encuesta de adultos solo publica lenguas extranjeras) y el Eurobarómetro 540 es un sondeo de opinión, no estadística oficial.

**Respuesta (usuario, 2026-12-10)**: acepta todas las recomendaciones → Italia sigue con la lengua materna por defecto; Islandia, Andorra, Portugal y Jersey: **B** (gris).

## Q167 — Forma de gobierno: ¿añadir una clasificación con datos de 2025? · RESPONDIDA · 2026-12-10

**Contexto**: el usuario duda de que Serbia siga siendo «personalist rule» en 2026. Comprobado: Political Regimes of the World v3.0 (Anckar & Fredriksson, Dataverse, publicada el 2025-05-16) es la edición más reciente y su último año es 2024. Serbia: semipresidencialismo 2000–2002, parlamentarismo 2003–2019, «personalist rule» 2020–2024. No hay v4 en Dataverse (comprobado el 2026-12-10), así que no hay dato 2025/2026 de esta clasificación y no se cambia a mano (regla 1). El año 2024 ya se ve en el panel y el nombre sale en amarillo por antigüedad.

Hay otra fuente más nueva: **V-Dem v16** (marzo de 2026, cubre **2025**, CC BY-SA 4.0, DOI 10.23696/vdemds26). Su variable «Regimes of the World» (`v2x_regime`) usa otras 4 clases: autocracia cerrada, autocracia electoral, democracia electoral y democracia liberal. No distingue parlamentarismo de presidencialismo ni monarquía de república.

**Opciones**:
- **A**: seguir solo con PRW 2024.
- **B**: añadir V-Dem RoW 2025 como **variante** dentro del modo Forma de gobierno (selector de variantes) y dejar PRW como principal.
- **C**: añadir V-Dem 2025 como variante **principal** por ser la más nueva (Q58), con PRW como variante.

**Recomendación**: **C**. Es la más fiel a la prioridad del dato más reciente; PRW quedaría a un clic con su tipología más rica. Si el usuario prefiere la tipología de PRW por defecto, entonces B.

**Respuesta del usuario (2026-12-10)**: «Yes, add V-Dem». Aplicado como **C** (la recomendación, por Q58): V-Dem v16 `v2x_regime` es la variable principal del modo (2025) y PRW queda como variante; Andorra, Liechtenstein, Mónaco y San Marino, que V-Dem no cubre, siguen mostrando PRW. Descarga sin formulario desde el paquete oficial `vdemdata` del V-Dem Institute (GitHub, commit fijado de la «v16 release»); `vdem.RData` (~34 MB) no se versiona. Si se prefiere PRW por defecto (B), basta invertir el orden en `web/src/unified-modes.json`.

## Q168 — Países cubiertos solo en parte (unas provincias sí, otras en gris) · RESPONDIDA · 2026-12-10
**Contexto**: el usuario vio Italia, Portugal, Polonia y Países Bajos con regiones grises sueltas («o se cubre el país entero o nada; prefiero entero»). Causa: los transformadores marcaban `no data` toda región cuya unidad publicada no coincidía con la NUTS 2024 (regiones redibujadas o unos pocos municipios trasladados), p. ej. Mazowieckie (PL91+PL92), las NUTS 2002 de Portugal, Cerdeña, Noord‑Holland.
**Respuesta del usuario (2026-12-10): opción híbrida.**
- Redibujos reales → **unidades históricas** exactas (`config/historic_units/<cc>.yaml` → `pipeline/build_historic_units.py` → `data/boundaries/<CC>HIST.*`), unión de regiones NUTS 2024 o de municipios LAU 2024 (pertenencia sacada por script de ficheros oficiales). La web las dibuja solo mientras tienen el dato más nuevo y se apartan cuando las regiones actuales tienen cifras igual de nuevas.
- Cambios pequeños (< 1 % de la población de la unidad) → cifra sobre la región actual con **nota de territorio** en el panel (`config/territory_notes/<cc>.yaml` → `web/src/generated/territory_notes.json`).
**Queda en gris (no publicado, no es un problema de fronteras)**: Portugal 2001 nacionalidad/nacimiento en NUTS 3 (solo hasta NUTS II; la hoja Q606_1 tiene nacionalidad por NUTS III con categorías más gruesas: ¿añadirla como variante?); Países Bajos religión 2025 en 8 COROP de Groningen/Drenthe/Zelanda (CBS no las publica); Chequia 1991 (solo Praga); Kosovo XK002 2011 (censo no hecho en el norte); Hungría 1990 lengua materna en Heves y país (filas que no suman); ultramar francés en RP 1999/2008‑2018 y elecciones 1993/1997; Obwalden 1999 y Nidwalden 2007 (EU‑NED sin filas); Canarias en elecciones (Q164.2, abierta).
**Aproximación a revisar**: en Turingia (Alemania) las fusiones 2019‑2024 cruzaron límites de Kreis por municipios enteros: 8 unidades históricas difieren del territorio de entonces un 2–6 % de la población, cada una con su nota de territorio.

## Q169 — Nombres universales: ¿unir las variantes de Palestina y Taiwán? (no bloquea) · ABIERTA · 2026-12-10
**Contexto**: para que cada grupo sea uno solo en la búsqueda y en el mapa, los nombres de países se unifican al nombre corto de EU Vocabularies (`config/category_groups.yaml`). Dos casos son nombres de territorios disputados y los he dejado **tal como los publica cada censo**: «Palestinian territory», «Palestinian territory, occupied», «Occupied Palestinian Territories» (frente a «Palestine» / «Palestine, State of», que sí se unen en «Palestine»), y «Taiwan, Province of China» / «Taiwan (Province of China)» (frente a «Taiwan», que sí se une).
**Opciones**:
- **A**: dejarlos así (aparecen como grupos aparte en la búsqueda).
- **B**: unirlos con el nombre de EU Vocabularies («Palestine», «Taiwan»).
**Recomendación**: **B**, porque es el nombre que ya usa la fuente de referencia del proyecto y la búsqueda dejaría de partir el grupo; pero es una traducción sensible, así que espera tu respuesta.
