# RADIN STUDIO — Standalone mobile 3D editor roadmap

RADIN STUDIO is an independent, online-first Android 3D creation application inspired by Blender Mobile. It must not depend on RUSTUDIO, a Roblox Studio plugin, a transfer bridge, or a paired external editor. The Android app is the standalone client; its own cloud API handles generation jobs, Blender processing, project assets and downloads. Roblox integration is through standard export files created by RADIN STUDIO. Offline operation is not a product requirement.

## Working foundation to preserve
- Mobile-first Three.js viewport with touch orbit, pan, zoom, camera views, grid, wireframe and transform gizmos.
- FastAPI backend with validated procedural planning and headless Blender mesh generation.
- Editable FBX, GLB and BLEND outputs.
- Creature and modular prop generation, including detailed vehicles and environment assets.
- Scene selection, hierarchy, transforms, material controls and sculpt/mesh editing foundations.
- Roblox mesh manifest and binary RBXM writer with an embedded importer module.
- Roblox package ZIP with source assets, geometry manifest, effects, audio and import instructions.
- Android application shell and installable PWA.

## Online-first architecture
- Android app communicates only with RADIN STUDIO's own HTTPS API for cloud generation, job status, asset revisions and downloads.
- Blender runs in the RADIN cloud worker environment; the phone handles viewport rendering, editing interactions and project UI.
- Store project metadata and generated assets in persistent storage; do not rely on an ephemeral worker filesystem.
- The user can export a standalone RBXM/FBX/GLB file and import it into Roblox Studio manually. No paired editor or bridge is involved.
- Keep API credentials on the server. The app must not require a paid third-party AI API to open, edit, save, or export projects.

## Product milestones
1. Make the Android app a complete independent workspace: project create/open/save, asset library, autosave, undo/redo and recoverable local project metadata.
2. Upgrade the viewport for touch-first modeling: object/edit modes, vertex/edge/face selection, multi-select, snapping, pivot controls, transform orientation and reliable selection.
3. Build real mesh tools: extrude, inset, bevel, loop/edge operations, merge, separate, remesh, normals, topology validation and non-destructive modifier stack.
4. Add material and texture workflows: PBR channels, texture import, UV unwrap/edit/pack, texture preview and export validation.
5. Improve procedural and prompt-driven asset generation: modular architecture, reusable geometry builders, style controls, reference-image guidance where supported, and fast mobile-friendly quality presets.
6. Complete character creation: skeleton editor, Roblox-compatible rig presets, skin weights, animation timeline, keyframes, clip preview and export verification.
7. Add Roblox-ready authoring: pivots, scale presets, collision proxies, LODs, naming conventions, mesh budgets, material limits, rig validation and RBXM/FBX/GLB export.
8. Strengthen native RBXM export: parse-back tests, Roblox Studio import test projects, geometry and material checks, clear importer permissions and reliable error reporting.
9. Make the Android release robust: bundled UI assets, network recovery for cloud generation, storage permissions, file picker/share sheet, crash recovery, performance profiles and APK install/launch tests.

## Explicit non-goals
- No RUSTUDIO bridge or direct RUSTUDIO control.
- No Roblox Studio plugin dependency.
- No external editor pairing workflow.
- Do not claim full desktop Blender parity until each feature is implemented and tested.
- Do not claim RBXM geometry, PBR, rigging, animation or VFX are fully materialized in Roblox unless verified in Roblox Studio.

## Definition of done
A feature is complete only when its UI action works, the project data persists, export/import behavior is tested, and the relevant Android workflow is exercised on a real device or emulator. Keep existing working generation and export paths intact while expanding the editor.
