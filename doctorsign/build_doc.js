// 닥터SIGN 기술설계서: Markdown(원본) -> .docx + .html (-> .pdf, Chrome headless)
//   NODE_PATH=<docx가 설치된 node_modules> node doctorsign/build_doc.js
//   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --no-pdf-header-footer \
//       --print-to-pdf=doctorsign/DoctorSIGN_기술설계서.pdf doctorsign/DoctorSIGN_기술설계서.html
// Supports the subset used by the document: # / ## / ### headings, paragraphs with **bold** *italic* `code`,
// pipe tables, ![](image), figure captions (**그림 N. ...** + *description* on the next line), "- " lists.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType, WidthType,
  BorderStyle, ShadingType, HeadingLevel, LevelFormat, Footer, PageNumber,
} = require("docx");

// optional argv[2]: another markdown source (e.g. brief/닥터SIGN_기술설계서_요약.md); outputs go next to it
const SRC = process.argv[2] ? path.resolve(process.argv[2]) : path.join(__dirname, "DoctorSIGN_기술설계서.md");
const DIR = path.dirname(SRC);
const NAME = path.basename(SRC, ".md");
const md = fs.readFileSync(SRC, "utf8").replace(/\r/g, "");
const FONT = "Malgun Gothic";
const INK = "161616", INK2 = "52514E", ACCENT = "6250D6", LINE = "C8C7C2", HEAD_FILL = "ECEBFA";

