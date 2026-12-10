/**
 * Map modes (Paradox style): every (layer, variable) pair is its own independent mode,
 * selectable by hand. There is no automatic hierarchy or fallback between modes.
 * Modes are grouped under the five base kinds only for display.
 */
import type { MessageKey } from "./i18n";
import { classifyRegion, electionHatch, type ModePayload } from "./styling.ts";
import { colorFor, residualFor } from "./palette.ts";
import { NODATA_BASE_COLOR, NODATA_PATTERN_ID, patternId } from "./hatch.ts";

export type ModeKind = "birthplace" | "ethnicity" | "nationality" | "language" | "religion" | "government" | "election";

export const MODE_KINDS: ModeKind[] = ["birthplace", "ethnicity", "nationality", "language", "religion", "government", "election"];
/** The census modes (group "People"). */
export const PEOPLE_KINDS: ModeKind[] = ["birthplace", "ethnicity", "nationality", "language", "religion"];

/**
 * Groups of map modes in the menu (user decision 2026-12-09): "People" holds the census modes, "Politics" will hold
 * the form of government (Q165; elections, Q164, still under discussion). A group without modes is shown disabled
 * ("coming soon") and cannot be picked.
 */
export type ModeGroupId = "people" | "politics";
export interface ModeGroup {
  id: ModeGroupId;
  kinds: ModeKind[];
}
export const MODE_GROUPS: ModeGroup[] = [
  { id: "people", kinds: PEOPLE_KINDS },
  { id: "politics", kinds: ["government", "election"] },
];

/**
 * Modes whose data are one class per region (a national attribute, value 1 and share 1), not a breakdown of counts:
 * panel and tooltip show the class alone, without share or count columns.
 */
export const CLASSIFICATION_KEYS: ReadonlySet<string> = new Set(["politics__regime_type", "politics__regimes_of_the_world"]);

/** The group a mode kind belongs to (the first group when none lists it). */
export function groupOfKind(kind: ModeKind, groups: ModeGroup[] = MODE_GROUPS): ModeGroup {
  return groups.find((g) => g.kinds.includes(kind)) ?? groups[0];
}

export interface MapMode {
  /** Property name in the features: "<layer>__<variable>" (see build_tiles.py). */
  key: string;
  kind: ModeKind;
  /** i18n key of the button label. */
  label: MessageKey;
  /** Exact census variable shown to the user (i18n key). */
  variableLabel: MessageKey;
  /** Optional caveat shown in the detail panel (i18n key). */
  note?: MessageKey;
}

/** Modes available for the United States (ACS 5-year). Other countries add theirs here. */
export const US_MODES: MapMode[] = [
  { key: "culture__nativity_place_of_birth", kind: "birthplace", label: "mode.us.nativity_place_of_birth", variableLabel: "variable.B05012_B05006" },
  { key: "culture__foreign_born_place_of_birth", kind: "birthplace", label: "mode.us.birthplace", variableLabel: "variable.B05006" },
  { key: "culture__race_hispanic_origin", kind: "ethnicity", label: "mode.us.race", variableLabel: "variable.B03002" },
  { key: "culture__ancestry", kind: "ethnicity", label: "mode.us.ancestry", variableLabel: "variable.B04006" },
  { key: "culture__citizenship", kind: "nationality", label: "mode.us.citizenship", variableLabel: "variable.B05001" },
  { key: "language__language_at_home", kind: "language", label: "mode.us.language", variableLabel: "variable.C16001" },
  { key: "religion__religious_adherents", kind: "religion", label: "mode.us.religion", variableLabel: "variable.usrc2020" },   // notes per source (source-notes.ts): 2020 and 2000 differ
  { key: "politics__regime_type", kind: "government", label: "mode.regime_type", variableLabel: "variable.regime_type" },
  { key: "politics__regimes_of_the_world", kind: "government", label: "mode.regimes_of_the_world", variableLabel: "variable.regimes_of_the_world" },
];

