const fs = require("node:fs"),
  path = require("node:path");
const root = process.argv[2];
const read = (p) => fs.readFileSync(path.join(root, p), "utf8");
const md = require("markdown-it")({ html: false });
const esc = md.utils.escapeHtml;
const manifest = JSON.parse(read("Metadata/manifest.json"));
const posts = manifest.items.filter((e) => e.public),
  byPath = new Map(posts.map((e) => [e.path, e.wordpress_id]));
function dest(p, u) {
  if (!u || /^(https?:|mailto:|tel:|#)/i.test(u)) return u;
  let file = path.posix.normalize(
    path.posix.join(path.posix.dirname(p), decodeURIComponent(u.split("#")[0])),
  );
  return byPath.has(file)
    ? "#wp-" + byPath.get(file)
    : file.startsWith("Assets/")
      ? encodeURI(file)
      : "#";
}
md.renderer.rules.link_open = (tokens, i, o, env, renderer) => {
  const t = tokens[i];
  t.attrSet("href", dest(env.path, t.attrGet("href")));
  return renderer.renderToken(tokens, i, o);
};
md.renderer.rules.image = (tokens, i, o, env) => {
  const t = tokens[i],
    url = dest(env.path, t.attrGet("src")),
    alt = esc(t.content);
  if (url.startsWith("Assets/")) {
    if (/\.(mp4|mp3)$/i.test(url)) {
      const tag = url.endsWith(".mp3") ? "audio" : "video";
      return (
        "<" +
        tag +
        ' controls preload="metadata" src="' +
        esc(url) +
        '"></' +
        tag +
        ">"
      );
    }
    return '<img loading="lazy" src="' + esc(url) + '" alt="' + alt + '">';
  }
  const id = url.match(/^https:\/\/www\.youtube\.com\/watch\?v=([\w-]{11})$/);
  if (id)
    return (
      '<a href="' +
      esc(url) +
      '"><img loading="lazy" alt="Watch on YouTube" src="https://i.ytimg.com/vi/' +
      id[1] +
      '/hqdefault.jpg"></a>'
    );
  return "";
};
const data = posts.map((p) => {
  const source = read(p.path)
    .split("<!-- archive-navigation -->")[0]
    .replace(/^---\n[\s\S]*?\n---\n/, "");
  return {
    id: p.wordpress_id,
    title: p.title,
    date: p.created || "",
    tags: [...p.categories, ...p.tags],
    cover: p.image || "",
    url: p.source,
    body: md.render(source, { path: p.path }),
  };
});
const template = fs.readFileSync(path.join(__dirname, "viewer.html"), "utf8");
fs.writeFileSync(
  path.join(root, "index.html"),
  template
    .replace("ARCHIVE_DATA", () =>
      JSON.stringify(data).replaceAll("<", "\\u003c"),
    )
    .replaceAll("ARCHIVE_HOST", esc(new URL(manifest.site).hostname)),
);
