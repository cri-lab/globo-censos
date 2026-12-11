# Relevo de sesión — globo-censos (2026-12-02)

Texto para la sesión nueva. **Léelo entero antes de tocar nada.** No se versiona (bórralo cuando ya no haga falta).

## 0. Qué leer primero
1. `CLAUDE.md` (raíz del proyecto): objetivo, reglas obligatorias, arquitectura, formato común de datos, validador. **Manda sobre todo lo demás.**
2. Memoria del usuario: `MEMORY.md` en la carpeta de memoria de este proyecto bajo `%USERPROFILE%\.claude\projects\` y sus ficheros.
3. `PROGRESS.md` (plan por fases con `[x]`/`[~]`/`[ ]` y registro de sesiones) y `QUESTIONS.md` (preguntas al usuario, Q1–Q88; las respuestas se aplican al empezar cada sesión).

## 1. El proyecto en una página
- **Qué es**: un mapamundi plano interactivo (Mercator, estilo Zoom Earth 2D) con **modos de mapa al estilo Paradox (EU4/CK3)**. Hay cinco modos globales: país/lugar de nacimiento, etnicidad, nacionalidad, idioma y religión. Cubre **EE. UU., Canadá y Europa como continente** (no la UE). El resto del mundo va en gris rayado «not covered».
- **Cómo se pinta**: cada región toma el color de su categoría mayoritaria. Va rayada con el color de la segunda cuando los que no son de la mayoritaria suman ≥ 10 %, y el rayado se intensifica de forma progresiva. Al hacer clic se abre un panel con el desglose completo, el año y la fuente. El año y el tipo de dato son siempre visibles, también en el tooltip.
- **Prioridad absoluta (Q48/Q58)**: el dato oficial **más reciente** de cada país y modo. Años distintos entre países se marcan en la web.
- **Línea temporal (Q84)**: además del dato más reciente, se añaden años antiguos (`config/timeline.yaml`: 2001/2006/2011/2016/2021) como fuentes `<país>/<fuente>_timeline`. **Es la tarea en curso (fase 2).**
- **Idioma**: la web, el código, los comentarios, los commits y los SOURCE.md van **en inglés**. PROGRESS.md, QUESTIONS.md, CLAUDE.md y las respuestas al usuario van **en español**. Los textos de la interfaz viven en `web/src/i18n/en.json`.
- **Pila técnica**:
  - Pipeline en Python 3.12, **siempre** con `.venv\Scripts\python.exe`, nunca `pip install` global.
  - Teselas con tippecanoe en Docker (imagen local `tippecanoe`) → PMTiles.
  - Frontend con Vite + TypeScript + MapLibre (`web/`).
  - Windows 11, PowerShell 5.1 y Git Bash.

## 2. Reglas que más importan en la práctica
- **Ninguna cifra se escribe a mano**:
  - Todo dato sale de un fichero oficial descargado, con un `SOURCE.md` (URL, fecha, licencia, año, SHA-256) y un script reproducible `download_*.py` + `transform_*.py`.
  - Nada se estima ni se reparte; los huecos llevan la categoría `no data`.
  - Las categorías se guardan tal como las publica el censo (columna `category` en el idioma original); el inglés va en `config/categories.yaml`.
  - Un residual oculto se llama «Not published (...)» (Q16 = B).
  - Agrupar categorías requiere permiso del usuario.
- **Licencia no clara**: los ficheros crudos no se versionan (van a `.gitignore`); se regeneran con su script.
- **Git**:
  - Una tarea por commit, en la rama `night`, y después `git push origin night`.
  - Nunca `--force`, nunca commit en `main`, nunca `--no-verify`.
  - Haz commit solo de tus propios ficheros. **Nunca** de `.claude/launch.json` ni de `pipeline/download_hagstova_register_timeline.py` (son de otra sesión).
  - Pie de commit: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **No tocar nada fuera de la carpeta del proyecto** (sobre todo las carpetas hermanas `..\VRVC.project`, `..\src\`, `..\VRVC_ST\`).
- **Sin pedir permiso**:
  - Las decisiones de diseño reversibles (colores, textos, paleta): decide, documenta y apunta una línea en PROGRESS.md.
  - Al acabar una tarea, sigue con la siguiente del plan.
- **Sí se pregunta en QUESTIONS.md** lo que afecta a datos, fuentes, licencias o traducciones sensibles. En ese caso: marca la tarea BLOQUEADA, avisa con `scripts/notify.ps1` y sigue con otra.
- **Sin TLS desactivado** (`verify=False` está prohibido).
- **Privacidad**: no pongas datos personales del usuario en peticiones externas; usa un User-Agent genérico.

## 3. Cómo se añade una fuente de línea temporal (receta probada)
1. `pipeline/download_<oficina>_<pais>_census2011_timeline.py`:
   - Guarda en `data/raw/<pais>/<fuente>_timeline/` con su `SOURCE.md`.
   - Si la licencia no es clara, añade las líneas a `.gitignore`.
2. `pipeline/transform_..._timeline.py` → `data/processed/<pais>_<fuente>_timeline.csv` + `.labels_en.json`.
   - Formato largo: `region_id, level, boundary_version, year, layer, variable, category, value, share, source_id`.
   - Comprueba que todas las particiones suman exactamente el total publicado.
   - Escribe filas `no data` para **todas** las regiones de los niveles usados; el validador exige esa cobertura.
3. En `config/palette.yaml`, añade el id **base** (sin `_timeline`, p. ej. `kosovo/kas_census2011`) a la lista `sources:` de cada modo afectado. Modos:
   - `culture__ethnicity`
   - `culture__citizenship`
   - `language__mother_tongue`
   - `religion__religion`
   - `culture__place_of_birth`
   - `culture__citizenship_country__national`
   - …
4. En `config/natives.yaml`, añade la entrada con el id **completo `_timeline`** para las variables de nacimiento y ciudadanía (`tests/test_natives.py` lo exige). Las categorías listadas deben existir en los datos de ese año.
5. En `web/src/i18n/en.json`, añade `"sourcekind.<id>_timeline": "census {year}"`. Si hace falta una nota, añade `"note.xxx"` en en.json y una entrada en `web/src/source-notes.ts` con el id **base** (`baseSource()` quita `_timeline`).
6. Regenera, en este orden, con `.venv\Scripts\python.exe pipeline/<script>.py`:
   - `build_categories`
   - `build_category_labels`
   - `build_category_groups` (nombres universales para mapa, panel y búsqueda de grupos; `--check-years` comprueba en los procesados que dos grafías unidas nunca coinciden en el mismo año)
   - `build_palette` (genera también `web/src/natives.json` y `palette.json`)
   - `build_sources_page`
   - Revisa los avisos «no rule for category» y añade reglas en palette.yaml.
7. Valida con `pipeline/validate.py <csv>`. En Git Bash antepón `PYTHONIOENCODING=utf-8` para ver los errores en caracteres no latinos.
8. Añade un test en `tests/test_timeline_sources.py` (patrón `_check(df, [año], "prefijo/")`).
9. Regenera las capas: `pipeline/build_dev_geojson.py europe_NUTS0 europe_NUTS2 europe_NUTS3 [europe_ADM1] [europe_LAU]` en segundo plano (tarda de 10 a 40 min; LAU es la lenta). **Necesita Docker en marcha.**
10. Comprueba en el navegador:
    - Pestaña preview `seed`, puerto 5173 (`.claude/launch.json`).
    - Recarga, espera unos 15 s y pon el hash, p. ej. `#year=2011&mode=ethnicity&level=regions&region=europe_NUTS3:RS124`.
