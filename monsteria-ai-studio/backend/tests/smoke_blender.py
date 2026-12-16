import json, os, subprocess, tempfile
from pathlib import Path

backend = Path(__file__).resolve().parents[1]
script = backend / "blender" / "starter_creature.py"
blender = os.getenv("BLENDER_BIN", "blender")
plan = {
    "species": "insect", "body_segments": 4, "legs": 6, "wing_pairs": 1,
    "antennae": True, "horns": False, "tail": False,
    "shell_markings": "spots", "armor_spikes": False,
    "primary_color": "green", "accent_color": "gold",
    "body_shape": "round", "style": "stylized",
    "design_summary": "Smoke-test creature"
}
with tempfile.TemporaryDirectory(prefix="monsteria-smoke-") as folder:
    root = Path(folder)
    plan_file = root / "plan.json"
    plan_file.write_text(json.dumps(plan))
    for fmt in ("fbx", "glb", "blend"):
        output = root / f"smoke.{fmt}"
        command = [
            blender, "--background", "--python", str(script), "--",
            "--output", str(output), "--format", fmt,
            "--prompt", "smoke test", "--detail", "Mobile Optimized",
            "--plan", str(plan_file)
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=150)
        if result.returncode != 0:
            raise SystemExit(f"{fmt} export failed:\n{result.stdout[-2000:]}\n{result.stderr[-2000:]}")
        combined_output=result.stdout+"\\n"+result.stderr
        if "MONSTERIA_RIG_OK" not in combined_output or "MONSTERIA_IDLE_OK" not in combined_output or "MONSTERIA_WALK_OK" not in combined_output or "MONSTERIA_FLY_OK" not in combined_output:
            raise SystemExit(f"{fmt} export scene did not contain the expected rig and Idle/Walk/Fly animation clips:\\n{combined_output[-4000:]}")
        if not output.exists() or output.stat().st_size < 1000:
            raise SystemExit(f"{fmt} export missing or unexpectedly small: exists={output.exists()} size={output.stat().st_size if output.exists() else 0} stdout={result.stdout[-2000:]} stderr={result.stderr[-2000:]}")
        print(f"PASS {fmt}: {output.stat().st_size} bytes")
