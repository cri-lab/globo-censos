/**
 * Where the map data is read from (Phase 7, deployment preparation, Q29).
 *
 * - Development: GeoJSON built by pipeline/build_dev_geojson.py, served from `public/dev/`
 *   (git-ignored, never part of a deployment build).
 * - Deployment: PMTiles files (pipeline/build_tiles.py) on any static host that supports HTTP
 *   range requests and CORS; their base URL comes from the build-time variable `VITE_TILES_URL`
 *   (see web/.env.deploy.example and docs/deploy.md), so the build does not depend on the platform.
 *
 * Both use the same file stem per geographic level (`GeoLevel.file`, e.g. "us_county").
 * Pure functions (no `import.meta.env` here) so they can be unit-tested with node --test.
 */

export interface DataConfig {
  /** Base URL of the PMTiles files without trailing slash, or null when not configured. */
  tilesBase: string | null;
  /** Public base path of the web app (Vite `BASE_URL`), always ending in "/". */
  appBase: string;
}

export interface DataEnv {
  VITE_TILES_URL?: string;
  BASE_URL?: string;
}

/** Normalised configuration from the Vite environment variables. */
export function dataConfig(env: DataEnv): DataConfig {
  const raw = (env.VITE_TILES_URL ?? "").trim();
  const tilesBase = raw ? raw.replace(/\/+$/, "") : null;
  let appBase = (env.BASE_URL ?? "/").trim() || "/";
  if (!appBase.endsWith("/")) appBase += "/";
  return { tilesBase, appBase };
}

/** Error message when a tiles URL is unusable (empty string = valid). Used by vite.config.ts too. */
export function tilesUrlProblem(url: string | undefined): string {
  const v = (url ?? "").trim();
  if (!v) return "VITE_TILES_URL is not set";
  let parsed: URL;
  try {
    parsed = new URL(v);
  } catch {
    return `VITE_TILES_URL is not an absolute URL: ${v}`;
  }
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(parsed.hostname);
  if (parsed.protocol !== "https:" && !(local && parsed.protocol === "http:")) {
    return `VITE_TILES_URL must use https (http only for localhost): ${v}`;
  }
  if (parsed.search || parsed.hash) return `VITE_TILES_URL must not have a query or fragment: ${v}`;
  return "";
}

/** Development GeoJSON of a level, relative to the app base path. */
export function devGeojsonUrl(file: string, cfg: DataConfig): string {
  return `${cfg.appBase}dev/${file}.geojson`;
}

/** `pmtiles://` source URL of a level, or null when no tiles base is configured. */
export function tilesUrl(file: string, cfg: DataConfig): string | null {
  return cfg.tilesBase ? `pmtiles://${cfg.tilesBase}/${file}.pmtiles` : null;
}

/** Development breakdowns of one map mode of a level (`<file>/<mode key>.json`, loaded on first use). */
export function devModeUrl(file: string, key: string, cfg: DataConfig): string {
  return `${cfg.appBase}dev/${file}/${encodeURIComponent(key)}.json`;
}

/** Region properties of a tiled level (pipeline/build_dev_tiles.py), relative to the app base path. */
export function devPropsUrl(file: string, cfg: DataConfig): string {
  return `${cfg.appBase}dev/${file}.props.json`;
}

/** Place-search index of a level (pipeline/build_search_index.py), fetched on first use of the search box. */
export function devSearchUrl(file: string, cfg: DataConfig): string {
  return `${cfg.appBase}dev/${file}.search.json`;
}

/** `pmtiles://` URL of a level's development tiles; `origin` = page origin (the protocol needs an absolute URL). */
export function devTilesUrl(file: string, cfg: DataConfig, origin: string): string {
  return `pmtiles://${origin}${cfg.appBase}dev/${file}.pmtiles`;
}

/** Country units of the data-age marks (pipeline/build_age_units.py): outlined features and badge points. */
export function devAgeUnitsUrl(cfg: DataConfig): string {
  return `${cfg.appBase}dev/age_units.json`;
}
