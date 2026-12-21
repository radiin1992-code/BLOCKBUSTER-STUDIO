const ALLOWED_METHODS = new Set(["GET", "POST", "DELETE", "OPTIONS"]);

function json(body, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
}

function constantTimeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

async function parseMcpResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) return await response.json();
  const raw = await response.text();
  for (const event of raw.split(/\r?\n\r?\n/).reverse()) {
    const data = event.split(/\r?\n/).filter((line) => line.startsWith("data:")).map((line) => line.slice(5).trim()).join("\n");
    if (data) { try { return JSON.parse(data); } catch {} }
  }
  try { return JSON.parse(raw); } catch { return { parseError: true }; }
}

async function runDiagnostics(upstreamUrl, token) {
  const baseHeaders = { accept: "application/json, text/event-stream", "content-type": "application/json", "cache-control": "no-store" };
  if (token) baseHeaders.authorization = `Bearer ${token}`;

  const initResponse = await fetch(upstreamUrl, {
    method: "POST",
    headers: baseHeaders,
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "Monsteria-Edge-Diagnostics", version: "1.0.0" } } }),
    redirect: "manual",
  });
  if (!initResponse.ok) {
    const location = initResponse.headers.get("location");
    let redirectTo = null;
    if (location && (initResponse.status === 301 || initResponse.status === 302 || initResponse.status === 303 || initResponse.status === 307 || initResponse.status === 308)) {
      try {
        const target = new URL(location, upstreamUrl);
        redirectTo = target.origin + target.pathname;
      } catch {}
    }
    return {
      ok: false, stage: "initialize", upstream_status: initResponse.status,
      redirect_to: redirectTo,
      hint: initResponse.status === 401 ? "Backend authentication rejected the Worker token. Check MONSTERIA_UPSTREAM_TOKEN against Render MCP_ACCESS_TOKEN." : redirectTo ? "The backend redirected the MCP request. Use redirect_to to identify its canonical endpoint." : "The backend did not accept the MCP initialize request. Check the upstream path and backend response.",
    };
  }

  const initPayload = await parseMcpResponse(initResponse);
  const protocolVersion = initPayload?.result?.protocolVersion || "2025-06-18";
  const sessionId = initResponse.headers.get("mcp-session-id");
  const sessionHeaders = { ...baseHeaders, "mcp-protocol-version": protocolVersion };
  if (sessionId) sessionHeaders["mcp-session-id"] = sessionId;

  const initialized = await fetch(upstreamUrl, {
    method: "POST", headers: sessionHeaders,
    body: JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }), redirect: "manual",
  });
  if (!initialized.ok && initialized.status !== 202) return {
    ok: false, stage: "initialized_notification", upstream_status: initialized.status,
    hint: "MCP initialize succeeded, but the initialized notification was rejected.",
  };

  const toolsResponse = await fetch(upstreamUrl, {
    method: "POST", headers: sessionHeaders,
    body: JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list" }), redirect: "manual",
  });
  if (!toolsResponse.ok) return {
    ok: false, stage: "tools_list", upstream_status: toolsResponse.status,
    hint: "MCP connected, but listing tools failed.",
  };

  const toolsPayload = await parseMcpResponse(toolsResponse);
  const tools = toolsPayload?.result?.tools;
  if (!Array.isArray(tools)) return {
    ok: false, stage: "tools_list_parse", upstream_status: toolsResponse.status,
    hint: "The backend answered, but tools/list was not in the expected MCP format.",
  };

  return {
    ok: true, service: "Monsteria 3D Studio", mcp_connected: true,
    tools_count: tools.length, tools: tools.map((tool) => tool.name).filter(Boolean),
    protocol_version: protocolVersion, session_mode: sessionId ? "stateful" : "stateless",
  };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/") return json({
      service: "Monsteria 3D Studio MCP",
      status: "online",
      transport: "MCP Streamable HTTP",
      endpoint: "/mcp/<private-route-id>",
      diagnostics: "/mcp/<private-route-id>/diagnostics",
      health: "/health",
      authentication: "private route token; upstream bearer token stays server-side",
      durable_objects: false,
    });
    if (url.pathname === "/health") return json({
      service: "Monsteria MCP Edge",
      status: "ok",
      upstream_configured: Boolean(String(env.MONSTERIA_MCP_UPSTREAM || "").trim()),
      route_configured: /^[A-Za-z0-9_-]{32,128}$/.test(String(env.MCP_ROUTE_ID || "")),
      durable_objects: false,
    });
    if (!ALLOWED_METHODS.has(request.method)) return json({ error: "Method not allowed" }, 405);

    const routeId = String(env.MCP_ROUTE_ID || "");
    if (!/^[A-Za-z0-9_-]{32,128}$/.test(routeId)) return json({ error: "MCP route is not configured" }, 503);

    const expectedPath = `/mcp/${routeId}`;
    const diagnosticsPath = `${expectedPath}/diagnostics`;
    const isDiagnostics = url.pathname === diagnosticsPath;
    if (!constantTimeEqual(url.pathname, expectedPath) && !constantTimeEqual(url.pathname, diagnosticsPath)) return json({ error: "Not found" }, 404);

    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: {
      "access-control-allow-methods": "GET, POST, DELETE, OPTIONS",
      "access-control-allow-headers": "authorization, content-type, mcp-session-id, mcp-protocol-version, last-event-id",
      "access-control-max-age": "600", "cache-control": "no-store",
    } });

    const upstream = String(env.MONSTERIA_MCP_UPSTREAM || "").trim();
    if (!upstream.startsWith("https://")) return json({ error: "Upstream MCP URL must be configured with HTTPS" }, 503);
    let upstreamUrl;
    try { upstreamUrl = new URL(upstream); } catch { return json({ error: "Invalid upstream MCP URL" }, 503); }
    if (upstreamUrl.pathname !== "/mcp/mcp" || upstreamUrl.search || upstreamUrl.hash) return json({ error: "Upstream must point to the Monsteria /mcp endpoint" }, 503);

    const upstreamToken = String(env.MONSTERIA_UPSTREAM_TOKEN || "").trim();
    if (isDiagnostics) {
      if (request.method !== "GET") return json({ error: "Diagnostics only supports GET" }, 405);
      try {
        const result = await runDiagnostics(upstreamUrl.toString(), upstreamToken);
        return json(result, result.ok ? 200 : 502);
      } catch {
        return json({ ok: false, stage: "network", hint: "The Worker could not complete the MCP diagnostic request to the upstream." }, 502);
      }
    }

    const headers = new Headers(request.headers);
    for (const name of ["host", "content-length", "cf-connecting-ip", "x-forwarded-for"]) headers.delete(name);
    headers.set("cache-control", "no-store");
    headers.set("x-monsteria-edge", "cloudflare-worker");
    if (upstreamToken) headers.set("authorization", `Bearer ${upstreamToken}`);
    else headers.delete("authorization");

    try {
      const upstreamResponse = await fetch(upstreamUrl.toString(), {
        method: request.method, headers,
        body: request.method === "GET" || request.method === "HEAD" ? undefined : request.body,
        redirect: "manual",
      });
      const responseHeaders = new Headers(upstreamResponse.headers);
      responseHeaders.set("cache-control", "no-store");
      responseHeaders.delete("set-cookie");
      return new Response(upstreamResponse.body, { status: upstreamResponse.status, statusText: upstreamResponse.statusText, headers: responseHeaders });
    } catch {
      return json({ error: "Monsteria MCP upstream is temporarily unavailable" }, 502);
    }
  },
};