/**
 * Modes available for Europe: the Eurostat Census 2021 hub (NUTS regions) and the national
 * censuses and registers (each country where it publishes the variable, `no data` elsewhere).
 * National country of birth / citizenship by country are their own modes ("__national"),
 * never merged with the Eurostat ones. The exact variable and source of each region are in
 * the detail panel (source notes).
 */
export const EUROPE_MODES: MapMode[] = [
  { key: "culture__country_of_birth", kind: "birthplace", label: "mode.eu.birthplace", variableLabel: "variable.cens_21cob_r3" },
  { key: "culture__country_of_birth__national", kind: "birthplace", label: "mode.eu.nat.country_of_birth", variableLabel: "variable.eu.nat.country_of_birth" },
  { key: "culture__country_of_birth_migration_status", kind: "birthplace", label: "mode.eu.nat.country_of_birth_migration_status", variableLabel: "variable.eu.nat.country_of_birth_migration_status" },
  { key: "culture__country_of_birth_detailed", kind: "birthplace", label: "mode.eu.nat.country_of_birth_detailed", variableLabel: "variable.eu.nat.country_of_birth_detailed" },
  { key: "culture__country_of_birth_group", kind: "birthplace", label: "mode.eu.nat.country_of_birth_group", variableLabel: "variable.eu.nat.country_of_birth_group" },
  { key: "culture__foreign_born_country_of_birth", kind: "birthplace", label: "mode.eu.nat.foreign_born_country_of_birth", variableLabel: "variable.eu.nat.foreign_born_country_of_birth", note: "note.ssb_05185" },
  { key: "culture__place_of_birth", kind: "birthplace", label: "mode.eu.nat.place_of_birth", variableLabel: "variable.eu.nat.place_of_birth" },
  { key: "culture__ethnicity", kind: "ethnicity", label: "mode.eu.nat.ethnicity", variableLabel: "variable.eu.nat.ethnicity" },
  { key: "culture__second_ethnicity", kind: "ethnicity", label: "mode.eu.nat.second_ethnicity", variableLabel: "variable.eu.nat.second_ethnicity" },
  { key: "culture__foreign_swedish_background", kind: "ethnicity", label: "mode.eu.nat.foreign_swedish_background", variableLabel: "variable.eu.nat.foreign_swedish_background" },
  { key: "culture__country_of_origin", kind: "ethnicity", label: "mode.eu.nat.country_of_origin", variableLabel: "variable.eu.nat.country_of_origin" },
  { key: "culture__citizenship_country", kind: "nationality", label: "mode.eu.citizenship", variableLabel: "variable.cens_21ctz_r3" },
  { key: "culture__citizenship_country__national", kind: "nationality", label: "mode.eu.nat.citizenship_country", variableLabel: "variable.eu.nat.citizenship_country" },
  { key: "culture__foreign_citizenship_country", kind: "nationality", label: "mode.eu.nat.foreign_citizenship_country", variableLabel: "variable.eu.nat.foreign_citizenship_country" },
  { key: "culture__citizenship_country_detailed", kind: "nationality", label: "mode.eu.nat.citizenship_country_detailed", variableLabel: "variable.eu.nat.citizenship_country_detailed" },
  { key: "culture__residence_permit_citizenship_country", kind: "nationality", label: "mode.eu.nat.residence_permit_citizenship_country", variableLabel: "variable.eu.nat.residence_permit_citizenship_country" },
  { key: "culture__citizenship_group", kind: "nationality", label: "mode.eu.nat.citizenship_group", variableLabel: "variable.eu.nat.citizenship_group" },
  { key: "culture__citizenship", kind: "nationality", label: "mode.eu.nat.citizenship", variableLabel: "variable.eu.nat.citizenship" },
  { key: "language__mother_tongue", kind: "language", label: "mode.eu.nat.mother_tongue", variableLabel: "variable.eu.nat.mother_tongue" },
  { key: "language__language_at_home", kind: "language", label: "mode.eu.nat.language_at_home", variableLabel: "variable.eu.nat.language_at_home" },
  { key: "language__first_language", kind: "language", label: "mode.eu.nat.first_language", variableLabel: "variable.eu.nat.first_language" },
  { key: "language__language_usually_spoken", kind: "language", label: "mode.eu.nat.language_usually_spoken", variableLabel: "variable.eu.nat.language_usually_spoken" },
  { key: "language__main_language", kind: "language", label: "mode.eu.nat.main_language", variableLabel: "variable.eu.nat.main_language" },
  { key: "language__registered_language", kind: "language", label: "mode.eu.nat.registered_language", variableLabel: "variable.eu.nat.registered_language" },
  { key: "language__language_group_declaration", kind: "language", label: "mode.eu.nat.language_group_declaration", variableLabel: "variable.eu.nat.language_group_declaration" },
  { key: "language__irish_ability", kind: "language", label: "mode.eu.nat.irish_ability", variableLabel: "variable.eu.nat.irish_ability", note: "note.cso_language2022" },
  { key: "language__irish_frequency", kind: "language", label: "mode.eu.nat.irish_frequency", variableLabel: "variable.eu.nat.irish_frequency", note: "note.cso_language2022" },
  { key: "language__foreign_language_spoken", kind: "language", label: "mode.eu.nat.foreign_language_spoken", variableLabel: "variable.eu.nat.foreign_language_spoken", note: "note.cso_language2022" },
  { key: "religion__religion", kind: "religion", label: "mode.eu.nat.religion", variableLabel: "variable.eu.nat.religion" },
  { key: "religion__national_church_membership", kind: "religion", label: "mode.eu.nat.national_church_membership", variableLabel: "variable.eu.nat.national_church_membership" },
  { key: "politics__regime_type", kind: "government", label: "mode.regime_type", variableLabel: "variable.regime_type" },
  { key: "politics__regimes_of_the_world", kind: "government", label: "mode.regimes_of_the_world", variableLabel: "variable.regimes_of_the_world" },
  { key: "politics__national_election", kind: "election", label: "mode.national_election", variableLabel: "variable.national_election" },
];

