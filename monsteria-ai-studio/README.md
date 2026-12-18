# Monsteria AI Studio

A mobile-first Roblox-oriented 3D asset workshop with a Three.js preview and a headless Blender export backend.

## Live services
- App: https://monsteria-ai-studio.onrender.com
- API health: https://monsteria-ai-engine.onrender.com/health
- API docs: https://monsteria-ai-engine.onrender.com/docs

## Current build
- Prompt-driven 3D asset planning with a strict JSON schema, supporting articulated creatures and modular Roblox props.
- Optional OpenAI Responses API planner, configured only on the server.
- Local procedural planner fallback when no API key is configured.
- Blender builds real named mesh components from validated plans; arbitrary model-generated Python is never executed.
- General prop generation includes treasure chests, crowns, houses, trees, furniture, detailed multi-part sports cars, natural terrain landscapes, layered 3D power VFX, potions, fountains and modular decorative props. Vehicles include separate wheel, body, glass, interior, lighting and trim assemblies; environments include sculpted elevation, material zones, boulders, trees, grass and paths. Dense groups are consolidated to stay within Roblox transfer component limits while preserving material groups.
- Standalone power/VFX prompts create a 3D centerpiece with orbiting rings, an energy core, helical filaments, arc branches, floating shards and a ground sigil. The Roblox Bridge adds configured ParticleEmitters and a PointLight from a prompt-derived effects manifest. The effects manifest supports shadow/Bankai, fire, lightning, ice, water, wind, nature, time, gravity, cosmic, light, sonic and arcane power families. Each profile includes layered 3D particle behavior (acceleration, drag, attachment locking, bursts, and color palette), a point light, and a distinct synthesized WAV charge sound. The plugin creates the Roblox effect objects; the WAV must still be uploaded to Roblox and assigned an asset ID before published-game playback.
- Generated creatures receive anatomy-matched armatures (2–8 legs), smooth distance-based per-vertex weights across neighboring bones, per-limb gait animation, and eight clips: Idle, Walk, Run, Fly, Attack, Roar, Jump and Victory. FBX exports bake all actions; GLB exports NLA animation strips.
- Blender smoke tests re-import FBX/GLB exports and validate the expected upper/lower limb-bone counts as well as the rig and animation data.
- FBX, GLB and BLEND exports plus a downloadable Roblox package ZIP containing the selected model export, editable bridge mesh JSON when available, manifest, effects configuration, generated WAV SFX and Roblox import instructions.
- GLB/FBX viewport preview with animation clip selection and asset download.
- One-tap prompt starters for Ant, Bee, Butterfly, Dragon, Spider and Robot.
- API security tests covering anonymous-session requirements, private downloads and strict input validation.
- Recent build history endpoint and UI.
- Per-network build request limits, a two-build concurrency cap, UUID-safe asset routes, and server-side request validation.
- Per-device anonymous session scoping for job status, transfer preparation and recent build history.
- Installable mobile PWA shell.

## Configure durable storage (Cloudflare R2 or any S3-compatible provider)

Create a private object-storage bucket and configure these variables on the `monsteria-ai-engine` Render service. Do not add secrets to GitHub or the browser:

- `S3_BUCKET`: bucket name
- `S3_ENDPOINT_URL`: provider endpoint (for Cloudflare R2: `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`)
- `S3_ACCESS_KEY_ID`: access key ID
- `S3_SECRET_ACCESS_KEY`: secret access key
- `S3_REGION`: use `auto` for Cloudflare R2

When all required values are present, job records, design plans and generated FBX/GLB/BLEND files are copied to object storage. History and downloads can then be served after an instance restart. The local disk remains a temporary cache. The health endpoint reports `persistent_storage_configured`.

## Enable the AI planner
Set `OPENAI_API_KEY` in the Render service environment for `monsteria-ai-engine`. Optionally set `OPENAI_MODEL`; default is `gpt-4.1-mini`. Never place API credentials in frontend code. API usage may incur separate charges and requires an API account with model access.

