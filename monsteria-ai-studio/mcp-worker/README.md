# Monsteria dedicated MCP endpoint

This Cloudflare Worker gives Monsteria a dedicated, opaque URL shaped like:

`https://monsteria-mcp.<your-workers-subdomain>.workers.dev/mcp/<private-route-id>`

It is an edge gateway to the existing Monsteria FastMCP server. It does not duplicate the Blender engine or create a second job database. MCP requests are streamed through to the existing backend, preserving MCP headers and response bodies.

## Upstream

The repository's Wrangler configuration sets the upstream as a non-secret variable:

`MONSTERIA_MCP_UPSTREAM = "https://monsteria-ai-engine.onrender.com/mcp/mcp/"`

The Worker requires an HTTPS upstream whose path is exactly `/mcp/mcp/` (including the trailing slash). The FastAPI app mounts the FastMCP app at `/mcp`, while FastMCP itself uses its default internal `/mcp` path.

## Cloudflare settings

- `MONSTERIA_MCP_UPSTREAM` — ordinary variable, already defined in `wrangler.toml`.
- `MCP_ROUTE_ID` — required secret. Use a high-entropy value; do not commit it or share it publicly.
- `MONSTERIA_UPSTREAM_TOKEN` — required secret for the currently configured Render backend. It must exactly match the Render service's `MCP_ACCESS_TOKEN`.

Do not put secrets in GitHub files, frontend code, or URL query strings. The Worker route ID is intentionally not stored in this repository.

## Deploy

The GitHub Actions workflow deploys on changes to this directory pushed to `main`, or can be run manually from GitHub Actions. The repository needs these GitHub Actions secrets:

- `CLOUDFLARE_API_TOKEN` — scoped to edit Workers.
- `CLOUDFLARE_ACCOUNT_ID` — your Cloudflare account ID.

The Cloudflare Worker secrets `MCP_ROUTE_ID` and `MONSTERIA_UPSTREAM_TOKEN` are configured separately in Cloudflare. GitHub Actions does not print or generate the private endpoint.

## MCP endpoint and diagnostics

The private MCP endpoint is:

`https://monsteria-mcp.<your-workers-subdomain>.workers.dev/mcp/<the-route-id-you-set>`

A protected diagnostic endpoint is available by appending `/diagnostics` to the private MCP endpoint. It performs an MCP initialize handshake and `tools/list` request, then returns the tool names and count. It reports only stage/status hints on failure and does not return credentials.

`GET /health` returns a minimal public health response. It checks the Worker only; it does not prove that the backend MCP connection works.

## Supported MCP transport

The Worker forwards Streamable HTTP methods `GET`, `POST`, and `DELETE` to the backend `/mcp/mcp/` endpoint. It forwards MCP session/protocol headers and streams the response. It does not cache MCP requests or responses.

## Important boundaries

- This Worker is a secure URL gateway, not the Blender process. Blender jobs continue to run on the existing Monsteria engine.
- ChatGPT must support connecting to a remote custom MCP server on the account/workspace being used. Publishing this Worker does not override client or plan restrictions.
- The backend's own MCP authentication is enabled. Keep the route ID private and rotate it if exposed.
