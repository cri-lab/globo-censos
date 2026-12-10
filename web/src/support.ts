/**
 * Optional "Support" link to the project's donation page (web/src/support.json). No ads, no pop-ups: one quiet
 * link in the top bar and one short section on the "Sources & methodology" page. With an empty url a published
 * build shows nothing.
 */
import { t } from "./i18n.ts";
import { icon } from "./icons.ts";
import supportConfig from "./support.json" with { type: "json" };

/** The donation page, or null when none is configured (or the url is not https). */
export function supportUrl(url: string = supportConfig.url): string | null {
  const trimmed = url.trim();
  return /^https:\/\/\S+$/.test(trimmed) ? trimmed : null;
}

/**
 * In the local development server the link is shown even without a donation page, so it can be seen and styled;
 * it then points to Ko-fi's home page and has a dashed outline ("not set yet"). Published builds never show it.
 */
const DEV_PLACEHOLDER = "https://ko-fi.com/";
const isDev = (): boolean => (import.meta as { env?: { DEV?: boolean } }).env?.DEV === true;

/** The url to link to and whether it is only the development placeholder; null = show nothing. */
function linkTarget(): { url: string; placeholder: boolean } | null {
  const url = supportUrl();
  if (url) return { url, placeholder: false };
  return isDev() ? { url: DEV_PLACEHOLDER, placeholder: true } : null;
}

function externalLink(url: string, className: string): HTMLAnchorElement {
  const a = document.createElement("a");
  a.className = className;
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

/** Top-bar pill (heart + "Support"; icon only on narrow screens), or null without a donation page. */
export function supportLink(): HTMLAnchorElement | null {
  const target = linkTarget();
  if (!target) return null;
  const a = externalLink(target.url, "support-link");
  a.classList.toggle("placeholder", target.placeholder);
  a.setAttribute("aria-label", t("support.label"));
  a.title = t("support.label");
  const text = document.createElement("span");
  text.textContent = t("support.short");
  a.append(icon("heart", 17), text);
  return a;
}

/** Section for the "Sources & methodology" page, or null without a donation page. */
export function supportSection(): HTMLElement | null {
  const target = linkTarget();
  if (!target) return null;
  const s = document.createElement("section");
  s.className = "support";
  s.setAttribute("aria-labelledby", "support-h");
  const h = document.createElement("h2");
  h.id = "support-h";
  h.textContent = t("support.heading");
  const p = document.createElement("p");
  p.textContent = t("support.body");
  const a = externalLink(target.url, "support-button");
  a.classList.toggle("placeholder", target.placeholder);
  a.append(icon("heart", 17), document.createTextNode(t("support.button")));
  s.append(h, p, a);
  return s;
}
