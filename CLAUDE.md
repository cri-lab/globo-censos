# globo-censos

## Objetivo
Web con un mapamundi interactivo plano (estilo Zoom Earth 2D, proyección Mercator) con **modos de mapa seleccionables, al estilo de los mapas de modo de Paradox (EU4/CK3)**: el usuario cambia manualmente de modo con botones; no hay jerarquía automática que oculte variables. Variables previstas en Europa, EE. UU. y Canadá:

- **Lugar de nacimiento**
- **Etnicidad** (origen étnico)
- **Nacionalidad**
- **Idioma** (materna o hablada en casa, la que exista)
- **Religión**

El panel indica siempre qué variable exacta del censo es. **Un único modo por variable (decisión del usuario 2026-11-24, Q47, sustituye a la regla anterior)**: cada uno de los cinco modos (país de nacimiento, etnicidad, nacionalidad, idioma, religión) pinta a la vez todos los países cubiertos. Cada país aporta a cada modo **una variable principal** (configurable); si publica más de una del mismo tipo (p. ej. EE. UU.: raza/origen hispano *y* ascendencia), las demás se ven con un **selector de variantes** dentro del modo, nunca se fusionan sus cifras. **Datos más recientes (Q48, endurecida por Q58 del 2026-11-26) — PRIORIDAD ABSOLUTA DEL PROYECTO**: para cada país y modo se usa el dato oficial **del año más reciente posible** (registro anual, estimación oficial como ACS 1 año, censo posterior a 2021); el censo 2021 solo se queda si, tras buscarlo de verdad, es lo más nuevo. Años distintos entre países se aceptan pero **se marcan** en la web. Registros de **solo extranjeros** se muestran tal cual («foreign residents only»), con los porcentajes sobre la población total de la región (estadística oficial de población, mostrada aparte). **El resto no contado (nacionales / nacidos en el país) se muestra con cifra = población oficial − contados solo si ambas cifras son del mismo año de referencia** (decisión del usuario 2026-12-07); si no, sin cifra («—»). Los datos procesados no cambian: la resta se hace al mostrar. **Cada nivel muestra su dato más reciente** y el nivel por defecto de cada país es el del dato más reciente; nunca se reparte una cifra gruesa. Año y tipo siempre visibles. Un modo aparece solo donde haya datos oficiales para esa variable; donde no, la región se pinta **gris rayado**. **Nada de riqueza ni economía** por ahora.

**Nivel geográfico**: se estudia país por país. Cuando un país tenga datos oficiales a más de un nivel, ambos son seleccionables manualmente (no solo por zoom), con uno marcado como prioritario. Ejemplo estándar: EE. UU. con condado (prioridad) y estado.

Estilo de mapa tipo gran estrategia: cada región con el color de su categoría mayoritaria, rayada con el color de la **segunda categoría más numerosa** cuando **todos los que no son de la mayoritaria suman al menos el umbral de activación (10 % por defecto, igual para las tres capas)**, aunque la segunda por sí sola no llegue (decisión del usuario 2026-11-30: Ámsterdam, 67 % nacidos en Países Bajos → rayado con el color de Surinam); las categorías residuales no cuentan. Por encima del umbral, la intensidad del rayado (densidad/opacidad) **crece de forma progresiva** con esa suma — no es un rayado binario de intensidad fija — y las rayas deben verse bien sobre el relieve. El panel muestra siempre el desglose **completo** tal como lo publica el censo; el color del mapa, cuando hay muchas categorías pequeñas, usa una **paleta por familias** (categorías étnicas/lingüísticas/religiosas emparentadas en el mismo tono), inspirada en los colores de los mapas de cultura y religión de Europa Universalis IV — la lista concreta de familias y sus colores necesita aprobación explícita en QUESTIONS.md antes de implementarse (regla 3). Al hacer clic, un panel con el desglose completo, el año y la fuente. Los datos se actualizan solos cuando las fuentes oficiales publican versiones nuevas.

## Agrupaciones de visualización aprobadas (decisión del usuario 2026-12-07, Q144)
- **Nacidos en el propio país**: en los modos de lugar de nacimiento, todas las categorías de nacidos dentro del país que informa (mismo municipio, otra región, «Reporting country», «Native»…) se muestran como **una sola categoría con el nombre del país** («Greece 97 %»), en mapa, tooltip y panel; nunca «reporting country». Lista por fuente en `config/natives.yaml` (`merge: false` para excluir). Los datos procesados siguen como los publica el censo.
- **Vista continental** (interruptor): en país de nacimiento y nacionalidad, cada país se funde en su continente: European (incluido el propio país), American, African, Asian, Oceanian. Armenia y Georgia = Europa; Turquía, Azerbaiyán y Kazajistán = Asia; Egipto = África.
- **Antigüedad**: sin atenuar colores; el nombre del lugar (tooltip y título del panel) en amarillo ≥2 años, naranja ≥3, rojo ≥5, morado intenso ≥10 (también contorno en el mapa, petición del usuario 2026-12-10) respecto al año actual o al de la línea temporal. Tooltip: 5 categorías mayores + «Other».

