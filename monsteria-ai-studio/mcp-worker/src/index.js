const ALLOWED_METHODS = new Set(["GET", "POST", "DELETE", "OPTIONS"]);

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
    },
  });
}

function constantTimeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) {
    return false;
  }
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === "/health") {
      return json({ service: "Monsteria MCP Edge", status: "ok" });
    }

    if (!ALLOWED_METHODS.has(request.method)) {
      return json({ error: "Method not allowed" }, 405);
    }

    const routeId = String(env.MCP_ROUTE_ID || "");
    if (!/^[A-Za-z0-9_-]{32,128}$/.test(routeId)) {
      return json({ error: "MCP route is not configured" }, 503);
    }

    const expectedPath = `/mcp/${routeId}`;
    if (!constantTimeEqual(url.pathname, expectedPath)) {
      return json({ error: "Not found" }, 404);
    }

    if (request.method === "OPTIONS") {
      return new Response(null, {
        status: 204,
        headers: {
          "access-control-allow-methods": "GET, POST, DELETE, OPTIONS",
          "access-control-allow-headers": "authorization, content-type, mcp-session-id, mcp-protocol-version, last-event-id",
          "access-control-max-age": "600",
          "cache-control": "no-store",
        },
      });
    }

    const upstream = String(env.MONSTERIA_MCP_UPSTREAM || "").trim();
    if (!upstream.startsWith("https://")) {
      return json({ error: "Upstream MCP URL must be configured with HTTPS" }, 503);
    }

    let upstreamUrl;
    try {
      upstreamUrl = new URL(upstream);
    } catch {
      return json({ error: "Invalid upstream MCP URL" }, 503);
    }

    if (upstreamUrl.pathname !== "/mcp" || upstreamUrl.search || upstreamUrl.hash) {
      return json({ error: "Upstream must point to the Monsteria /mcp endpoint" }, 503);
    }

    const headers = new Headers(request.headers);
    headers.delete("host");
    headers.delete("content-length");
    headers.delete("cf-connecting-ip");
    headers.delete("x-forwarded-for");
    headers.set("cache-control", "no-store");
    headers.set("x-monsteria-edge", "cloudflare-worker");

    const upstreamToken = String(env.MONSTERIA_UPSTREAM_TOKEN || "").trim();
    if (upstreamToken) {
      headers.set("authorization", `Bearer ${upstreamToken}`);
    } else {
      headers.delete("authorization");
    }

    try {
      const upstreamResponse = await fetch(upstreamUrl.toString(), {
        method: request.method,
        headers,
        body: request.method === "GET" || request.method === "HEAD" ? undefined : request.body,
        redirect: "manual",
      });

      const responseHeaders = new Headers(upstreamResponse.headers);
      responseHeaders.set("cache-control", "no-store");
      responseHeaders.delete("set-cookie");

      return new Response(upstreamResponse.body, {
        status: upstreamResponse.status,
        statusText: upstreamResponse.statusText,
        headers: responseHeaders,
      });
    } catch {
      return json({ error: "Monsteria MCP upstream is temporarily unavailable" }, 502);
    }
  },
};
