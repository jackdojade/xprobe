/*
 * Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.16.0
 * © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
 *
 * Cloudflare Workers Static Assets entrypoint for xprobe.
 * Serves static .md mirrors when AI agents send `Accept: text/markdown`,
 * while passing normal browser requests directly to static assets (`env.ASSETS`).
 */

const MARKDOWN_ROUTES = new Map([
  ["/", "/index.md"],
  ["/index.html", "/index.md"],
  ["/formats", "/formats/index.md"],
  ["/formats/", "/formats/index.md"],
  ["/formats/index.html", "/formats/index.md"],
  ["/kicad-viewer", "/kicad-viewer/index.md"],
  ["/kicad-viewer/", "/kicad-viewer/index.md"],
  ["/kicad-viewer/index.html", "/kicad-viewer/index.md"],
  ["/odb-ipc2581-viewer", "/odb-ipc2581-viewer/index.md"],
  ["/odb-ipc2581-viewer/", "/odb-ipc2581-viewer/index.md"],
  ["/odb-ipc2581-viewer/index.html", "/odb-ipc2581-viewer/index.md"],
  ["/gerber-viewer", "/gerber-viewer/index.md"],
  ["/gerber-viewer/", "/gerber-viewer/index.md"],
  ["/gerber-viewer/index.html", "/gerber-viewer/index.md"],
  ["/3d-live-ar", "/3d-live-ar/index.md"],
  ["/3d-live-ar/", "/3d-live-ar/index.md"],
  ["/3d-live-ar/index.html", "/3d-live-ar/index.md"],
  ["/faq", "/faq/index.md"],
  ["/faq/", "/faq/index.md"],
  ["/faq/index.html", "/faq/index.md"],
]);

function parseQuality(params) {
  for (const part of params) {
    const trimmed = part.trim().toLowerCase();
    if (trimmed.startsWith("q=")) {
      const val = Number.parseFloat(trimmed.slice(2));
      if (Number.isFinite(val) && val >= 0 && val <= 1) {
        return val;
      }
      return 0;
    }
  }
  return 1;
}

export function prefersMarkdown(acceptHeader) {
  if (!acceptHeader || typeof acceptHeader !== "string") return false;
  let mdQ = -1;
  let htmlQ = -1;
  for (const rawItem of acceptHeader.split(",")) {
    const parts = rawItem.trim().split(";");
    const mime = (parts[0] || "").trim().toLowerCase();
    if (!mime) continue;
    const q = parseQuality(parts.slice(1));
    if (mime === "text/markdown" || mime === "text/x-markdown") {
      if (q > mdQ) mdQ = q;
    } else if (mime === "text/html") {
      if (q > htmlQ) htmlQ = q;
    }
  }
  return mdQ > 0 && mdQ >= htmlQ;
}

export function markdownMirrorPath(pathname) {
  return MARKDOWN_ROUTES.get(pathname) || null;
}

function withVaryAccept(response, contentTypeOverride) {
  const headers = new Headers(response.headers);
  const existingVary = headers.get("Vary");
  if (!existingVary) {
    headers.set("Vary", "Accept");
  } else if (!existingVary.toLowerCase().includes("accept")) {
    headers.set("Vary", `${existingVary}, Accept`);
  }
  if (contentTypeOverride) {
    headers.set("Content-Type", contentTypeOverride);
  }
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

export default {
  async fetch(request, env) {
    if (request.method !== "GET" && request.method !== "HEAD") {
      return env.ASSETS.fetch(request);
    }
    const url = new URL(request.url);
    const mdPath = markdownMirrorPath(url.pathname);
    if (!mdPath) {
      return env.ASSETS.fetch(request);
    }

    if (prefersMarkdown(request.headers.get("Accept"))) {
      const mdUrl = new URL(url.toString());
      mdUrl.pathname = mdPath;
      const mdResp = await env.ASSETS.fetch(
        new Request(mdUrl.toString(), { method: request.method })
      );
      if (mdResp.ok) {
        return withVaryAccept(mdResp, "text/markdown; charset=utf-8");
      }
    }

    const htmlResp = await env.ASSETS.fetch(request);
    return withVaryAccept(htmlResp, null);
  },
};