11. PROGRESS.md: una línea en español debajo de la última línea de línea temporal (ahora mismo, debajo de «- **Armenia 2011**»).
12. Commit:
    - Prepara (stage) solo tus ficheros.
    - El hook pre-commit pasa el validador entero (unos 15 min): lanza el commit en segundo plano, `git -c core.autocrlf=true commit -q -F - <<'MSG' … MSG && git push -q origin night`.
    - **No escribas ficheros procesados nuevos mientras corre el hook.**
    - Si PROGRESS.md tiene cambios ajenos, prepara solo tus líneas: inserta sobre `git show HEAD:PROGRESS.md` en una copia, `git hash-object -w` y `git update-index --cacheinfo 100644,<hash>,PROGRESS.md`.

## 4. ESTADO EXACTO AHORA MISMO (sin commit)
HEAD = `b345e76` (Montenegro y Albania 2011), en `night` y subido. En el árbol de trabajo, **sin commit**, hay una tarea terminada: **Kosovo 2011 + Armenia 2011**.

**Ficheros de esta tarea** (todos para el próximo commit):
- **Kosovo**:
  - `pipeline/transform_kas_kosovo_census2011_timeline.py`. Reutiliza las tablas de la KAS 2024, que traen también 2011. El norte no se censó y Mitrovicë se dividió en 2013, así que XK_11, XK_12, XK_28, XK_29, XK_38 y la NUTS3 XK002 quedan «no data».
  - `data/raw/kosovo/kas_census2011_timeline/SOURCE.md`
  - `data/processed/kosovo_kas_census2011_timeline.csv` + `.labels_en.json`
