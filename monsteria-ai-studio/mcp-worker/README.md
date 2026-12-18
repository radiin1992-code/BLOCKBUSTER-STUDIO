# Monsteria dedicated MCP endpoint

This Cloudflare Worker gives Monsteria a dedicated, opaque URL shaped like:

`https://monsteria-mcp.<your-workers-subdomain>.workers.dev/mcp/<private-route-id>`

It is an edge gateway to the existing Monsteria FastMCP server. It does not duplicate the Blender engine or create a second job database. MCP requests are streamed through to the existing backend, preserving MCP headers and response bodies.

## Upstream

The repository's Wrangler configuration sets the upstream as a non-secret variable:

`MONSTERIA_MCP_UPSTREAM = "https://monsteria-ai-engine.onrender.com/mcp"`

The Worker requires an HTTPS upstream whose path is exactly `/mcp`.

## Configure and deploy

The Worker uses these Cloudflare settings:

- `MONSTERIA_MCP_UPSTREAM` — ordinary variable, already defined in `wrangler.toml`.
- `MCP_ROUTE_ID` — required secret. Generate a high-entropy value locally; do not commit it or share it publicly.
- `MONSTERIA_UPSTREAM_TOKEN` — optional secret. Set this only if the Render backend has `MCP_ACCESS_TOKEN` configured, and use the same value.

To generate a 64-character route ID locally with Wrangler/Node available:

```sh
node -e "console.log(require('node:crypto').randomBytes(32).toString('hex'))"
npx wrangler secret put MCP_ROUTE_ID
```

When prompted, paste the generated value. Do not put secrets in GitHub files, frontend code, or URL query strings.

If the backend requires `MCP_ACCESS_TOKEN`, also run:

```sh
npx wrangler secret put MONSTERIA_UPSTREAM_TOKEN
```

If the backend does not have `MCP_ACCESS_TOKEN`, leave `MONSTERIA_UPSTREAM_TOKEN` unset.

After deployment, the private endpoint is:

`https://monsteria-mcp.<your-workers-subdomain>.workers.dev/mcp/<the-route-id-you-set>`

The route ID is intentionally not stored in this repository. Keep the final endpoint private and rotate it if exposed.

## GitHub Actions deployment

The workflow at `.github/workflows/deploy-monsteria-mcp-worker.yml` deploys this Worker after changes to the Worker directory are pushed to `main`, or when manually dispatched. GitHub Actions requires these repository secrets:

- `CLOUDFLARE_API_TOKEN` — scoped to edit Workers.
- `CLOUDFLARE_ACCOUNT_ID` — your Cloudflare account ID.

The Cloudflare Worker secret `MCP_ROUTE_ID` (and `MONSTERIA_UPSTREAM_TOKEN`, if needed) must be configured separately in Cloudflare. GitHub Actions does not print or generate the private endpoint.

## Supported MCP transport

The Worker forwards Streamable HTTP methods `GET`, `POST`, and `DELETE` to the backend `/mcp` endpoint. It forwards MCP session/protocol headers and streams the response. It does not cache MCP requests or responses.

## Health check

`GET /health` returns a minimal service health response. It does not expose the private MCP route or upstream credentials.

## Important boundaries

- This Worker is a secure URL gateway, not the Blender process. Blender jobs continue to run on the existing Monsteria engine.
- ChatGPT must support connecting to a remote custom MCP server on the account/workspace being used. Publishing this Worker does not override client or plan restrictions.
- The backend's own MCP authentication remains enabled when `MCP_ACCESS_TOKEN` is set.
- Do not use this as a public unauthenticated endpoint. Keep the route ID secret and configure the upstream token whenever backend authentication is enabled.
