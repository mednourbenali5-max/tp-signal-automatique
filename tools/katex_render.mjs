// Rendu KaTeX cote serveur : lit une liste [{tex, display}] et ecrit le HTML rendu.
// Usage : node tools/katex_render.mjs entree.json sortie.json
import fs from "node:fs";
import katex from "./node_modules/katex/dist/katex.mjs";

const [, , inPath, outPath] = process.argv;
const items = JSON.parse(fs.readFileSync(inPath, "utf8"));
const out = [];
let errors = 0;
for (const { tex, display } of items) {
  try {
    out.push(katex.renderToString(tex, {
      displayMode: !!display,
      throwOnError: true,
      output: "htmlAndMathml",
      strict: "ignore",
      trust: false,
    }));
  } catch (e) {
    errors += 1;
    console.error(`KaTeX : ${e.message}\n  formule : ${tex}`);
    out.push(`<code class="tex-error">${tex}</code>`);
  }
}
fs.writeFileSync(outPath, JSON.stringify(out));
if (errors) {
  console.error(`${errors} formule(s) en erreur`);
  process.exit(1);
}
