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
    formats = ("glb", "blend") if os.getenv("MONSTERIA_SKIP_FBX") == "1" else ("fbx", "glb", "blend")
    for fmt in formats:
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
        if not output.exists() or output.stat().st_size < 1000:
            raise SystemExit(f"{fmt} export missing or unexpectedly small: exists={output.exists()} size={output.stat().st_size if output.exists() else 0} stdout={result.stdout[-2000:]} stderr={result.stderr[-2000:]}")
        verify_code = (
            "import bpy; "
            + ("bpy.ops.import_scene.fbx(filepath=r'" + str(output) + "'); " if fmt == "fbx" else
               "bpy.ops.import_scene.gltf(filepath=r'" + str(output) + "'); " if fmt == "glb" else "")
            + "rigs=[o for o in bpy.data.objects if o.type=='ARMATURE']; "
            + "assert rigs, 'export has no armature'; "
            + "assert len(bpy.data.actions)>=1, 'export has no animation actions'; "
            + "expected_pairs=" + str(plan["legs"] // 2) + "; "
            + "assert len([b for b in rigs[0].data.bones if b.name.startswith('Leg_Upper_')])==expected_pairs*2, 'wrong upper-leg rig count'; "
            + "assert len([b for b in rigs[0].data.bones if b.name.startswith('Leg_Lower_')])==expected_pairs*2, 'wrong lower-leg rig count'; "
            + "print('VERIFY_RIG_OK',len(rigs),'leg_pairs',expected_pairs,'actions',len(bpy.data.actions))"
        )
        verify_command = [blender, "--background"]
        if fmt == "blend":
            verify_command.append(str(output))
        verify_command += ["--python-expr", verify_code]
        verified = subprocess.run(verify_command, capture_output=True, text=True, timeout=150)
        verify_log = verified.stdout + "\\n" + verified.stderr
        if verified.returncode != 0 or "VERIFY_RIG_OK" not in verify_log:
            raise SystemExit(f"{fmt} re-import validation failed:\\n{verify_log[-4000:]}")
        print(f"PASS {fmt}: {output.stat().st_size} bytes; rig and animation verified")
