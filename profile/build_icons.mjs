// Run once: npm i simple-icons && node profile/build_icons.mjs
// Writes profile/icons.json with {slug: {p: path, h: hex, t: title}} (24x24 viewBox).
import * as si from "simple-icons";
import fs from "fs";
const slugs = `python cplusplus c numpy pandas scikitlearn scipy plotly jupyter mysql googlesheets streamlit
git github docker linux googlecolab postman flask fastapi notion html5 postgresql markdown
pytorch tensorflow keras huggingface langchain claude ollama opencv nvidia googlegemini mongodb kaggle
gmail leetcode codechef geeksforgeeks hackerrank etsy ebay`.split(/\s+/);
const all = Object.values(si).filter(i => i && i.slug);
const out = {};
for (const s of slugs) {
  const i = all.find(x => x.slug === s);
  if (i) out[s] = { p: i.path, h: i.hex, t: i.title }; else console.warn("missing", s);
}
// Simple Icons no longer ships LinkedIn, so this is an original rounded-square "in" mark.
out.linkedin = { t: "LinkedIn", h: "0A66C2", p:
  "M4 2h16a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zM5.4 9.6v8.8h3V9.6zM6.9 5.4a1.6 1.6 0 1 0 0 3.2 1.6 1.6 0 0 0 0-3.2zM10 9.6v8.8h3v-4.7c0-1 .4-1.8 1.4-1.8 1.1 0 1.3.7 1.3 1.8v4.7h3v-5.3c0-2.1-.6-3.7-3-3.7-1.2 0-2.3.5-2.8 1.4V9.6z" };
fs.writeFileSync("profile/icons.json", JSON.stringify(out));
console.log(Object.keys(out).length, "icons");
