/**
 * R7: small line icons (24×24, stroke = currentColor) built with DOM calls, no innerHTML.
 * The religion icon is a neutral building with columns, not the symbol of any faith.
 */
const SVG_NS = "http://www.w3.org/2000/svg";

type Shape = ["path", string] | ["circle", number, number, number];

export const ICONS = {
  birthplace: [
    ["path", "M12 21s-6.5-5.6-6.5-10.5a6.5 6.5 0 0 1 13 0C18.5 15.4 12 21 12 21z"],
    ["circle", 12, 10.5, 2.3],
  ],
  ethnicity: [
    ["circle", 9, 8, 3.2],
    ["path", "M2.8 20c0-3.5 2.8-6.2 6.2-6.2s6.2 2.7 6.2 6.2"],
    ["circle", 17.2, 9, 2.4],
    ["path", "M16 14.1c3 .2 5.2 2.6 5.2 5.9"],
  ],
  nationality: [
    ["path", "M5 21V3.8"],
    ["path", "M5 4.5h12.5l-2.4 4 2.4 4H5"],
  ],
  language: [
    ["path", "M4 5h16v10.5H10l-6 4.5z"],
    ["path", "M8 9.2h8M8 12h5"],
  ],
  religion: [
    ["path", "M3 9.5 12 4l9 5.5"],
    ["path", "M5.5 10.5v7.5M9.8 10.5v7.5M14.2 10.5v7.5M18.5 10.5v7.5"],
    ["path", "M3 20.5h18"],
  ],
  // Form of government: a domed parliament building (not the columned building of religion).
  government: [
    ["path", "M12 3.2v2.3"],
    ["path", "M6.5 11a5.5 5.5 0 0 1 11 0"],
    ["path", "M4.5 11h15"],
    ["path", "M7 11v7M10.3 11v7M13.7 11v7M17 11v7"],
    ["path", "M3.5 20.5h17"],
  ],
  // Elections: a ballot going into a ballot box.
  election: [
    ["path", "M9 3.5h6v7H9z"],
    ["path", "M4.5 10.5h15v9h-15z"],
    ["path", "M8 14h8"],
  ],
  legend: [
    ["path", "M4 6h3M4 12h3M4 18h3"],
    ["path", "M10 6h10M10 12h10M10 18h10"],
  ],
  close: [["path", "M6 6l12 12M18 6 6 18"]],
  settings: [
    ["path", "M4 7h9M17 7h3M4 17h3M11 17h9"],
    ["circle", 15, 7, 2.2],
    ["circle", 9, 17, 2.2],
  ],
  search: [
    ["circle", 10.5, 10.5, 6.5],
    ["path", "M15.5 15.5 21 21"],
  ],
  chevron: [["path", "M9 6l6 6-6 6"]],
  clock: [
    ["circle", 12, 12, 8.5],
    ["path", "M12 7.5V12l3 2"],
  ],
  info: [
    ["circle", 12, 12, 9],
    ["path", "M12 11v5.5M12 7.6v.1"],
  ],
  home: [
    ["path", "M4 11 12 4.5l8 6.5"],
    ["path", "M6.5 9.5V19.5h11V9.5"],
    ["path", "M10 19.5v-5h4v5"],
  ],
  heart: [["path", "M12 19.1s-7.5-4.6-7.5-10a4.2 4.2 0 0 1 7.5-2.6 4.2 4.2 0 0 1 7.5 2.6c0 5.4-7.5 10-7.5 10z"]],
} satisfies Record<string, Shape[]>;

export type IconName = keyof typeof ICONS;

/** An inline SVG icon; decorative (aria-hidden) because every control also carries a text label. */
export function icon(name: IconName, size = 20): SVGSVGElement {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", String(size));
  svg.setAttribute("height", String(size));
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.7");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  svg.classList.add("icon");
  for (const shape of ICONS[name] as Shape[]) {
    if (shape[0] === "path") {
      const p = document.createElementNS(SVG_NS, "path");
      p.setAttribute("d", shape[1]);
      svg.append(p);
    } else {
      const c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("cx", String(shape[1]));
      c.setAttribute("cy", String(shape[2]));
      c.setAttribute("r", String(shape[3]));
      svg.append(c);
    }
  }
  return svg;
}
