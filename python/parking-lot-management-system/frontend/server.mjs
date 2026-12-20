import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const port = Number(process.env.PORT ?? 3000);
const backendUrl = new URL(process.env.BACKEND_URL ?? "http://backend:8000");
const distDir = path.join(__dirname, "dist");

const contentTypes = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
};

function proxyApi(request, response) {
  const targetPath = request.url.replace(/^\/api/, "");
  const target = new URL(targetPath || "/", backendUrl);
  const proxyRequest = http.request(
    target,
    {
      method: request.method,
      headers: { ...request.headers, host: target.host },
    },
    (proxyResponse) => {
      response.writeHead(
        proxyResponse.statusCode ?? 502,
        proxyResponse.headers,
      );
      proxyResponse.pipe(response);
    },
  );

  proxyRequest.on("error", () => {
    response.writeHead(502, { "Content-Type": "application/json" });
    response.end(JSON.stringify({ detail: "Backend unavailable" }));
  });
  request.pipe(proxyRequest);
}

function serveStatic(request, response) {
  const pathname = new URL(request.url, "http://localhost").pathname;
  const relativePath = pathname === "/" ? "index.html" : pathname.slice(1);
  let filePath = path.resolve(distDir, relativePath);
  if (!filePath.startsWith(distDir)) {
    response.writeHead(403);
    response.end("Forbidden");
    return;
  }

  fs.stat(filePath, (error, stats) => {
    if (error || !stats.isFile()) {
      filePath = path.join(distDir, "index.html");
    }
    fs.readFile(filePath, (readError, content) => {
      if (readError) {
        response.writeHead(404);
        response.end("Not found");
        return;
      }
      const extension = path.extname(filePath);
      response.writeHead(200, {
        "Content-Type": contentTypes[extension] ?? "application/octet-stream",
      });
      response.end(content);
    });
  });
}

http.createServer((request, response) => {
  if (request.url?.startsWith("/api/")) {
    proxyApi(request, response);
  } else {
    serveStatic(request, response);
  }
}).listen(port, "0.0.0.0", () => {
  console.log(`Frontend listening on port ${port}`);
});
