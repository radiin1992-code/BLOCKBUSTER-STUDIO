# RADIN STUDIO — Mobile 3D Creation Engine

An independent, online-first Android 3D creation and editing application inspired by Blender, with a Three.js viewport, a cloud Blender generation backend, project editing, and file-based Roblox exports. The app does not require an MCP pairing session, RUSTUDIO, a Roblox plugin, or another editor.

## Live services
- App: https://monsteria-ai-studio.onrender.com (existing deployment; branding is being migrated)
- API health: https://monsteria-ai-engine.onrender.com/health
- API docs: https://monsteria-ai-engine.onrender.com/docs

## Existing capabilities being preserved
- Prompt-driven 3D asset planning with a strict JSON schema, supporting articulated creatures and modular Roblox props.
- Optional OpenAI Responses API planner, configured only on the server.
- Local procedural planner fallback when no API key is configured.
- Blender builds real named mesh components from validated plans; arbitrary model-generated Python is never executed.
- General prop generation includes treasure chests, crowns, houses, trees, furniture, detailed multi-part sports cars, natural terrain landscapes, layered 3D power VFX, potions, fountains and modular decorative props. Vehicles include separate wheel, body, glass, interior, lighting and trim assemblies; environments include sculpted elevation, material zones, boulders, trees, grass and paths. Dense groups are consolidated to stay within Roblox transfer component limits while preserving material groups.
- Standalone power/VFX prompts create a 3D centerpiece with orbiting rings, an energy core, helical filaments, arc branches, floating shards and a ground sigil. Monsteria generates a prompt-derived effects manifest and exposes its layered effect configuration in the app and Roblox export package. The effects manifest supports shadow/Bankai, fire, lightning, ice, water, wind, nature, time, gravity, cosmic, light, sonic and arcane power families. Each profile includes layered 3D particle behavior (acceleration, drag, attachment locking, bursts, and color palette), a point light, and a distinct synthesized WAV charge sound. The app exports the layered effect manifest and WAV in its Roblox package. Roblox runtime ParticleEmitter, Beam and Trail objects are not falsely claimed as auto-installed; the WAV must be uploaded to Roblox and assigned an asset ID before published-game playback.
- Generated creatures receive anatomy-matched armatures (2–8 legs), smooth distance-based per-vertex weights across neighboring bones, per-limb gait animation, and eight clips: Idle, Walk, Run, Fly, Attack, Roar, Jump and Victory. FBX exports bake all actions; GLB exports NLA animation strips.
- Blender smoke tests re-import FBX/GLB exports and validate the expected upper/lower limb-bone counts as well as the rig and animation data.
- FBX, GLB and BLEND exports plus a downloadable Roblox package ZIP containing the selected model export, editable Roblox mesh JSON, manifest, effects configuration, generated WAV SFX and Roblox import instructions.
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

## Project API

The backend exposes owner-scoped project document endpoints for the standalone editor:

- `POST /api/projects` — create a project document.
- `GET /api/projects` — list the authenticated owner's projects.
- `GET /api/projects/{project_id}` — load one project.
- `POST /api/projects/{project_id}` — save/update a project document.
- `POST /api/projects/{project_id}/delete` — delete a project.

Project documents currently use JSON format version 1 and are limited to 5 MB per document. Local writes use atomic replacement. When S3-compatible object storage is configured, project documents are also persisted under an owner-scoped object key. Without configured object storage, projects remain on the backend's local data volume and are not guaranteed to survive ephemeral-host replacement.

The mobile editor's Project Files panel includes cloud save, list, open and delete controls. It serializes the current Three.js scene hierarchy, supported animation clips and camera state into the project document. Browser project requests obtain a 30-day anonymous session from `POST /api/session`; the backend signs the session owner UUID with `RADIN_SESSION_SECRET` and validates the bearer token for every project operation. A caller cannot select or spoof another owner's UUID using the legacy `X-Monsteria-Owner` header. The existing IndexedDB device library and `.monsteria` file export remain available as local/portable alternatives.

Set `RADIN_SESSION_SECRET` on the `monsteria-ai-engine` Render service to a randomly generated secret of at least 32 characters. Generate one with `openssl rand -hex 32`, store it only in the Render environment settings, and restart/redeploy the service. Do not commit the value or put it in frontend code. Until this variable is configured, `/api/session` and cloud project operations intentionally return HTTP 503; local project files remain available. The health endpoint reports `project_sessions_configured`.

These are anonymous per-browser sessions, not full user accounts: clearing browser storage or changing devices creates a different owner namespace, and there is no password recovery or account-based cross-device sync. The project API stores scene JSON; it does not yet claim full Blender `.blend` project round-tripping, collaborative editing, or binary asset bundling. Binary project resources such as Blender files and texture files are not yet synchronized as separate project assets.

## In-app Roblox export (no Bridge plugin)

RADIN STUDIO's Export panel creates the Roblox model file directly from the app. It does not install, call or depend on a Roblox Bridge plugin.

1. Generate a model and wait for its build status to become `completed`.
2. Open **Export → EXPORT NATIVE ROBLOX MODEL · .RBXM** inside RADIN STUDIO.
3. Save the downloaded `.rbxm` file on the device.
4. Insert the model into Roblox Studio. It contains a `MonsteriaImporter` ModuleScript and chunked mesh data.
5. Select the inserted model and run the importer command shown in Monsteria's Export panel from Studio's Command Bar. Studio's Mesh & Image API permissions are required to materialize editable MeshParts.