/** Canada (Census 2021, Census Profile by census division). */
export const CANADA_MODES: MapMode[] = [
  { key: "culture__immigrant_status_place_of_birth", kind: "birthplace", label: "mode.ca.immigrant_status_place_of_birth", variableLabel: "variable.ca.immigrant_status_place_of_birth" },
  { key: "culture__immigrant_place_of_birth", kind: "birthplace", label: "mode.ca.immigrant_place_of_birth", variableLabel: "variable.ca.immigrant_place_of_birth" },
  { key: "culture__ethnic_origin", kind: "ethnicity", label: "mode.ca.ethnic_origin", variableLabel: "variable.ca.ethnic_origin" },
  { key: "culture__visible_minority", kind: "ethnicity", label: "mode.ca.visible_minority", variableLabel: "variable.ca.visible_minority" },
  { key: "culture__citizenship", kind: "nationality", label: "mode.ca.citizenship", variableLabel: "variable.ca.citizenship" },
  { key: "language__mother_tongue", kind: "language", label: "mode.ca.mother_tongue", variableLabel: "variable.ca.mother_tongue" },
  { key: "religion__religion", kind: "religion", label: "mode.ca.religion", variableLabel: "variable.ca.religion" },
  { key: "politics__regime_type", kind: "government", label: "mode.regime_type", variableLabel: "variable.regime_type" },
  { key: "politics__regimes_of_the_world", kind: "government", label: "mode.regimes_of_the_world", variableLabel: "variable.regimes_of_the_world" },
];

