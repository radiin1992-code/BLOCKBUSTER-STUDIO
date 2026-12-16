# Roadmap

## Implemented prototype
- Mobile PWA shell and Three.js viewport.
- FastAPI job API and headless Blender execution.
- Structured scene-plan contract with validation.
- Optional OpenAI Responses API planner and local procedural fallback.
- Creature geometry parameterized from the plan.
- Multi-bone creature armature, rigid part-to-bone binding and looping idle action.
- FBX, GLB and BLEND export routes with Blender smoke tests.

## Next engineering milestones
1. Add automated Blender integration tests for all export formats and inspect exported meshes.
2. Replace the in-process thread queue with a durable job queue and persistent object storage.
3. Add authentication, quotas, request limits, per-user asset ownership and cleanup policies.
4. Expand the geometry vocabulary into reusable, tested mesh-building tools and broader non-creature object categories.
5. Add topology validation, scale/pivot conventions, mesh optimization, LOD and Roblox import presets.
6. Improve rigid part binding into smooth deformation weights; add walk/fly animation clips and an animation editor.
7. Build a paired RuStudio companion with one-time pairing, secure asset transfer, preview, explicit confirmation and round-trip verification.
8. Add editable scene hierarchy, transforms, selection, materials, UV workflows and undo/redo.
9. Add end-to-end tests, monitoring, failure recovery and documented release checks.

## Not yet implemented
- Direct RuStudio import.
- Persistent asset library.
- Full mesh/sculpt/UV editor.
- Smooth skin weighting and full animation authoring/editing.
- General-purpose text-to-anything 3D generation.
