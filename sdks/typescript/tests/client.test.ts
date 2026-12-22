import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { ApiError, Client } from "../src/index.ts";

function mockFetch(handler: (url: string, init?: RequestInit) => unknown): typeof fetch {
  return (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const body = handler(url, init);
    return new Response(JSON.stringify(body), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }) as typeof fetch;
}

describe("Client", () => {
  it("parses health envelope", async () => {
    const client = new Client({
      baseUrl: "http://sm.test",
      token: "t",
      fetch: mockFetch(() => ({ status: 200, message: "OK", data: { service: "x" } })),
    });
    assert.equal((await client.health()).service, "x");
  });

  it("gets secret value", async () => {
    const client = new Client({
      baseUrl: "http://sm.test",
      token: "t",
      fetch: mockFetch((url) => {
        assert.match(url, /with_value=true/);
        return {
          status: 200,
          message: "OK",
          data: { secret_string: "val" },
        };
      }),
    });
    assert.equal(await client.secrets.get("app/key"), "val");
  });

  it("raises ApiError on 401 envelope", async () => {
    const client = new Client({
      baseUrl: "http://sm.test",
      token: "bad",
      fetch: mockFetch(() => ({
        status: 401,
        message: "Invalid API token",
        data: null,
      })),
    });
    await assert.rejects(() => client.secrets.list(), (err: unknown) => {
      assert.ok(err instanceof ApiError);
      assert.equal(err.status, 401);
      return true;
    });
  });

  it("puts and gets parameters", async () => {
    const client = new Client({
      baseUrl: "http://sm.test",
      token: "t",
      fetch: mockFetch((url, init) => {
        if (init?.method === "PUT") {
          return { status: 200, message: "Parameter saved", data: { name: "/prod/host" } };
        }
        return { status: 200, message: "OK", data: { value: "db.internal" } };
      }),
    });
    await client.parameters.put("/prod/host", "db.internal");
    assert.equal(await client.parameters.get("/prod/host"), "db.internal");
  });
});