- **Armenia**:
  - `pipeline/download_armstat_armenia_census2011_timeline.py` (tablas nacionales 5.1, 5.2-1, 5.4, 6.2-1 y 6.4 en hy/en; PDF sin versionar).
  - `pipeline/pdf_text.py`: lector de PDF nuevo, solo con la biblioteca estándar, que da el texto con su posición. Sirve para las cabeceras giradas.
  - `pipeline/transform_armstat_armenia_census2011_timeline.py`: nivel nacional AM/NUTS0/AMADM2024 para las cinco variables, y lugar de nacimiento también por marz (AMADM2023). Las ediciones armenia e inglesa se emparejan por cifras.
  - `data/raw/armenia/armstat_census2011_timeline/SOURCE.md` (los .pdf/.txt están en `.gitignore`).
  - `data/processed/armenia_armstat_census2011_timeline.csv` + `.labels_en.json`
- **Compartidos**:
  - `.gitignore`
  - `PROGRESS.md` (dos líneas nuevas tras «Albania 2011»)
  - `config/categories.yaml`
  - `config/natives.yaml`. Además de Kosovo y Armenia, **arregla un fallo previo**: faltaban `albania/instat_census2011_timeline`, `crna_gora/monstat_census2011_timeline` y `srbija/rzs_census2011_timeline`, y `tests/test_natives.py` fallaba desde los commits anteriores.
  - `config/palette.yaml`:
    - fuentes de cinco modos;
    - «Not available» como residual del lugar de nacimiento;
    - «Religious belief not stated» como residual de religión.
  - `tests/test_timeline_sources.py` (`test_kosovo_census2011`, `test_armenia_census2011`).
  - `web/src/generated/category_labels.json`
  - `web/src/generated/sources.json`
  - `web/src/i18n/en.json` (notas `note.kas2011` y `note.armstat2011`, y sourcekind).
  - `web/src/natives.json`
  - `web/src/palette.json`
  - `web/src/source-notes.ts`

**Comprobado**:
- Validador OK en los dos CSV.
- `test_natives.py` OK.
- Tests de Kosovo y Armenia OK.
- `npx tsc --noEmit` OK.

**Pendiente de esta tarea**:
1. ~~Batería completa de tests~~: **hecha, 543 passed** (2026-12-02).
2. ~~Capas del mapa~~: **regeneradas OK** (NUTS0, ADM1, NUTS2, NUTS3, LAU; 2026-12-02).
3. Comprobación en el navegador:
   - Kosovo 2011, etnia por municipio (los del norte en gris).
   - Armenia 2011 a nivel país.
   - Armenia 2011, lugar de nacimiento por marz.
4. Commit y push: «Timeline: Kosovo and Armenian 2011 censuses (KAS, Armstat; Q84 phase 2)». Explica en el mensaje el arreglo de natives de Serbia, Montenegro y Albania.

**Siguiente tarea ya preparada (NO meterla en el commit anterior)**: **Georgia 2014** como fuente de línea temporal. Estuvo en el proyecto hasta el commit `1848091`, que la retiró al llegar el censo 2024; se ha recuperado del historial:
- `pipeline/download_geostat_georgia_census2014_timeline.py`
- `pipeline/transform_geostat_georgia_census2014_timeline.py` (source_id `georgia/geostat_census2014_timeline`; etnia, lengua materna y religión, 11 regiones GEADM2019; Abjasia y Tsjinvali «no data»)
- `data/raw/georgia/geostat_census2014_timeline/` (JSON + SOURCE.md; licencia libre de Geostat, **se versionan**)

