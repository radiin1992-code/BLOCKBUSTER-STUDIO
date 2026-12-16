# Roadmap
1. Validate the deterministic Blender worker and export pipeline in a real container.
2. Add AI scene planning with a strict JSON schema (parts, geometry parameters, materials, modifiers, rigs); never execute arbitrary user/LLM Python.
3. Add a constrained Blender tool API for mesh creation, bevels, subdivision, booleans, retopology helpers and validation.
4. Add proper armatures, skin weights, animation clips and FBX/GLB checks.
5. Build a companion RuStudio bridge with pairing, preview, explicit import confirmation and round-trip verification.
6. Add auth, per-user storage, durable queue, worker sandboxing, quotas, observability and automated tests.
7. Expand editor to mesh selection/editing, sculpt, UV and material tools.