Without the key, the app remains usable through the local prompt interpreter, but the status will say AI key not set.

## Connect Monsteria to ChatGPT with MCP (not an API key)

Monsteria exposes a remote Model Context Protocol server at:

- MCP endpoint: `https://monsteria-ai-engine.onrender.com/mcp`
- Transport: Streamable HTTP
- Authentication: no-auth when `MCP_ACCESS_TOKEN` is unset; if that environment variable is configured, the MCP endpoint requires `Authorization: Bearer <token>`. Build history is isolated to the MCP session.

Available tools: `get_roblox_bridge_token` (issues a 30-day read-only token for the universal Studio plugin), `get_creature_capabilities`, `list_animation_clips`, `generate_roblox_asset` (creatures and general prop assets), `generate_creature`, `customize_creature` (creates a new asset from exact validated design-plan field changes while preserving the original), `revise_creature` (creates a new revision while preserving the original), `get_build_status`, `get_build_details` (returns the saved structured design plan and build metadata), `list_recent_builds`, `get_asset_download_info` (creates a 15-minute signed download link), `create_custom_animation` (authors a new Blender motion sequence from a natural-language motion brief), `author_keyframe_animation` (authors exact per-frame transforms for named mesh objects or individual rig bones, with local location, rotation and scale), and `monsteria_status`.

The exact-keyframe tool is intended for choreography that should not be inferred from a preset: for example, animate each of four wheels independently, move the chassis along a custom path, open doors at specific frames, or key individual bones for a unique ability animation. All keyframes are written into editable Blender actions and exported as a new asset revision.

### Add the MCP connection to ChatGPT

ChatGPT custom MCP connections must be created from **ChatGPT on the web**, not from the Android/iOS ChatGPT app. Availability also depends on the ChatGPT plan and workspace permissions; OpenAI currently documents full custom MCP support for Business and Enterprise/Edu workspaces. Do not assume a Free account can add this server.

For an eligible account:
1. Open ChatGPT in a desktop web browser.
2. Open **Plugins** → **+** → **Add custom MCP server**.
3. Name it **Monsteria 3D Studio**.
4. Set the public HTTPS server URL to `https://monsteria-ai-engine.onrender.com/mcp`.
5. Choose **No authentication** only if `MCP_ACCESS_TOKEN` is not set on the Render service. If Bearer authentication is enabled, configure the matching supported authentication instead.
6. Review the security warning, create the plugin, then install it.
7. Start a chat and select Monsteria from the app/plugin picker. Ask it to call `get_creature_capabilities` as a connection test before requesting a build.

This MCP server does not require an OpenAI API key. The optional AI planner inside Monsteria is separate and still requires `OPENAI_API_KEY` in Render.

Security note: the MCP endpoint uses per-MCP-session job ownership and network rate limits. Avoid sending sensitive personal information through a public custom MCP connection. Set `MCP_DOWNLOAD_SECRET` as a stable private Render environment variable so signed download links remain valid across service restarts.

## Export native Roblox .rbxm models

Monsteria can export a native Roblox model file through the installed Studio Bridge plugin. The Blender backend does not invent or hand-write Roblox's proprietary binary model format: after importing the generated build, the plugin asks Roblox Studio to save the selected model using its native `Plugin:PromptSaveSelectionAsync()` API.

1. Generate a model and wait until its build status is `completed`.
2. Open Roblox Studio and connect the Monsteria Bridge plugin to the same MCP session.
3. Press **IMPORT** on the completed build.
4. Press **SAVE SELECTED .RBXM** in the Bridge panel.
5. Choose the filename and save location in the Studio save dialog.

The resulting file is a native Roblox model that can be inserted into another place through Studio's model/file insertion workflow. It includes the imported model hierarchy and supported parts, materials, rig/bone data, and VFX instances. WAV audio must still be uploaded separately to Roblox, and temporary animation previews are not published animation assets.