## Cobertura completa por país (decisión del usuario 2026-12-10, Q168)
«O se cubre el país entero o nada; mejor entero»: ninguna región suelta en gris porque su frontera cambió. Si la unidad publicada no coincide con la región NUTS 2024: **redibujo real → unidad histórica** exacta (`config/historic_units/<cc>.yaml`, `pipeline/build_historic_units.py`, versión `<CC>HIST`, unión de NUTS 2024 o de LAU 2024 con pertenencia sacada de fichero oficial); **cambio pequeño (< 1 % de la población) → cifra en la región actual con nota de territorio** (`config/territory_notes/<cc>.yaml`). Las regiones que la fuente no publica siguen en `no data`.

## Idioma de publicación (decisión del usuario, 2026-11-17) — obligatorio
El mapa se publica **en inglés**. Aplica a todas las sesiones, también a las nocturnas:
- **Toda la web en inglés**: interfaz, leyendas, panel de desglose, nombres de capas y modos, mensajes de "no data", página de metodología y fuentes.
- **Textos de la interfaz en un fichero de traducción aparte** (`web/src/i18n/en.json`), nunca escritos a mano en el código, aunque de momento solo haya inglés.
- **Categorías** (etnias, religiones, lenguas, países…): se muestra el nombre en inglés y se guarda también el original **tal como lo publica el censo** (regla 3), ambos en `config/categories.yaml`. Los datos procesados (`category`) siguen guardando el nombre original; la traducción se aplica al mostrar. Si una traducción no es obvia o es sensible (etnónimos, religiones, territorios disputados), **preguntar en QUESTIONS.md** y no inventarla. Si el censo ya publica en inglés, el nombre inglés es el mismo.
- **Regiones**: nombre oficial (como en Eurostat/GISCO o en cada censo) y, si existe, el exónimo inglés habitual (p. ej. "Bavaria" para Bayern). Columnas `name` y `name_en` en los catálogos `data/boundaries/*.regions.csv` (`name_en` vacío = se muestra `name`). Los exónimos salen de una fuente descargada y citada (p. ej. etiquetas inglesas de Wikidata por código NUTS), no de memoria.
- **Marca de hueco en los datos**: la categoría `no data` (antes `sin datos`).
- **Código, comentarios, docstrings, mensajes de commit, README, SOURCE.md y documentación pública: en inglés**, pensando en que el repositorio pueda publicarse.
- **Siguen en español**: PROGRESS.md, QUESTIONS.md, CLAUDE.md, los avisos (`notify.ps1`) y las respuestas al usuario.

## Decisiones de diseño (decisión del usuario, 2026-11-18, Q8) — obligatorio
- Las decisiones **de diseño y fáciles de revertir** (paletas, colores y familias de color de cada país, detalles visuales, disposición, textos de la interfaz) **no se preguntan**: el agente elige la opción más sensata, la deja documentada (en el código/config y una línea en PROGRESS.md) y sigue. El usuario las revisa al final en la vista del proyecto y pide cambios si algo no le convence. Por eso deben quedar en configuración fácil de cambiar (p. ej. `config/*.yaml`), no repartidas por el código.
- **Sí se pregunta** en QUESTIONS.md lo que no es fácil de revertir o afecta a datos, fuentes o licencias: qué fuente o año usar, nivel geográfico y geometría, agregaciones de datos, traducciones sensibles, licencias.
- Esto sustituye a la exigencia de aprobar la lista de familias de color antes de implementarla (regla 3 y objetivo): la paleta propuesta en Q8 está aprobada y las familias de nuevos países las decide el agente con el mismo criterio.

