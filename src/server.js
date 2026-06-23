import { createReadStream } from "node:fs";
import { stat } from "node:fs/promises";
import { createServer as createHttpServer } from "node:http";
import { extname, join, normalize, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = fileURLToPath(new URL(".", import.meta.url));
const publicDir = resolve(__dirname, "../public");
const port = Number.parseInt(process.env.PORT ?? "3000", 10);

const inspections = [
  {
    id: "REV-1001",
    asset: "Main production line",
    location: "Building A",
    owner: "Marta Nowak",
    status: "Scheduled",
    dueDate: "2026-07-02",
    checklist: ["Safety guards", "Lubrication", "Sensor calibration"]
  },
  {
    id: "REV-1002",
    asset: "Emergency lighting",
    location: "Warehouse",
    owner: "Piotr Zielinski",
    status: "In progress",
    dueDate: "2026-06-28",
    checklist: ["Battery test", "Fixture inspection", "Exit route coverage"]
  },
  {
    id: "REV-1003",
    asset: "Forklift fleet",
    location: "Logistics yard",
    owner: "Anna Kowalska",
    status: "Completed",
    dueDate: "2026-06-20",
    checklist: ["Brake test", "Hydraulics", "Operator notes"]
  }
];

const contentTypes = {
  ".css": "text/css; charset=utf-8",
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml"
};

function sendJson(response, statusCode, payload) {
  const body = JSON.stringify(payload);

  response.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8",
    "Content-Length": Buffer.byteLength(body)
  });
  response.end(body);
}

function sendNotFound(response) {
  sendJson(response, 404, { error: "Not found" });
}

async function sendStaticFile(request, response) {
  const url = new URL(request.url ?? "/", "http://localhost");
  const pathname = url.pathname === "/" ? "/index.html" : url.pathname;
  const decodedPath = decodeURIComponent(pathname);
  const filePath = normalize(join(publicDir, decodedPath));
  const relativePath = relative(publicDir, filePath);

  if (relativePath.startsWith("..")) {
    sendNotFound(response);
    return;
  }

  try {
    const fileStat = await stat(filePath);

    if (!fileStat.isFile()) {
      sendNotFound(response);
      return;
    }

    response.writeHead(200, {
      "Content-Type": contentTypes[extname(filePath)] ?? "application/octet-stream",
      "Content-Length": fileStat.size
    });
    createReadStream(filePath).pipe(response);
  } catch (error) {
    if (error.code === "ENOENT") {
      sendNotFound(response);
      return;
    }

    sendJson(response, 500, { error: "Unable to load file" });
  }
}

export function createServer() {
  return createHttpServer(async (request, response) => {
    const url = new URL(request.url ?? "/", "http://localhost");

    if (url.pathname === "/health") {
      sendJson(response, 200, { status: "ok" });
      return;
    }

    if (url.pathname === "/api/inspections") {
      sendJson(response, 200, { inspections });
      return;
    }

    if (request.method !== "GET" && request.method !== "HEAD") {
      sendJson(response, 405, { error: "Method not allowed" });
      return;
    }

    await sendStaticFile(request, response);
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  createServer().listen(port, () => {
    console.log(`Inspection app is running at http://localhost:${port}`);
  });
}