// ------------------------------------------------------------------ parse
function parse(src) {
  const L = src.split("\n");
  const out = [];
  for (let i = 0; i < L.length; i++) {
    const l = L[i];
    if (!l.trim()) continue;
    let m;
    if ((m = l.match(/^(#{1,3}) (.*)$/))) { out.push({ t: "h", lv: m[1].length, text: m[2] }); continue; }
    if ((m = l.match(/^!\[(.*?)\]\((.*?)\)/))) {        // ![alt|80](src): optional width in % of the text width
      const [alt, pct] = m[1].split("|");
      out.push({ t: "img", alt, src: m[2], pct: pct ? +pct : 100 });
      continue;
    }
    if (/^\*\*그림 \d+\./.test(l) && L[i + 1] && /^\*[^*].*\*$/.test(L[i + 1])) {
      out.push({ t: "cap", title: l.replace(/^\*\*|\*\*$/g, ""), desc: L[i + 1].slice(1, -1) });
      i++;
      continue;
    }
    if (l.startsWith("|")) {
      const rows = [];
      while (i < L.length && L[i].startsWith("|")) {
        if (!/^\|[\s:|-]+\|$/.test(L[i])) rows.push(L[i].split("|").slice(1, -1).map((c) => c.trim()));
        i++;
      }
      i--;
      out.push({ t: "table", rows });
      continue;
    }
    if (l.startsWith("- ")) {
      const items = [];
      while (i < L.length && L[i].startsWith("- ")) items.push(L[i++].slice(2));
      i--;
      out.push({ t: "list", items });
      continue;
    }
    out.push({ t: "p", text: l });
  }
  return out;
}

// inline: **bold**, *italic*, `code` -> [{text, b, i, code}]
function inline(s) {
  const parts = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
  let last = 0, m;
  while ((m = re.exec(s))) {
    if (m.index > last) parts.push({ text: s.slice(last, m.index) });
    const x = m[0];
    if (x.startsWith("**")) parts.push({ text: x.slice(2, -2), b: true });
    else if (x.startsWith("`")) parts.push({ text: x.slice(1, -1), code: true });
    else parts.push({ text: x.slice(1, -1), i: true });
    last = m.index + x.length;
  }
  if (last < s.length) parts.push({ text: s.slice(last) });
  return parts;
}

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}

const blocks = parse(md);
const firstH2 = blocks.findIndex((b) => b.t === "h" && b.lv === 2);

// ------------------------------------------------------------------ DOCX
const runs = (s, o = {}) => inline(s).map((p) => new TextRun({
  text: p.text, bold: p.b || o.bold, italics: p.i || o.italics, size: o.size, color: p.code ? "3A3A3A" : o.color,
  font: p.code ? { ascii: "Consolas", hAnsi: "Consolas", eastAsia: FONT } : undefined,
}));

const TABLE_W = 9026;   // A4 width 11906 - margins 1440 * 2
function table(rows) {
  const n = rows[0].length;
  const widths = n === 2 ? [3300, TABLE_W - 3300] : Array(n).fill(Math.floor(TABLE_W / n));
  const border = { style: BorderStyle.SINGLE, size: 4, color: LINE };
  const borders = { top: border, bottom: border, left: border, right: border };
  return new Table({
    width: { size: TABLE_W, type: WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, ri) => new TableRow({
      tableHeader: ri === 0,
      children: r.map((c, ci) => new TableCell({
        borders, width: { size: widths[ci], type: WidthType.DXA },
        shading: ri === 0 ? { fill: HEAD_FILL, type: ShadingType.CLEAR, color: "auto" } : undefined,
        margins: { top: 70, bottom: 70, left: 120, right: 120 },
        children: [new Paragraph({ spacing: { before: 0, after: 0 }, children: runs(c, { bold: ri === 0, size: 19 }) })],
      })),
    })),
  });
}

const children = [];
blocks.forEach((b, k) => {
  if (b.t === "h" && b.lv === 1) {
    children.push(new Paragraph({ heading: HeadingLevel.TITLE, alignment: AlignmentType.CENTER, children: runs(b.text) }));
  } else if (b.t === "h" && b.lv === 3 && k < firstH2) {          // subtitle
    children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 },
      children: runs(b.text, { bold: true, size: 28, color: ACCENT }) }));
  } else if (b.t === "h") {
    children.push(new Paragraph({ heading: b.lv === 2 ? HeadingLevel.HEADING_1 : HeadingLevel.HEADING_2, children: runs(b.text) }));
  } else if (b.t === "p" && k < firstH2) {                          // English title, doc label
    const isLabel = b.text.startsWith("**");
    children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: isLabel ? 360 : 60 },
      border: isLabel ? { bottom: { style: BorderStyle.SINGLE, size: 6, color: ACCENT, space: 12 } } : undefined,
      children: runs(b.text, { color: INK2, size: 21 }) }));
  } else if (b.t === "p") {
    const sub = /^\*\*\(\d\)/.test(b.text);
    children.push(new Paragraph({ spacing: sub ? { before: 160, after: 60 } : undefined, keepNext: sub,
      children: runs(b.text) }));
  } else if (b.t === "table") {
    children.push(table(b.rows));
    children.push(new Paragraph({ spacing: { before: 0, after: 120 }, children: [] }));
  } else if (b.t === "img") {
    const { w, h, data } = pngSize(path.join(DIR, b.src));
    const W = Math.round(600 * b.pct / 100);                                                    // px at 96 dpi = 6.25 in
    children.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 200, after: 80 },
      children: [new ImageRun({ type: "png", data, transformation: { width: W, height: Math.round(W * h / w) },
        altText: { title: b.alt, description: b.alt, name: b.alt } })] }));
  } else if (b.t === "cap") {
    children.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 0, after: 40 },
      children: runs(b.title, { bold: true, size: 19 }) }));
    children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 280 },
      children: runs(b.desc, { italics: true, size: 18, color: INK2 }) }));
  } else if (b.t === "list") {
    b.items.forEach((it) => children.push(new Paragraph({ numbering: { reference: "bullets", level: 0 },
      children: runs(it, { size: 19 }) })));
  }
});

const H = (size, before, after, color = INK) => ({
  run: { font: FONT, size, bold: true, color }, paragraph: { spacing: { before, after }, keepNext: true, keepLines: true },
});
const doc = new Document({
  creator: "VOVI", title: "닥터SIGN 기술설계서", description: "Technical Design Document",
  styles: {
    default: { document: { run: { font: { ascii: FONT, hAnsi: FONT, eastAsia: FONT }, size: 21, color: INK },
                           paragraph: { spacing: { after: 140, line: 336 } } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", next: "Normal", ...H(52, 0, 120) },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, ...H(30, 440, 180),
        },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, ...H(24, 300, 120, ACCENT) },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 260 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: ["닥터SIGN Technical Design Document  ·  ", PageNumber.CURRENT], size: 16, color: INK2 })] })] }) },
    children,
  }],
});

