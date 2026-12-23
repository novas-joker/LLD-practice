import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";

const port = Number(process.env.PORT ?? 3000);
const distDir = "/app/dist";
const backendUrl = (process.env.BACKEND_URL ?? "http://localhost:8000").replace(/\/$/, "");

const types = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
};

const server = http.createServer(async (request, response) => {
  const pathname = new URL(request.url ?? "/", "http://localhost").pathname;
  if (
    pathname === "/api"
    || pathname.startsWith("/api/")
    || pathname === "/health"
    || pathname.startsWith("/health/")
    || pathname === "/buildings"
    || pathname.startsWith("/buildings/")
    || pathname === "/elevators"
    || pathname.startsWith("/elevators/")
  ) {
    try {
      const target = new URL(request.url ?? "/", backendUrl);
      const upstream = await fetch(target, {
        method: request.method,
        headers: { "content-type": request.headers["content-type"] ?? "application/json" },
        body: request.method === "GET" || request.method === "HEAD" ? undefined : await new Promise((resolve, reject) => {
          const chunks = [];
          request.on("data", (chunk) => chunks.push(chunk));
          request.on("end", () => resolve(Buffer.concat(chunks)));
          request.on("error", reject);
        }),
      });
      response.writeHead(upstream.status, { "content-type": upstream.headers.get("content-type") ?? "application/json" });
      response.end(Buffer.from(await upstream.arrayBuffer()));
    } catch {
      response.writeHead(502, { "content-type": "application/json" });
      response.end(JSON.stringify({ detail: "Backend unavailable" }));
    }
    return;
  }

  const relativePath = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
  const filePath = path.join(distDir, relativePath);

  try {
    const content = await readFile(filePath);
    response.writeHead(200, { "content-type": types[path.extname(filePath)] ?? "application/octet-stream" });
    response.end(content);
  } catch {
    const content = await readFile(path.join(distDir, "index.html"));
    response.writeHead(200, { "content-type": types[".html"] });
    response.end(content);
  }
});

server.listen(port, "0.0.0.0");
