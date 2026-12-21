# Monsteria MCP Edge

This Cloudflare Worker is the private, stateless HTTP gateway between ChatGPT-compatible MCP clients and the existing Monsteria Blender-backed engine.

## Architecture

`MCP client -> Cloudflare Worker (monsteria-mcp) -> Render Monsteria engine (/mcp/mcp)`

The Worker forwards Streamable HTTP requests directly to Render. It does **not** use Durable Objects and does not create a second job database. Blender generation, asset jobs, revisions, animation and Roblox exports remain in the existing Monsteria engine.

## Live Worker

- Worker: `monsteria-mcp`
- Base: `https://monsteria-mcp.radiin1992.workers.dev`
- Public liveness: `GET /health`
- Private MCP route: `/mcp/<private-route-id>`
- Protected diagnostics: `/mcp/<private-route-id>/diagnostics`

The private route ID is a credential stored only as the Cloudflare Worker secret `MCP_ROUTE_ID`. Do not commit it or paste it into public documentation. The full MCP URL is the base URL plus `/mcp/` and that secret value.

## Required Cloudflare bindings

- `MCP_ROUTE_ID` — secret text, 32–128 URL-safe characters. Protects the public MCP route.
- `MONSTERIA_UPSTREAM_TOKEN` — secret text matching the Render service's `MCP_ACCESS_TOKEN`.
- `MONSTERIA_MCP_UPSTREAM` — plain-text HTTPS URL. Current value: `https://monsteria-ai-engine.onrender.com/mcp/mcp` (no trailing slash).

The Worker injects the Render bearer token server-side. The client does not need the Render token. When a client offers a separate authentication selector, use its no-extra-auth mode because the private URL path itself is the access credential; do not put the Render token in the URL or client settings.

## Routes

- `GET /` — safe service discovery: product name, transport, route pattern and whether Durable Objects are used. It never returns the private route ID.
- `GET /health` — lightweight Worker health and configuration-presence checks. It does not contact the Render engine.
- `POST /mcp/<private-route-id>` — MCP JSON-RPC requests.
- `GET /mcp/<private-route-id>` — MCP server-to-client stream when supported by the upstream.
- `DELETE /mcp/<private-route-id>` — closes an upstream MCP session when supported.
- `GET /mcp/<private-route-id>/diagnostics` — performs MCP initialize + tools/list and returns tool names/count. It is protected by the same private route ID.

## Diagnostics

Open the protected diagnostics route using the private route ID. A successful response contains `ok: true`, `mcp_connected: true`, and the available tool names/count. A failed response reports the handshake stage and upstream HTTP status when available. Diagnostics does not reveal either secret.

## Deploy

The GitHub Actions workflow `.github/workflows/deploy-monsteria-mcp-worker.yml` deploys this directory on pushes to `main`. It requires GitHub Actions secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.

Run `npm run check` in this directory before deployment.

## Security

Treat the private route ID like a password. Rotate it if it has been exposed. Keep `MCP_ROUTE_ID`, `MONSTERIA_UPSTREAM_TOKEN`, and the Render `MCP_ACCESS_TOKEN` out of source control, screenshots and public messages.
