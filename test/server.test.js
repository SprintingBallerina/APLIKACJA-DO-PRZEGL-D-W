import assert from "node:assert/strict";
import { before, after, describe, it } from "node:test";
import { createServer } from "../src/server.js";

let server;
let baseUrl;

before(async () => {
  server = createServer();

  await new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      baseUrl = `http://127.0.0.1:${port}`;
      resolve();
    });
  });
});

after(async () => {
  await new Promise((resolve, reject) => {
    server.close((error) => {
      if (error) {
        reject(error);
        return;
      }

      resolve();
    });
  });
});

describe("inspection app server", () => {
  it("responds to health checks", async () => {
    const response = await fetch(`${baseUrl}/health`);

    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), { status: "ok" });
  });

  it("serves the sample inspection API", async () => {
    const response = await fetch(`${baseUrl}/api/inspections`);
    const payload = await response.json();

    assert.equal(response.status, 200);
    assert.equal(payload.inspections.length, 3);
    assert.equal(payload.inspections[0].id, "REV-1001");
  });

  it("serves the browser application", async () => {
    const response = await fetch(`${baseUrl}/`);
    const body = await response.text();

    assert.equal(response.status, 200);
    assert.match(body, /Inspection review dashboard/);
    assert.match(response.headers.get("content-type"), /text\/html/);
  });
});