The RBXM is serialized as a real binary Roblox model using the open-source `rbxm-parser` writer. It contains mesh vertices, triangle indices, per-face UVs, colors, transparency, PBR metadata, rig/animation manifests and effect configuration. The included importer creates editable MeshParts from the stored geometry. Roblox audio still requires uploading the included WAV from the ZIP package and assigning its asset ID. The current importer does not claim that every PBR map, skinned animation or runtime VFX layer is automatically reconstructed; those parts remain in the exported manifest/package for supported follow-up workflows.

The app's **DOWNLOAD COMPLETE ROBLOX PACKAGE · ZIP** action remains available for FBX/GLB, Blender source, mesh JSON, textures, effects manifest and generated WAV. No plugin token, HTTP Requests setting or Bridge installation is needed.

## Standalone application

RADIN STUDIO is its own mobile 3D editor. It does not require RUSTUDIO, a Roblox Studio plugin, a bridge, or a pairing session to create, edit, save, or export assets. Roblox export is a file-based workflow: create the model in RADIN STUDIO, export a native `.rbxm` package, then import that file in Roblox Studio when you choose.


## API
- `GET /health`
- `POST /api/jobs` with `prompt`, `detail`, `format`
- `GET /api/jobs/{job_id}`
- `GET /api/assets/{asset_id}/download`
- `GET /api/assets/{asset_id}/roblox/export-data` (owner-scoped mesh, rig, animation and effects data for in-app RBXM export)
- `GET /api/assets/{asset_id}/roblox/rig` (owner-scoped rig and animation manifest)
- `GET /api/assets/{job_id}/package` (downloadable Roblox package ZIP)
- Job/build/download routes still use the legacy per-device `X-Monsteria-Owner` namespace. Cloud project routes use the signed bearer session returned by `POST /api/session`; configure `RADIN_SESSION_SECRET` before enabling them.

## Current deployment settings
- The deployed API is currently running without `OPENAI_API_KEY`, so prompt planning uses the local rule-based fallback.
- Set `OPENAI_API_KEY` as a private Render environment variable to enable the optional Responses API planner. Do not put it in the browser or commit it to GitHub.

## Current creature animation pack
Every newly generated creature now includes eight named actions: `Monsteria_Idle`, `Monsteria_Walk`, `Monsteria_Run`, `Monsteria_Fly`, `Monsteria_Attack`, `Monsteria_Roar`, `Monsteria_Jump`, and `Monsteria_Victory`. The actions animate the creature armature and are included in FBX/GLB/BLEND exports. The generated animation actions are included in supported FBX/GLB/BLEND exports; the exact preservation behavior depends on the target format.

## Important limitations
This is an early production prototype, not a full Blender replacement. The generator now supports procedural creature meshes and a growing catalog of modular 3D props; it does not yet support unrestricted arbitrary text-to-mesh or image-to-3D generation. MCP revisions regenerate a new asset from the original brief plus the requested changes; they do not perform destructive in-place topology edits on the source asset. The web editor provides local scene transforms, material editing, and a vertex-based sculpt brush. Persistent Blender revisions support whole-mesh transforms, PBR material settings, indexed vertex offsets, radial vertex-region deformation, face extrusion/inset, edge extrusion and edge bevel. The MCP `edit_creature_mesh` tool exposes these validated revision operations; the original asset remains intact. The app does not yet provide unrestricted arbitrary object modeling, retopology, full texture painting/baking workflows, a full animation editor, collaborative editing, automatic audio publishing, vehicle physics/drive scripts, or automatic publishing to a Roblox experience. Rig and animation metadata are preserved in the app's Roblox export data. Weighted skinning reconstruction and runtime animation playback in Roblox Studio still require end-to-end verification. Generic prop designs are assembled from procedural Blender mesh components and unusual shapes may require manual refinement.

The worker still runs in an in-process thread; object storage now persists job records, design plans and generated assets when configured, but it does not provide a durable distributed queue. Without the S3-compatible environment variables, the deployment continues to use ephemeral local storage. A persistent queue is still required for reliable multi-instance production use.


### Persistent Blender mesh editing
- `inspect_creature_asset`, `inspect_mesh_vertices` and `inspect_mesh_faces` expose actual mesh topology before precise edits.
- `edit_creature_mesh` supports `edge_bevel` using two connected vertex indices, a bevel width from 0.001 to 1, and 1-8 segments.
- Viewport edge bevel uses the selected edge and saves a new Blender revision; the previous revision can be restored with Undo.
- Sculpt brush strokes and imported local-only models are still not persisted through the Blender revision API.

## Roblox workflow
Download FBX/GLB and import it into Roblox Studio. Check scale, pivots, materials, polygon count and collision setup before publishing. Monsteria creates a native .rbxm model directly in the app. Insert it in Roblox Studio, select it, and run the included importer ModuleScript from the Command Bar; Studio Mesh & Image API permissions are required.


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


## RADIN STUDIO migration notes

The existing service names, API routes, storage keys, file extensions, and legacy Roblox importer identifiers remain compatible during the rebrand. The Android application ID and Capacitor app ID are being migrated to `com.radin.studio`. This branch is a safe development branch; the production `main` branch is unchanged. The current Android shell loads the hosted web editor, so it is not yet a standalone offline Blender replacement. Advanced live sculpting, a persistent native modifier stack, and verified direct RuStudio transfer remain separate engineering milestones and must not be described as complete until implemented and tested.