Falta:
- Ejecutar el transform y validar.
- Configurar paleta (id base `georgia/geostat_census2014`), sourcekind y nota si procede (había `note.geostat2014`? búscalo en el historial).
- Test, PROGRESS.md y commit.
- Natives no hace falta: no hay variables de nacimiento ni de ciudadanía.
- Hazlo **después** del commit de Kosovo y Armenia, porque los builds tocan los mismos ficheros compartidos.

## 5. Lo que falta cubrir y mejorar (lista entregada al usuario)
**Bloqueado por el usuario**:
- Bélgica (Q63): descarga manual de be.STAT.
- Malta (Q74): descarga manual de NSO.
- Alemania, país de nacimiento (Q75): falta el token `ZENSUS_TOKEN`.
- Gales, censo escolar (Q86).
- Despliegue: preparado para Cloudflare Pages + R2 en `docs/deploy.md`; lo publica el usuario.
- Correos de permiso en `docs/permission-requests/`: los envía el usuario.

**Atascado**:
- Rusia, censo vía Internet Archive (HTTP 429; un reintento al día).
- Andorra, geometría oficial (el geoportal da 503).
- Línea temporal de Eslovaquia (corta el TLS), Noruega (reforma territorial) y Canadá (Cloudflare).
- Ucrania, ciudadanía (Q72).

**Preguntas abiertas**: Q52, Q69, Q78–Q82, Q84, Q85, Q87, Q88.

**Huecos del dato más reciente**:
- Etnia: falta en buena parte de Europa occidental (Q80).
- Idioma: Q81.
- Religión: AT, BE, BY, CY, DK, EL, ES, FR, IT, LU, LV, NL, NO, SE, MT, MC, SM, AD, RU, UA, GL, JE, GG, Tracia turca.
- Nacionalidad: BA, BY (Q82).
- Nacimiento: BY, ME, MC, SM, RU.

**Datos antiguos**: UA 2001 (oculto, Q77), SI 2002, BA 2013, FO 2011, LV lengua 2011.

**Línea temporal**:
- Países sin años antiguos propios: AD, BA, BY, CY, FR, GE (→ Georgia 2014, preparada), GG, GI, IM, JE, MC, MD, MK, MT, RU, TR, UA y Canadá.
- BE, DE, LU y NO solo tienen Eurostat.
- Sin usar en 2011: nivel municipal de CZ, PL y RO, y NUTS3 de PL.
- **Candidatas siguientes**:
  - Moldavia 2014 (BNS).
  - Macedonia del Norte 2002 (MAKSTAT).
  - Bielorrusia 2009.
  - Chipre 2011.
  - Rusia 2010.
  - Alemania, Zensus 2011.

**Interfaz**:
- R6, rendimiento (a medias): GeoJSON de hasta 65 MB; cargar solo el nivel visible.
- R7, estilo Zoom Earth (a medias).
- Fase 7: accesibilidad y móvil.
- Programar `scripts/check-updates.ps1` (lo confirma el usuario).

## 6. Trucos y trampas aprendidos
- **Comandos largos** (builds, pytest completo, commit con hook): siempre en segundo plano.
- **Docker**:
  - Si tippecanoe da «500 Internal Server Error» o «Docker Desktop is unable to start», ejecuta `docker desktop restart` y después `docker info`.
  - En Git Bash, para montar volúmenes: `MSYS_NO_PATHCONV=1` y `$(pwd -W)`.
- **pdftotext**:
  - Está en `/mingw64/bin` (Git for Windows).
  - Usa **`-enc UTF-8`**; si no, el armenio, el cirílico y otras escrituras desaparecen.
  - Las cabeceras giradas salen desordenadas: usa `pipeline/pdf_text.py`, que da las posiciones.
- **Python con `-I`** (necesario para ficheros descargados): ignora `PYTHONIOENCODING`, así que usa `sys.stdout.reconfigure(encoding="utf-8")`.
- **Portales**:
  - **PX-Web de INSTAT (Albania)**: la API está desactivada; usa el formulario web (`download_instat_albania.Form`).
  - **RZS (Serbia)**: las listas de códigos vienen en el jstree de la página; consulta con POST `Home/DisplayResult`.
- **Pruebas**: un fallo de `tests/test_natives.py` suele deberse a una fuente nueva de nacimiento o ciudadanía sin entrada en natives.yaml, con el id `_timeline`.
- **Avisos al usuario**: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/notify.ps1 -Title "..." -Message "..."`.