/** United Kingdom (Census 2021: ONS England & Wales, NISRA Northern Ireland; Scotland pending, Q30). */
export const UK_MODES: MapMode[] = [
  { key: "culture__country_of_birth", kind: "birthplace", label: "mode.uk.country_of_birth", variableLabel: "variable.uk.country_of_birth" },
  { key: "culture__ethnicity", kind: "ethnicity", label: "mode.uk.ethnicity", variableLabel: "variable.uk.ethnicity" },
  { key: "culture__ethnicity_aps", kind: "ethnicity", label: "mode.uk.ethnicity_aps", variableLabel: "variable.uk.ethnicity_aps", note: "note.nomis_aps_ethnicity" },
  { key: "culture__ethnicity_pupils", kind: "ethnicity", label: "mode.uk.ethnicity_pupils", variableLabel: "variable.uk.ethnicity_pupils", note: "note.dfe_spc" },
  { key: "culture__country_of_birth_aps", kind: "birthplace", label: "mode.uk.country_of_birth_aps", variableLabel: "variable.uk.country_of_birth_aps", note: "note.nomis_aps" },
  { key: "culture__passports_held", kind: "nationality", label: "mode.uk.passports_held", variableLabel: "variable.uk.passports_held" },
  { key: "culture__citizenship_aps", kind: "nationality", label: "mode.uk.citizenship_aps", variableLabel: "variable.uk.citizenship_aps", note: "note.nomis_aps" },
  { key: "language__main_language", kind: "language", label: "mode.uk.main_language", variableLabel: "variable.uk.main_language" },
  { key: "language__first_language_pupils", kind: "language", label: "mode.uk.first_language_pupils", variableLabel: "variable.uk.first_language_pupils", note: "note.dfe_spc" },
  { key: "language__welsh_speaking_ability", kind: "language", label: "mode.uk.welsh_speaking_ability", variableLabel: "variable.uk.welsh_speaking_ability", note: "note.statswales_aps_welsh" },
  { key: "religion__religion", kind: "religion", label: "mode.uk.religion", variableLabel: "variable.uk.religion" },
  { key: "politics__regime_type", kind: "government", label: "mode.regime_type", variableLabel: "variable.regime_type" },
  { key: "politics__regimes_of_the_world", kind: "government", label: "mode.regimes_of_the_world", variableLabel: "variable.regimes_of_the_world" },
];

export interface PaintProps {
  fill: string;
  /** Hatch image id, or "" when the region is not hatched. */
  pattern: string;
  hatchOpacity: number;
  /** Colour/level needed to create the pattern image (empty when no hatch). */
  hatchColor: string;
  hatchLevel: number;
}

export function parsePayload(raw: unknown): ModePayload | null {
  if (typeof raw === "string") {
    try {
      return JSON.parse(raw) as ModePayload;
    } catch {
      return null;
    }
  }
  return (raw as ModePayload) ?? null;
}

/** Paint properties of one region for one mode (pure; colours from config/palette.yaml). */
export function paintFor(raw: unknown, threshold: number, modeKey?: string, regionId?: string): PaintProps {
  const payload = parsePayload(raw);
  const style = classifyRegion(payload, threshold, residualFor(modeKey));
  const color = (category: string): string => colorFor(modeKey, category, payload?.source_id, regionId);
  if (style.kind === "nodata") {
    return { fill: NODATA_BASE_COLOR, pattern: NODATA_PATTERN_ID, hatchOpacity: 1, hatchColor: "", hatchLevel: 0 };
  }
  if (!style.hatch) {
    return { fill: color(style.primary), pattern: "", hatchOpacity: 0, hatchColor: "", hatchLevel: 0 };
  }
  const hatchColor = color(style.hatch.category);
  if (modeKey && EUROPE_MODES.find((m) => m.key === modeKey)?.kind === "election") {
    const h = electionHatch(style.hatch.share, style.primaryShare);
    if (!h) return { fill: color(style.primary), pattern: "", hatchOpacity: 0, hatchColor: "", hatchLevel: 0 };
    return { fill: color(style.primary), pattern: patternId(hatchColor, h.level), hatchOpacity: h.opacity, hatchColor, hatchLevel: h.level };
  }
  return {
    fill: color(style.primary),
    pattern: patternId(hatchColor, style.hatch.level),
    hatchOpacity: style.hatch.opacity,
    hatchColor,
    hatchLevel: style.hatch.level,
  };
}