The export uses Roblox's own save/serialization implementation. Compatibility of the save dialog with mobile RuStudio builds must be verified on the target device; if that runtime does not expose the native plugin save dialog, use a Roblox Studio runtime that does. The MCP tool `export_rbxm` checks that the build has a completed Roblox bridge mesh and returns the export steps; it does not pretend the remote Blender server can manufacture a native binary .rbxm by changing a file extension.

## Universal Roblox Studio Bridge

Monsteria now includes a reusable Studio plugin source at `roblox-plugin/MonsteriaBridge.plugin.lua`. It is designed to be installed once in Roblox Studio and reused across different places/projects; it does not add a game-specific script or depend on one place ID.

1. Connect the Monsteria MCP server to ChatGPT and generate a model in that same MCP session.
2. Ask ChatGPT to call `get_roblox_bridge_token`. The tool returns a 30-day read-only token scoped to the current MCP session.
3. Install `roblox-plugin/MonsteriaBridge.plugin.lua` as a local Studio plugin, open the Monsteria Bridge dock widget, paste the token and press **SAVE TOKEN**.
4. Press **REFRESH BUILDS**, then **IMPORT** on a completed build. Alternatively, press **AUTO IMPORT ON** to import new ChatGPT builds into the currently open place as they appear. The plugin creates editable MeshParts in the currently open place and selects the imported Model. It does not publish or save the place automatically.
5. In Studio, enable **Game Settings → Security → Allow HTTP Requests** for the place before connecting the plugin. The plugin uses `HttpService:RequestAsync` to contact Monsteria.

The bridge transfers triangulated mesh geometry, per-face UV coordinates, procedural RGBA texture maps, roughness/metalness PBR maps, object names and material properties. The plugin creates Roblox EditableImages and SurfaceAppearance objects for imported textures/PBR maps. It also reads a per-job effects manifest and creates layered ParticleEmitters and a PointLight on VFX-enabled builds. A dock-widget audio ID field applies a Roblox audio asset ID to the generated Sound and requests a preview after the generated WAV has been uploaded to Creator Dashboard. The backend exports the rig hierarchy plus up to four normalized bone influences per vertex. Creature geometry now receives smooth distance-based vertex weights around neighboring joints, and the plugin builds native Roblox `EditableMesh` bones with `SetVertexBones` / `SetVertexBoneWeights`, then mirrors the hierarchy as Roblox `Bone` instances. The Roblox `EditableMesh` content round-trip was tested in Studio: bone names, vertex bone IDs and weights survived `CreateDataModelContentAsync` and `CreateEditableMeshAsync`. The exporter also samples up to 48 bone-local animation frames per clip. The plugin rebuilds local `KeyframeSequence` objects and temporary Studio-only `rbxtemp://` animation IDs for preview through an `AnimationController`; its dock widget provides per-clip Play and Stop controls. Animation playback on the imported skinned meshes still needs an in-place Play test; these temporary previews are not published Roblox animation assets. Baked Blender texture maps, vehicle driving constraints and game-ready ability scripts are not transferred automatically yet. Each Roblox ZIP package includes a synthesized WAV sound effect; Roblox requires uploading it through Creator Dashboard and assigning its audio asset ID in the plugin before it can play in a published game. Mesh generation uses Roblox EditableMesh APIs; Studio/plugin permissions and platform mesh limits apply. The bridge token is read-only and can list/import assets generated in the paired ChatGPT MCP session; it cannot edit the project or publish it. The Roblox package ZIP is also available from the web app build history and the MCP download-info tool. Tokens expire after 30 days.

This is a universal plugin architecture, not a hard-coded connection to a single game. The Android RuStudio project documents plugin support and an **Import Plugin → From GitHub Link** flow. The raw source URL is:

`https://raw.githubusercontent.com/radiin1992-code/BLOCKBUSTER-STUDIO/main/monsteria-ai-studio/roblox-plugin/MonsteriaBridge.plugin.lua`

After importing it, open the **Monsteria Bridge** widget, paste the 30-day bridge token and connect. Enable **Game Settings → Security → Allow HTTP Requests** for the place; without this, the bridge cannot contact the Monsteria API. The plugin now displays an explicit permission error instead of a generic request failure.

