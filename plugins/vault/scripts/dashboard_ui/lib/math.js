/** Safe HTML escaping + inline Markdown + offline KaTeX ($...$ and $$...$$) rendering. */

export function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderTex(tex, displayMode) {
  const katex = window.katex;
  if (katex && typeof katex.renderToString === "function") {
    try {
      return katex.renderToString(tex.trim(), {
        displayMode,
        throwOnError: false,
        strict: "ignore",
      });
    } catch {
      // Fallback to escaped raw TeX
    }
  }
  const tag = displayMode ? "div" : "code";
  return `<${tag} class="mono">${escapeHtml(tex)}</${tag}>`;
}

export function renderRichMath(rawText) {
  const text = String(rawText ?? "").trim();
  if (!text) return "";

  const tokens = [];
  const stash = (html) => {
    const idx = tokens.length;
    tokens.push(html);
    return `\u0000M${idx}\u0000`;
  };

  // 1. Extract display math $$...$$ first
  let work = text.replace(/\$\$([\s\S]+?)\$\$/g, (_, expr) => stash(renderTex(expr, true)));

  // 2. Extract inline math $...$ (single line, non-empty, not escaped \$)
  work = work.replace(/(?<!\\)\$(?!\$)([^\n$]+?)(?<!\\)\$(?!\$)/g, (_, expr) =>
    stash(renderTex(expr, false))
  );

  // 3. Extract inline code `...` before HTML escaping
  work = work.replace(/`([^`\n]+)`/g, (_, code) =>
    stash(`<code class="mono">${escapeHtml(code)}</code>`)
  );

  // 4. Escape remaining HTML strictly
  work = escapeHtml(work);

  // 5. Minimal safe Markdown formatting (**bold**, *italic*, wikilinks [[Note|Alias]])
  work = work.replace(/\[\[([^\]|]+)\|([^\]]+)\]\]/g, "$2");
  work = work.replace(/\[\[([^\]]+)\]\]/g, "$1");
  work = work.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
  work = work.replace(/\*([^*\n]+)\*/g, "<em>$1</em>");

  // 6. Paragraphs and line breaks
  const paragraphs = work
    .split(/\n{2,}/)
    .map((p) => `<p>${p.replace(/\n/g, "<br>")}</p>`)
    .join("");

  // 7. Restore stashed KaTeX / code HTML
  return paragraphs.replace(/\u0000M(\d+)\u0000/g, (_, i) => tokens[Number(i)] || "");
}
