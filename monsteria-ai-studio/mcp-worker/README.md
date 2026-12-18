# Monsteria dedicated MCP endpoint

This Cloudflare Worker gives Monsteria a dedicated, opaque URL shaped like:

`https://monsteria-mcp.<your-workers-subdomain>.workers.dev/mcp/<private-route-id>`

It is an edge gateway to the existing Monsteria FastMCP server. It does not duplicate the Blender engine or create a second job database. MCP requests are streamed through to the existing backend, preserving MCP headers and response bodies.

## Upstream

Default upstream:
`https://monsteria-ai-engine.onrender.com/mcp`

The Worker requires an HTTPS upstream whose path is exactly `/mcp`.

## Configure and deploy

Run these commands from this directory:

```sh
npm install
npm run check
npx wrangler login
npx wrangler deploy
```

Set the route secret and upstream as Worker secrets/variables. Generate a high-entropy route ID locally (do not commit it):

```sh
node -e "console.log(require('node:crypto').randomBytes(32).toString('hex'))"
npx wrangler secret put MCP_ROUTE_ID
```

When prompted, paste the generated 64-character value. Then set the upstream:

```sh
npx wrangler secret put MONSTERIA_MCP_UPSTREAM
```

Paste:
`https://monsteria-ai-engine.onrender.com/mcp`

If the Render backend has `MCP_ACCESS_TOKEN` configured, also set the same value as a Worker secret:

```sh
npx wrangler secret put MONSTERIA_UPSTREAM_TOKEN
```

If the Render backend has no `MCP_ACCESS_TOKEN`, leave `MONSTERIA_UPSTREAM_TOKEN` unset. Do not put secrets in GitHub files, frontend code, or the URL query string.

After deployment, the private endpoint is:

`https://monsteria-mcp.<your-workers-subdomain>.workers.dev/mcp/<the-route-id-you-set>`

The route ID is intentionally not stored in this repository. Keep the final endpoint private and rotate `MCP_ROUTE_ID` if it is exposed.

## GitHub Actions deployment

The workflow at `.github/workflows/deploy-monsteria-mcp-worker.yml` deploys this Worker after the feature is merged to `main`. Add these GitHub repository Actions secrets first:

- `CLOUDFLARE_API_TOKEN` — scoped to edit Workers.
- `CLOUDFLARE_ACCOUNT_ID` — your Cloudflare account ID.

The Worker secrets `MCP_ROUTE_ID`, `MONSTERIA_MCP_UPSTREAM`, and (when applicable) `MONSTERIA_UPSTREAM_TOKEN` must still be configured in Cloudflare. GitHub Actions does not print or generate the private endpoint.

## Supported MCP transport

The Worker forwards Streamable HTTP methods `GET`, `POST`, and `DELETE` to the backend `/mcp` endpoint. It forwards MCP session/protocol headers and streams the backend response. It does not cache MCP requests or responses.

## Health check

`GET /health` returns a minimal service health response. It does not expose the private MCP route or upstream credentials.

## Important boundaries

- This Worker is a secure URL gateway, not the Blender process. Blender jobs continue to run on the existing Monsteria engine.
- ChatGPT must support connecting to a remote custom MCP server on the account/workspace being used. Publishing this Worker does not override client or plan restrictions.
- The backend's own MCP authentication remains enabled when `MCP_ACCESS_TOKEN` is set.
- Do not use this as a public unauthenticated endpoint. Keep the route ID secret and configure the upstream token whenever backend authentication is enabled.