// ------------------------------------------------------------------ HTML (for the PDF)
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const ih = (s) => inline(s).map((p) => p.b ? `<b>${esc(p.text)}</b>` : p.i ? `<i>${esc(p.text)}</i>`
  : p.code ? `<code>${esc(p.text)}</code>` : esc(p.text)).join("");
let html = "";
blocks.forEach((b, k) => {
  if (b.t === "h" && b.lv === 1) html += `<h1 class="title">${ih(b.text)}</h1>\n`;
  else if (b.t === "h" && b.lv === 3 && k < firstH2) html += `<p class="subtitle">${ih(b.text)}</p>\n`;
  else if (b.t === "h") html += `<h${b.lv}>${ih(b.text)}</h${b.lv}>\n`;
  else if (b.t === "p" && k < firstH2) html += `<p class="${b.text.startsWith("**") ? "label" : "en"}">${ih(b.text)}</p>\n`;
  else if (b.t === "p") html += `<p${/^\*\*\(\d\)/.test(b.text) ? ' class="step"' : ""}>${ih(b.text)}</p>\n`;
  else if (b.t === "table") html += "<table>" + b.rows.map((r, ri) => "<tr>" + r.map((c) =>
    ri ? `<td>${ih(c)}</td>` : `<th>${ih(c)}</th>`).join("") + "</tr>").join("") + "</table>\n";
  else if (b.t === "img") html += `<figure><img src="${b.src}" alt="${esc(b.alt)}" style="width:${b.pct}%">`;
  else if (b.t === "cap") html += `<figcaption><b>${esc(b.title)}</b><br><i>${esc(b.desc)}</i></figcaption></figure>\n`;
  else if (b.t === "list") html += "<ul>" + b.items.map((x) => `<li>${ih(x)}</li>`).join("") + "</ul>\n";
});
const css = `
@page { size: A4; margin: 22mm 22mm 20mm; }
body { font-family: "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; color: #161616; font-size: 10.5pt; line-height: 1.68; }
h1.title { text-align: center; font-size: 26pt; margin: 6mm 0 2mm; }
p.subtitle { text-align: center; font-size: 14pt; font-weight: 700; color: #6250d6; margin: 0 0 1.5mm; }
p.en { text-align: center; color: #52514e; margin: 0; }
p.label { text-align: center; color: #52514e; margin: 2mm 0 7mm; padding-bottom: 4mm; border-bottom: 1.5px solid #6250d6; }
h2 { font-size: 15pt; margin: 9mm 0 3mm; break-after: avoid; }
h3 { font-size: 12pt; color: #6250d6; margin: 6mm 0 2mm; break-after: avoid; }
p { margin: 0 0 2.6mm; text-align: justify; }
p.step { margin-top: 3.5mm; break-after: avoid; }
table { width: 100%; border-collapse: collapse; margin: 2mm 0 4mm; font-size: 9.5pt; break-inside: avoid; }
th, td { border: 0.6pt solid #c8c7c2; padding: 1.6mm 2.4mm; text-align: left; vertical-align: top; }
th { background: #ecebfa; }
td:first-child, th:first-child { width: 36%; }
figure { margin: 5mm 0 6mm; text-align: center; break-inside: avoid; }
figure img { width: 100%; }
figcaption { font-size: 9.5pt; margin-top: 2mm; line-height: 1.5; }
figcaption i { color: #52514e; }
code { font-family: Menlo, monospace; font-size: 8.8pt; }
ul { font-size: 9.5pt; padding-left: 5mm; }
`;
fs.writeFileSync(path.join(DIR, NAME + ".html"),
  `<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>닥터SIGN 기술설계서</title><style>${css}</style></head><body>\n${html}</body></html>\n`);

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(path.join(DIR, NAME + ".docx"), buf);
  console.log("wrote", NAME + ".docx", "+", NAME + ".html");
});