**Android RuStudio API smoke check (2026-12-17):** In an active Android RuStudio runtime, the following APIs/classes were present: `AssetService:CreateEditableMesh`, `CreateEditableImage`, `CreateDataModelContentAsync`, `CreateMeshPartAsync`, `CreateSurfaceAppearanceAsync`, `Content.fromObject`, `EditableMesh:AddVertex`, `AddTriangle`, `SetFaceUVs`, `SetVertexBones`, `SetVertexBoneWeights`, `EditableImage:WritePixelsBuffer`, `Bone`, `SurfaceAppearance`, and `AnimationController`. The current bridge source also compiled successfully with RuStudio's Luau compiler. This is a useful compatibility pass, but it is not an end-to-end proof of the complete bridge. In the tested place, `HttpService.HttpEnabled` was **false**, so network import was blocked until the user enables it. Full texture, skinning and animation playback should still be verified after installing the plugin and enabling HTTP.

The RuStudio cloud relay also has public open reports for a failed MCP handshake and an HTTP 402 relay deployment error; these are upstream relay issues, separate from the Monsteria API. See [issue #69](https://github.com/GoyDevv/Rustudio-Android/issues/69) and [issue #62](https://github.com/GoyDevv/Rustudio-Android/issues/62). This ChatGPT session already has direct Studio tools available for the connected RuStudio window, so supported Studio edits can be performed here without relying on that external relay.

## API
- `GET /health`
- `POST /api/jobs` with `prompt`, `detail`, `format`
- `GET /api/jobs/{job_id}`
- `GET /api/assets/{asset_id}/download`
- `POST /api/rustudio/prepare` (legacy manifest only; not a live import)
- `GET /api/roblox/bridge/jobs` (read-only, bridge-token scoped)
- `GET /api/roblox/bridge/jobs/{job_id}/mesh` (generated EditableMesh-compatible geometry)
- `GET /api/roblox/bridge/jobs/{job_id}/effects` (prompt-derived VFX layers and sound package metadata)
- `GET /api/assets/{job_id}/package` (downloadable Roblox package ZIP)
- Send the `X-Monsteria-Owner` UUID header with job, history, download and transfer requests. The browser creates an anonymous device session; this is not a full account/login system.

## Current deployment settings
- The deployed API is currently running without `OPENAI_API_KEY`, so prompt planning uses the local rule-based fallback.
- Set `OPENAI_API_KEY` as a private Render environment variable to enable the optional Responses API planner. Do not put it in the browser or commit it to GitHub.

## Current creature animation pack
Every newly generated creature now includes eight named actions: `Monsteria_Idle`, `Monsteria_Walk`, `Monsteria_Run`, `Monsteria_Fly`, `Monsteria_Attack`, `Monsteria_Roar`, `Monsteria_Jump`, and `Monsteria_Victory`. The actions animate the creature armature and are included in FBX/GLB/BLEND exports. The MCP tools `get_creature_capabilities` and `list_animation_clips` expose this capability to ChatGPT.

## Important limitations
This is an early production prototype, not a full Blender replacement. The generator now supports procedural creature meshes and a growing catalog of modular 3D props; it does not yet support unrestricted arbitrary text-to-mesh or image-to-3D generation. MCP revisions regenerate a new asset from the original brief plus the requested changes; they do not perform destructive in-place topology edits on the source asset. The web editor provides local scene transforms, material editing, and a vertex-based sculpt brush. Persistent Blender revisions support whole-mesh transforms, PBR material settings, indexed vertex offsets, radial vertex-region deformation, face extrusion/inset, edge extrusion and edge bevel. The MCP `edit_creature_mesh` tool exposes these validated revision operations; the original asset remains intact. The app does not yet provide unrestricted arbitrary object modeling, retopology, full texture painting/baking workflows, a full animation editor, collaborative editing, automatic audio publishing, vehicle physics/drive scripts, or a direct native RuStudio importer. Native weighted skinning is exported through the bridge. Desktop Studio API tests passed; the exact plugin's Android RuStudio weighted-skinning and playback path still needs on-device verification. Generic prop designs are assembled from procedural Blender mesh components and unusual shapes may require manual refinement.

The worker still runs in an in-process thread; object storage now persists job records, design plans and generated assets when configured, but it does not provide a durable distributed queue. Without the S3-compatible environment variables, the deployment continues to use ephemeral local storage. A persistent queue is still required for reliable multi-instance production use.


### Persistent Blender mesh editing
- `inspect_creature_asset`, `inspect_mesh_vertices` and `inspect_mesh_faces` expose actual mesh topology before precise edits.
- `edit_creature_mesh` supports `edge_bevel` using two connected vertex indices, a bevel width from 0.001 to 1, and 1-8 segments.
- Viewport edge bevel uses the selected edge and saves a new Blender revision; the previous revision can be restored with Undo.
- Sculpt brush strokes and imported local-only models are still not persisted through the Blender revision API.

## Roblox workflow
Download FBX/GLB and import it into Roblox Studio. Check scale, pivots, materials, polygon count and collision setup before publishing. The current Roblox workflow exports FBX/GLB for manual import. For RuStudio Android, the companion plugin is available through the GitHub plugin importer, but verify the import on the device; FBX/GLB manual import remains the fallback.


- The web editor includes a Three.js viewport with orbit controls, GLB/FBX preview, transform gizmos, and build history.
- Scene editing supports local GLB/GLTF/FBX import, adding primitive meshes, changing selected-part material color, duplicating/deleting mesh parts, and exporting the edited scene as a binary GLB.
- The editor service worker cache is versioned so new editor builds replace older cached UI assets.
- Selected mesh materials can be tuned with base color, roughness and metallic controls before GLB export.


## Editable project files
- Save the current scene as a `.monsteria` project file. The project stores the Three.js scene hierarchy, mesh geometry, materials, object transforms, camera position and animation clips.
- Open a previously saved `.monsteria` project to continue editing on another browser or device. Project import is limited to 80 MB per file.
- Rename selected mesh parts and frame the camera around the selected object. GLB remains the recommended interchange export for Roblox workflows.

- Mesh sculpting now supports direct viewport brush strokes with vertex-based Inflate/Pull, Smooth and Flatten modes, adjustable brush radius and strength, and a mobile-friendly lower-poly safety limit.

- Sculpting now tracks every mesh touched during a stroke and recalculates normals after release, including nested child meshes.


## Mesh Edit Mode 1.1
- Object, Vertex, Edge and Face selection modes in the 3D viewport.
- Select individual triangle vertices and move selected vertices with local XYZ offsets.
- Select mesh edges and create edge extrusion strips.
- The remote Blender editor also supports face-region extrusion and inset using inspected polygon indices; these are topology operations that create a separate revision and preserve the original asset.
- Select faces and create face extrusion or inset geometry as editable child meshes.
- Undo the most recent generated mesh operation (face/edge extrusion or inset).
- Edit-mode geometry is included in project saves and GLB exports.


## Multi-selection editing
- Select a mesh in the Scene tree or 3D viewport. Hold Shift while tapping/clicking another mesh to add it; Shift-tap a selected mesh to remove it.
- Apply Material updates every selected mesh with independent material copies.
- Duplicate Selected creates a copy of every selected mesh and selects the copies.
- Delete Selected removes every selected mesh.
- Multiple selected meshes can now be transformed together with a shared pivot gizmo.


## Boolean modeling
- `edit_creature_mesh` supports real Blender Boolean operations: `DIFFERENCE`, `UNION`, and `INTERSECT`.
- Each operation requires `object` (the target mesh), `cutter` (a different exact mesh object name), and `operation`.
- The cutter object is removed from the exported scene after the queued Boolean operations are applied; the target keeps the resulting mesh geometry.
- Boolean edits are validated, applied by Blender's Exact solver, and saved as a new immutable revision. The source asset is preserved.
- Example edit: `{ "object": "Body", "action": "boolean", "cutter": "CutoutTool", "operation": "DIFFERENCE" }`.
