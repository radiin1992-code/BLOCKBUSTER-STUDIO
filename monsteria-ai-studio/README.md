# Monsteria AI Studio

Mobile-first AI-assisted 3D asset workshop for Roblox.

## Architecture
- `frontend/`: installable PWA shell and Three.js viewport.
- `backend/`: FastAPI job API.
- `backend/blender/`: safe deterministic Blender scene generator.
- `docs/`: integration and security contracts.

## Honest current scope
This is an early working foundation, not a complete Blender replacement. The viewport is a real Three.js scene; Blender runs headlessly on a server/container. The current generator creates an editable beetle-like starter scene and exports FBX, GLB or BLEND. Natural-language AI geometry planning, advanced sculpting/UV painting, rigging/animation UI, authenticated accounts, production queue and the live RuStudio bridge remain future milestones.

Never place API keys in frontend code. The OpenAI API requires a server-side key and separate API billing. Direct RuStudio import requires a companion bridge and explicit confirmation.

## Run
See `backend/README.md`. The frontend can be served as static files. Configure `API_BASE` in `frontend/app.js` to point to the deployed API.