## Año y procedencia siempre visibles (Q11, Q12)
- El año de cada dato se muestra siempre: en el panel (con el tipo, censo o registro) y **también en el tooltip**. **Tooltip simplificado (decisión del usuario 2026-12-07)**: nombre, modo y año («Country of birth · 2025»), la población con su año justo debajo y las 5 categorías mayores; **sin fuente ni variable**. En el panel, la variable y la fuente van **al final**, debajo del desglose. Ajustes y leyenda: sin textos de ayuda largos (solo como texto emergente) y sin barra de desplazamiento interna.
- Antigüedad máxima aceptada: censos desde 2001, siempre con su año visible, **salvo Ucrania 2001, que no se muestra (Q77)**: las fuentes ocultas se listan en `config/hidden_sources.yaml`. **Excepción para la línea temporal (decisión del usuario 2026-12-03, Q125)**: la línea temporal empieza en el **año 2000** y en ese año cada país y modo debe mostrar ya un dato: el del **último censo o registro oficial hasta 2000** (censo de 1999, 1996, 1991, 1989…, o el registro del año 2000), con su año real visible. Ese dato anterior a 2001 solo se usa dentro de la línea temporal, nunca como dato actual. **Si no existe ningún dato oficial legible hasta 2000 (decisión del usuario 2026-12-08)**, en los primeros años de la línea temporal se muestra el **censo más cercano hasta 2002** (2001/2002), con su año real visible y una nota; nunca en la vista actual.
- Fuentes con licencia restrictiva o sin licencia clara (ASARB, SSO…; MONSTAT ya no: CC BY 4.0, Q119.1): se muestran citando la fuente, pero **los ficheros crudos no se versionan** (se regeneran con su script de descarga). Pedir permiso a esas fuentes queda para la Fase 7.

## Cobertura geográfica y tipo de mapa (decisión del usuario, 2026-11-21) — obligatorio
- **Un único mapamundi plano en proyección Mercator** (estilo Zoom Earth 2D), **no globo**, y **sin separar por áreas** (nada de selector EE. UU./Canadá/Europa/Reino Unido): todo lo cubierto se ve a la vez en el mismo mapa.
- **Cubierto**: EE. UU., Canadá y **Europa como continente, no la UE**. El resto del mundo (África, Asia, Latinoamérica, México, Oceanía…) se dibuja en **gris rayado** "not covered", distinto del gris de "no data" de una región cubierta.
- **Límites de Europa**:
  - Incluir: todos los países europeos, también fuera de la UE (Reino Unido en el mismo mapa, Noruega, Suiza, Balcanes, Bielorrusia, Ucrania, Moldavia, Andorra, San Marino…), **Georgia, Armenia, Chipre y Groenlandia**. Ceuta y Melilla se mantienen.
  - **Turquía**: solo la **Tracia turca** (Edirne, Kırklareli, Tekirdağ) y la **parte europea de Estambul** si hay datos por distrito; si los datos de Estambul solo existen para la provincia entera, Estambul queda en gris (nunca se reparte un dato provincial). El resto de Turquía, fuera.
  - **Rusia**: hasta los Urales, **incluyendo enteros los sujetos federales que lindan con los Urales** (sin partir ninguna región). El resto de Rusia, fuera. La lista concreta de sujetos se documenta en el script con su criterio.
  - **Fuera**: Ciudad del Vaticano, Azerbaiyán, Kazajistán.
- Las fronteras deben tener **suficiente detalle** (nada de polígonos "rectangulares"): usar las resoluciones finas (GISCO 1:1M, Census 500k…) y simplificar solo por nivel de zoom en las teselas.

## Arquitectura
```
data/raw/<pais>/<fuente>/        ficheros descargados tal cual + SOURCE.md
data/processed/                  formato común (Parquet/CSV largo)
data/boundaries/                 geometrías (NUTS, condados, divisiones censales)
pipeline/                        Python: download_*.py, transform_*.py, validate.py, build_tiles.py
tiles/                           PMTiles generados (no versionar si pesan > 50 MB)
web/                             Vite + TypeScript + MapLibre GL (projection: mercator)
scripts/                         notify.ps1, night-shift.ps1, utilidades de Windows
.github/workflows/               actualización automática (fase 6)
```
- Pipeline: Python 3.12 en `.venv` (pandas, geopandas, pyarrow, requests, openpyxl, pytest) — ver `requirements.txt`.
- Teselas: tippecanoe → PMTiles. En Windows no hay binario nativo: usar la imagen Docker local `tippecanoe` (= `tippecanoe:2.79.0`, **tippecanoe v2.79.0**), construida el 2026-11-21 directamente desde la etiqueta fija del repositorio oficial, sin clonar nada en disco:
  `docker build -t tippecanoe:2.79.0 -t tippecanoe "https://github.com/felt/tippecanoe.git#2.79.0"` (commit `68ab8dcc`). Verificar con `docker run --rm tippecanoe tippecanoe --version`. Uso: `docker run --rm -v "<carpeta absoluta>:/work" tippecanoe tippecanoe -o /work/x.pmtiles ... /work/x.geojson` (desde Git Bash, anteponer `MSYS_NO_PATHCONV=1` y usar `$(pwd -W)`). Docker Desktop 29.9.3, backend WSL2 — confirmar que el daemon está arrancado con `docker info` antes de usarlo. Si no es posible, anotarlo en QUESTIONS.md.
