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
            + "leg_bones=[b for b in rigs[0].data.bones if 'leg' in b.name.lower() and not b.name.lower().endswith('_end')]; "
            + "assert len(leg_bones)==expected_pairs*4, 'wrong total leg rig count: '+str([b.name for b in rigs[0].data.bones]); "
            + "print('VERIFY_RIG_OK',len(rigs),'leg_pairs',expected_pairs,'leg_bones',len(leg_bones),'actions',len(bpy.data.actions))"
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

# Also smoke-test the general prop builder through the same export formats.
prop_script = backend / "blender" / "starter_prop.py"
with tempfile.TemporaryDirectory(prefix="monsteria-prop-smoke-") as folder:
    root = Path(folder)
    for fmt in formats:
        output = root / f"prop-smoke.{fmt}"
        command = [
            blender, "--background", "--python", str(prop_script), "--",
            "--output", str(output), "--format", fmt,
            "--prompt", "a detailed wooden treasure chest with engraved trim and colorful gemstones",
            "--detail", "Mobile Optimized"
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=150)
        if result.returncode != 0:
            raise SystemExit(f"prop {fmt} export failed:\\n{result.stdout[-2000:]}\\n{result.stderr[-2000:]}")
        if not output.exists() or output.stat().st_size < 1000:
            raise SystemExit(f"prop {fmt} export missing or unexpectedly small")
        verify_code = (
            "import bpy; "
            + ("bpy.ops.import_scene.fbx(filepath=r'" + str(output) + "'); " if fmt == "fbx" else
               "bpy.ops.import_scene.gltf(filepath=r'" + str(output) + "'); " if fmt == "glb" else "")
            + "meshes=[o for o in bpy.data.objects if o.type=='MESH']; "
            + "assert len(meshes)>=10, 'prop export has too few mesh parts: '+str(len(meshes)); "
            + "print('VERIFY_PROP_OK',len(meshes))"
        )
        verify_command = [blender, "--background"]
        if fmt == "blend":
            verify_command.append(str(output))
        verify_command += ["--python-expr", verify_code]
        verified = subprocess.run(verify_command, capture_output=True, text=True, timeout=150)
        verify_log = verified.stdout + "\\n" + verified.stderr
        if verified.returncode != 0 or "VERIFY_PROP_OK" not in verify_log:
            raise SystemExit(f"prop {fmt} re-import validation failed:\\n{verify_log[-4000:]}")
        print(f"PASS prop {fmt}: {output.stat().st_size} bytes; multi-part mesh verified")
        mesh_json = root / f"prop-smoke.{fmt}.mesh.json"
        exporter = backend / "blender" / "export_roblox_mesh.py"
        export_command = [
            blender, "--background", "--python", str(exporter), "--",
            str(output), str(mesh_json)
        ]
        exported = subprocess.run(export_command, capture_output=True, text=True, timeout=150)
        if exported.returncode != 0 or not mesh_json.exists():
            raise SystemExit(f"Roblox mesh export failed for {fmt}:\\n{exported.stdout[-2000:]}\\n{exported.stderr[-2000:]}")
        mesh_data = json.loads(mesh_json.read_text())
        stats = mesh_data.get("stats", {})
        if mesh_data.get("schema") != "monsteria.roblox.mesh.v1" or not mesh_data.get("parts"):
            raise SystemExit(f"Roblox mesh JSON schema invalid for {fmt}")
        if stats.get("vertices", 0) < 3 or stats.get("triangles", 0) < 1:
            raise SystemExit(f"Roblox mesh JSON has no geometry for {fmt}")
        print(f"PASS Roblox bridge {fmt}: {stats.get('parts')} parts, {stats.get('triangles')} triangles")
