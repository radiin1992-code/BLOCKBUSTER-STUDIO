# Connect ChatGPT to Monsteria 3D Studio

Monsteria exposes a Streamable HTTP MCP server from the backend.

## Server details

- MCP endpoint: `https://monsteria-ai-engine.onrender.com/mcp`
- Transport: Streamable HTTP
- Authentication: HTTP Bearer token
- Render environment variable: `MCP_ACCESS_TOKEN`

Set a long, unique random value for `MCP_ACCESS_TOKEN` in the **backend web service** on Render. Treat it as a password. Configure the MCP client with the same value as its Bearer token. Never commit the token, paste it into source code, or share it in a public chat.

After changing backend environment variables, wait for the Render deployment to become live. The server's `get_mcp_connection_info` tool reports whether a bearer token is configured, without revealing the token.

## ChatGPT MCP client

Add a custom MCP connector/server using the endpoint above and the Streamable HTTP transport. When the client asks for authentication, select Bearer token and enter the exact value stored in Render as `MCP_ACCESS_TOKEN`. The client must support Streamable HTTP MCP.

## Recommended model-building workflow

1. `create_model` — generate a Blender-backed model from a natural-language brief.
2. `get_build_status` — poll the returned job ID until the status is `completed`.
3. `inspect_asset` — inspect real object names, mesh counts, materials and bounds.
4. `edit_mesh` or `revise_asset` — make validated geometry/material/modifier/UV edits as a new revision.
5. `export_asset` — retrieve the model, native Blender source and Roblox package download URLs when available.

Other tools include `generate_roblox_asset`, `generate_creature`, `inspect_mesh_vertices`, `inspect_mesh_faces`, `inspect_mesh_edges`, `author_keyframe_animation`, `create_custom_animation`, `list_assets`, `get_roblox_bridge_token`, and `monsteria_status`.

## Important current boundaries

- Model creation and edits run in the Blender backend as asynchronous jobs. The MCP tools do not currently manipulate an already-open live viewport in real time.
- The result is returned to ChatGPT as job information and download URLs; use the downloaded GLB/FBX or Roblox package to bring it into another editor.
- Geometry generation is Blender-backed and procedural. It is not unrestricted text-to-3D sculpting; inspect and revise complex designs.
- Each MCP session has its own private build history. A new MCP session may not see jobs from a previous session.
- Roblox Bridge import and animation playback should be tested in the target Studio/RuStudio environment before relying on them in a published game.

## Troubleshooting

- `401 Unauthorized`: verify the connector's Bearer token exactly matches Render's `MCP_ACCESS_TOKEN`.
- `502` or engine unavailable: check the Render backend service and its deployment logs.
- Tool list missing: confirm the client supports Streamable HTTP MCP and uses the `/mcp` endpoint, not the website root.
- Build queued for a long time: call `get_build_status` and check backend logs; Blender jobs are asynchronous.
