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

## Pair ChatGPT with the live Monsteria viewport

1. Add the MCP server to ChatGPT using the endpoint and Bearer token above.
2. In ChatGPT, call `connect_studio`. It returns a one-time pairing code valid for 10 minutes.
3. Open Monsteria 3D Studio, go to **Build with AI → Connect ChatGPT**, enter the code, and tap **Pair ChatGPT**.
4. Ask ChatGPT to create a model. After its Blender build completes, ChatGPT calls `load_asset_into_studio` with that job ID.
5. The paired Monsteria app polls its authenticated inbox and imports the GLB/FBX into the editable Three.js viewport automatically.

The backend uses one private owner workspace per configured `MCP_ACCESS_TOKEN` (the token is never exposed by the tools). This is intentional for a single-owner RADIN STUDIO deployment and keeps build jobs, downloads and the paired live viewport in the same workspace across MCP requests. Anyone who obtains that bearer token can access that same workspace, so do not share it. The one-time pairing code links the open app to this private workspace. Reconnect by generating a new code if the app storage or backend pairing data is reset.

## Recommended model-building workflow

1. `create_model` — generate a Blender-backed model from a natural-language brief.
2. `get_build_status` — poll the returned job ID until the status is `completed`.
3. `inspect_asset` — inspect real object names, mesh counts, materials and bounds.
4. `edit_mesh` or `revise_asset` — make validated geometry/material/modifier/UV edits as a new revision.
5. `export_asset` — retrieve the model, native Blender source and Roblox package download URLs when available.

### Live scene controls

After pairing, ChatGPT can use these tools against the open viewport:

- `inspect_studio_scene` — read the live object tree, transforms, visibility, mesh materials and camera.
- `get_studio_command_status` — check the success/failure receipt for a command that is still pending.
- `build_studio_scene` — queue up to 30 ordered viewport operations in one MCP call to assemble multi-part props and blockouts; returns per-command IDs and reports partial failures without hiding already queued operations.
- `build_studio_scene` — queue up to 30 ordered viewport operations in one MCP call to assemble multi-part props and blockouts; returns per-command IDs and reports partial failures without hiding already queued operations.
- `edit_studio_scene` with `create_primitive` — add supported mesh primitives directly to the editable model.
- `inspect_live_studio_mesh` — export and inspect the actual open scene, including exact vertex, face and edge indices for a selected mesh.
- `edit_live_studio_mesh` — export the open scene, run real Blender topology/modifier/UV/material edits, and optionally import the revised model back into the viewport.
- `transform_object`, `rename_object`, `duplicate_object`, `delete_object`, and `set_visibility` — manage an object by its exact name from the inspector.
- `set_material` — update mesh material color, roughness, metalness, opacity and transparency.
- `set_camera` and `set_lighting` — adjust the active viewport camera and key/ambient lighting.
- `export_studio_scene` — serialize the live editable viewport as a GLB and save it as a Monsteria asset; use the returned job ID with `get_asset_download_info`.

The Monsteria app publishes a compact scene summary while paired. Commands are queued by the backend and executed by the open app on its next inbox poll. The app acknowledges each successfully handled command and stores a bounded execution result (success or failure) for MCP to read. The MCP edit tools wait briefly for this result before returning. Failed asset downloads remain queued for retry, and locally recorded command IDs prevent accidental duplicate execution if acknowledgement needs to be retried. Keep Monsteria open while issuing live scene commands. These controls affect the current in-memory viewport scene; persistent project saving and full Blender modifier/UV editing of that live scene are separate capabilities and are not implied by this bridge.

Other tools include `generate_roblox_asset`, `generate_creature`, `inspect_mesh_vertices`, `inspect_mesh_faces`, `inspect_mesh_edges`, `author_keyframe_animation`, `create_custom_animation`, `list_assets`, `get_roblox_bridge_token`, and `monsteria_status`.

## Important current boundaries

- The paired app must remain open and online for live viewport commands. Commands are delivered through a short-polling inbox and execute in the app's current in-memory scene.
- Direct viewport commands support primitive creation, object transforms/rename/duplicate/delete/visibility, material adjustments, camera and lighting controls, scene inspection, and GLB export. For advanced edits, `inspect_live_studio_mesh` exports the current scene and exposes exact mesh topology; `edit_live_studio_mesh` performs supported Blender topology, modifier, UV and material operations on that exported revision, then imports GLB/FBX back into the viewport. This is a Blender round-trip, not a live interactive modifier stack or arbitrary sculpting session.
- Blender-backed model creation and advanced mesh revisions remain asynchronous jobs. Procedural geometry is not unrestricted text-to-3D sculpting; inspect and revise complex designs.
- Pairing, inbox, jobs and local asset metadata currently use the backend service filesystem; S3-compatible storage is not configured. Render's filesystem is ephemeral by default, so these records and local files can be lost on restart/redeploy. The current backend is on Render's free plan and has no persistent disk attached; Render persistent disks require a supported paid service. Do not assume `MONSTERIA_DATA` alone makes storage durable. Durable storage requires either a supported paid persistent disk mounted at the configured `MONSTERIA_DATA` path or configured S3-compatible storage. No plan upgrade or paid storage has been applied.
- Each MCP session has its own private build history. A new MCP session may not see jobs from a previous session.
- Roblox Bridge import and animation playback should be tested in the target Studio/RuStudio environment before relying on them in a published game.

## Troubleshooting

- `401 Unauthorized`: verify the connector's Bearer token exactly matches Render's `MCP_ACCESS_TOKEN`.
- `502` or engine unavailable: check the Render backend service and its deployment logs.
- Tool list missing: confirm the client supports Streamable HTTP MCP and uses the `/mcp` endpoint, not the website root.
- Build queued for a long time: call `get_build_status` and check backend logs; Blender jobs are asynchronous.