- Frontend: Vite + TypeScript + MapLibre GL en proyección Mercator (no globo), leyendo PMTiles con el protocolo `pmtiles://`. Node.js v26 / npm 11 instalados.
- Sistema: Windows 11, PowerShell 5.1.

### Formato común de datos (largo)
Una fila por región × capa × categoría:

| columna | descripción |
|---|---|
| `region_id` | código oficial (FIPS de condado, DGUID/CDUID, código NUTS…) |
| `level` | nivel (`county`, `census_division`, `NUTS2`, `NUTS3`, `LAU`…) |
| `boundary_version` | versión de fronteras (`NUTS2021`, `TIGER2020`, `CD2021`…) |
| `year` | año de referencia del dato |
| `layer` | `culture` \| `religion` \| `language` |
| `variable` | variable exacta del censo (`ethnic_origin`, `citizenship`, `country_of_birth`, `mother_tongue`, `language_at_home`, `religion`…) |
| `category` | nombre de la categoría **tal como lo publica el censo** |
| `value` | recuento |
| `share` | proporción (0–1) sobre el total de la región para esa variable |
| `source_id` | identificador que apunta a un SOURCE.md |

Cada combinación visible de (`layer`, `variable`) es un **modo de mapa** independiente en la interfaz (estilo Paradox): dentro de `layer=culture` puede haber varios modos a la vez (`ethnic_origin`, `country_of_birth`, `citizenship`) si el país los publica, cada uno con su propio botón, sin fusionarlos ni elegir uno automáticamente.

### Validador (`pipeline/validate.py`) — obligatorio antes de cada commit con datos
- Las proporciones de cada (región, capa, variable, año) suman 1 (tolerancia 0,005), incluida la categoría residual publicada.
- Códigos de región válidos para su `boundary_version`.
- Ninguna región de la geometría falta en los datos (o está marcada explícitamente con la categoría `no data`).
- Sin duplicados de (region_id, layer, variable, year, category).
- Cada `source_id` tiene su SOURCE.md.

## Reglas (obligatorias)
1. **Ninguna cifra se escribe a mano ni sale de la memoria del modelo.** Todo dato viene de un fichero descargado de una fuente oficial, con un `SOURCE.md` junto al fichero (URL, fecha de descarga, licencia, año de referencia) y un script reproducible que lo transforma.
2. Formato común largo y validador verde antes de cada commit que toque datos.
3. **Nombres de categorías tal como los publica cada censo.** Cualquier agrupación de categorías étnicas, religiosas o lingüísticas requiere aprobación del usuario → pregunta en QUESTIONS.md. Los huecos se marcan con la categoría `no data`, **nunca se estiman**.
4. **Una tarea cada vez, un commit por tarea, en la rama `night`.** Nunca `git push --force`, nunca commit en `main`, nunca `sudo`/elevación, **nunca tocar nada fuera de esta carpeta** (en particular, el proyecto del gemelo digital VRVC: las carpetas hermanas `..\VRVC.project`, `..\src\`, `..\VRVC_ST\`). Python siempre desde `.venv\Scripts\python.exe`; nunca `pip install` en el Python global.
5. Si algo falla 3 veces → marcar la tarea como **ATASCADA** en PROGRESS.md (con el motivo) y seguir con otra. Máximo unas 2 horas por país; si un portal es imposible, preguntar en QUESTIONS.md y pasar al siguiente.
6. Si hace falta una decisión del usuario: escribirla en **QUESTIONS.md** (contexto, opciones, recomendación), marcar la tarea **BLOQUEADA**, avisar con `scripts/notify.ps1` y seguir con otra tarea. No esperar.
7. Al terminar cada sesión, añadir una entrada al registro de sesiones de PROGRESS.md (fecha, tareas hechas, commits, problemas).
8. Leer las respuestas del usuario en QUESTIONS.md al empezar cada sesión y aplicarlas.

## Avisos
`powershell -NoProfile -ExecutionPolicy Bypass -File scripts/notify.ps1 -Title "..." -Message "..."` → notificación al móvil (ntfy) y, entre 08:00 y 23:00, lectura en voz alta.
