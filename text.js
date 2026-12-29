const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const md = require("markdown-it")({ html: false });
const root = process.argv[2];
const file = path.join(root, "Metadata/manifest.json");
const manifest = JSON.parse(fs.readFileSync(file, "utf8"));
const hash = (text) => crypto.createHash("sha256").update(text).digest("hex");
function textOf(tokens) {
  let result = "";
  for (const t of tokens) {
    if (t.type === "inline") result += textOf(t.children);
    if (
      ["text", "code_inline", "code_block", "fence", "image"].includes(t.type)
    )
      result += t.content;
    if (
      [
        "softbreak",
        "hardbreak",
        "tr_close",
        "heading_close",
        "code_block",
        "fence",
      ].includes(t.type)
    )
      result += "\n";
    if (["th_close", "td_close"].includes(t.type)) result += " ";
    if (t.type === "paragraph_close") result += "\n\n";
  }
  return result;
}
fs.mkdirSync(path.join(root, "Metadata/text"), { recursive: true });
for (const item of manifest.items) {
  const source = fs.readFileSync(path.join(root, item.path), "utf8");
  if (!Number.isInteger(item.wordpress_id) || hash(source) !== item.sha256)
    throw Error("Unexpected note or modified source");
  const body = source
    .split("<!-- archive-navigation -->")[0]
    .replace(/^---\n[\s\S]*?\n---\n/, "")
    .trim();
  const plain = textOf(md.parse(body, {}))
    .replace(/\n{3,}/g, "\n\n")
    .trim();
  item.text_path = "Metadata/text/" + item.wordpress_id + ".txt";
  item.text_sha256 = hash(plain);
  fs.writeFileSync(path.join(root, item.text_path), plain);
}
fs.writeFileSync(file, JSON.stringify(manifest, null, 2) + "\n");
