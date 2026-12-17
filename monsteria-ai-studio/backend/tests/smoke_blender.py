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
        source_blend = root / "smoke.source.blend"
        command = [
            blender, "--background", "--python", str(script), "--",
            "--output", str(output), "--format", fmt,
            "--prompt", "smoke test", "--detail", "Mobile Optimized",
            "--plan", str(plan_file)
        ]
        if fmt != "blend":
            command += ["--source-blend", str(source_blend)]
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
        if fmt != "blend" and (not source_blend.exists() or source_blend.stat().st_size < 1000):
            raise SystemExit("native editable Blender source was not saved for " + fmt)

    # Validate that the universal Roblox exporter preserves skeleton and animation metadata.
    creature_mesh_json = root / "creature-smoke.rig.mesh.json"
    creature_exporter = backend / "blender" / "export_roblox_mesh.py"
    creature_export = subprocess.run(
        [blender, "--background", "--python", str(creature_exporter), "--", str(output), str(creature_mesh_json)],
        capture_output=True, text=True, timeout=150
    )
    if creature_export.returncode != 0 or not creature_mesh_json.exists():
        raise SystemExit(f"Roblox creature rig export failed:\\n{creature_export.stdout[-2000:]}\\n{creature_export.stderr[-2000:]}")
    creature_data = json.loads(creature_mesh_json.read_text())
    rig_data = creature_data.get("rig") or {}
    if len(rig_data.get("bones", [])) < 5:
        raise SystemExit("Roblox rig manifest is missing expected skeleton bones")
    if not creature_data.get("animations"):
        raise SystemExit("Roblox rig manifest is missing animation clip metadata")
    first_clip = creature_data["animations"][0]
    if not first_clip.get("frames") or not first_clip["frames"][0].get("poses"):
        raise SystemExit("Roblox rig manifest is missing sampled animation keyframes")
    if not rig_data["bones"][0].get("axes"):
        raise SystemExit("Roblox rig manifest is missing rest bone orientation axes")
    if not rig_data.get("object_bindings"):
        raise SystemExit("Roblox rig manifest is missing mesh-to-bone bindings")

    # Verify a single authored Blender action can animate multiple bones on one armature.
    bone_plan = root / "creature_bone_keyframes.json"
    bone_frames = []
    for bone_name, end_rotation in (("Root", [0, 0, 18]), ("Body", [0, 12, 0]), ("Head", [8, 0, -20])):
        bone_frames.extend([
            {"target_type": "bone", "target": bone_name, "frame": 1, "rotation_degrees": [0, 0, 0]},
            {"target_type": "bone", "target": bone_name, "frame": 30, "rotation_degrees": end_rotation}
        ])
    bone_plan.write_text(json.dumps({"keyframes": bone_frames}))
    bone_output = root / "creature_bone_keyframes.glb"
    bone_source = root / "creature_bone_keyframes.source.blend"
    bone_animation = subprocess.run([
        blender, "--background", "--python", str(backend / "blender" / "author_keyframe_animation.py"), "--",
        "--input", str(output), "--output", str(bone_output), "--source-blend", str(bone_source),
        "--keyframes", str(bone_plan), "--format", "glb", "--fps", "30", "--frame-end", "30", "--looped", "false"
    ], capture_output=True, text=True, timeout=240)
    if bone_animation.returncode != 0 or not bone_source.exists() or not bone_output.exists():
        raise SystemExit(f"multi-bone keyframe authoring failed:\\n{bone_animation.stdout[-2500:]}\\n{bone_animation.stderr[-2500:]}")
    bone_mesh = root / "creature_bone_keyframes.mesh.json"
    bone_export = subprocess.run([
        blender, "--background", "--python", str(creature_exporter), "--", str(bone_source), str(bone_mesh)
    ], capture_output=True, text=True, timeout=180)
    if bone_export.returncode != 0 or not bone_mesh.exists():
        raise SystemExit(f"multi-bone animation manifest export failed:\\n{bone_export.stdout[-2000:]}\\n{bone_export.stderr[-2000:]}")
    bone_data = json.loads(bone_mesh.read_text())
    authored = [clip for clip in bone_data.get("animations", []) if "Monsteria_Custom" in clip.get("name", "")]
    if not authored or not any(len(frame.get("poses", {})) >= 3 for clip in authored for frame in clip.get("frames", [])):
        raise SystemExit("custom armature action did not preserve all three independently authored bone tracks")
    print("PASS exact bone keyframes: Root, Body and Head animated together in one armature action")
    bone_names = {bone["name"] for bone in rig_data["bones"]}
    weighted_vertices = 0
    for part in creature_data.get("parts", []):
        vertex_weights = part.get("vertex_weights", [])
        if len(vertex_weights) != len(part.get("vertices", [])):
            raise SystemExit(f"Roblox skin weights do not match exported vertices for {part.get('name')}")
        for influences in vertex_weights:
            if len(influences) > 4:
                raise SystemExit("Roblox vertex has more than four bone influences")
            if influences:
                if any(item[0] not in bone_names or item[1] < 0 for item in influences):
                    raise SystemExit("Roblox vertex references an invalid bone or negative skin weight")
                total_weight = sum(item[1] for item in influences)
                if abs(total_weight - 1.0) > 0.015:
                    raise SystemExit("Roblox skin weights are not normalized")
                weighted_vertices += 1
    if weighted_vertices < 100:
        raise SystemExit(f"Roblox export contains too few weighted vertices: {weighted_vertices}")
    print(f"PASS Roblox rig manifest: {len(rig_data['bones'])} bones, {len(creature_data['animations'])} clips, {sum(len(x.get('frames', [])) for x in creature_data['animations'])} sampled frames, {weighted_vertices} weighted vertices")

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
            raise SystemExit(f"prop {fmt} export missing or unexpectedly small: exists={output.exists()} size={output.stat().st_size if output.exists() else 0} stdout={result.stdout[-4000:]} stderr={result.stderr[-4000:]}")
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


# High-density Roblox transfer smoke tests for the specialized vehicle, environment and VFX builders.
prop_script = backend / "blender" / "starter_prop.py"
specialized_cases = [
    ("vehicle", "a highly detailed realistic sports car with full cabin, alloy wheels, headlights and interior", 8, 120),
    ("terrain", "a realistic forest meadow landscape with rolling hills, rocks, trees and ground cover", 3, 120),
    ("power_vfx", "a Bankai shadow energy VFX ultimate power effect with orbiting energy rings and lightning arcs", 5, 120),
]
with tempfile.TemporaryDirectory(prefix="monsteria-specialized-smoke-") as folder:
    root = Path(folder)
    for name, prompt_text, min_parts, max_parts in specialized_cases:
        output = root / f"{name}.glb"
        native_source = root / f"{name}.source.blend"
        build = subprocess.run([
            blender, "--background", "--python", str(prop_script), "--",
            "--output", str(output), "--format", "glb", "--source-blend", str(native_source),
            "--prompt", prompt_text, "--detail", "Very High"
        ], capture_output=True, text=True, timeout=240)
        if build.returncode != 0 or not output.exists() or output.stat().st_size < 1000:
            raise SystemExit(f"{name} Blender build failed:\\n{build.stdout[-2500:]}\\n{build.stderr[-2500:]}")
        if not native_source.exists() or native_source.stat().st_size < 1000:
            raise SystemExit(f"{name} native Blender source was not saved")
        mesh_json = root / f"{name}.mesh.json"
        exported = subprocess.run([
            blender, "--background", "--python", str(backend / "blender" / "export_roblox_mesh.py"),
            "--", str(output), str(mesh_json)
        ], capture_output=True, text=True, timeout=180)
        if exported.returncode != 0 or not mesh_json.exists():
            raise SystemExit(f"{name} Roblox mesh export failed:\\n{exported.stdout[-2000:]}\\n{exported.stderr[-2000:]}")
        data = json.loads(mesh_json.read_text())
        stats = data.get("stats", {})
        parts = stats.get("parts", 0)
        if not min_parts <= parts <= max_parts:
            raise SystemExit(f"{name} component count outside Roblox bridge range: {parts}")
        if stats.get("vertices", 0) < 500 or stats.get("triangles", 0) < 500:
            raise SystemExit(f"{name} asset is too low-detail: {stats}")
        print(f"PASS specialized {name}: {parts} transferable parts, {stats.get('vertices')} vertices, {stats.get('triangles')} triangles")
        if name == "vehicle":
            wheel_sources = {part.get("source_object") for part in data.get("parts", []) if "Vehicle_Wheel_" in str(part.get("source_object", ""))}
            if len(wheel_sources) != 4:
                raise SystemExit(f"vehicle must export four independently animated wheel assemblies, found: {sorted(wheel_sources)}")
            textured = [part for part in data.get("parts", []) if part.get("texture") and part.get("face_uvs")]
            if len(textured) < 3:
                raise SystemExit(f"vehicle texture/UV transfer is incomplete: only {len(textured)} textured components")
            print(f"PASS vehicle wheel assemblies: {len(wheel_sources)} independent wheels; {len(textured)} UV-textured parts")
        if name == "vehicle":
            animated = root / "vehicle_animated.glb"
            source_blend = root / "vehicle_animation_source.blend"
            animation = subprocess.run([
                blender, "--background", "--python", str(backend / "blender" / "animate_asset.py"), "--",
                "--input", str(output), "--output", str(animated), "--source-blend", str(source_blend),
                "--format", "glb", "--prompt", "A custom sports car driving forward with spinning wheels and suspension bounce",
                "--name", "Custom_Drive_Test"
            ], capture_output=True, text=True, timeout=240)
            if animation.returncode != 0 or not animated.exists() or not source_blend.exists():
                raise SystemExit(f"custom animation authoring failed:\\n{animation.stdout[-2500:]}\\n{animation.stderr[-2500:]}")
            animated_mesh = root / "vehicle_animated.mesh.json"
            animated_export = subprocess.run([
                blender, "--background", "--python", str(backend / "blender" / "export_roblox_mesh.py"),
                "--", str(source_blend), str(animated_mesh)
            ], capture_output=True, text=True, timeout=180)
            if animated_export.returncode != 0 or not animated_mesh.exists():
                raise SystemExit(f"custom animation mesh export failed:\\n{animated_export.stdout[-2000:]}\\n{animated_export.stderr[-2000:]}")
            animated_data = json.loads(animated_mesh.read_text())
            object_tracks = animated_data.get("object_animations", [])
            wheel_tracks = [track for track in object_tracks if "Vehicle_Wheel_" in str(track.get("object", ""))]
            if len(wheel_tracks) != 4:
                raise SystemExit(f"custom car animation must export four separate wheel tracks; found {len(wheel_tracks)}")
            if not any(track.get("looped") is False for track in object_tracks):
                raise SystemExit("driving-forward animation should be exported as a one-shot, not an infinite loop")
            print(f"PASS custom object animation: {len(object_tracks)} object tracks including four separate wheels and a one-shot driving motion")
            # Verify explicit, user-authored keyframes are applied to individual objects.
            exact_output = root / "vehicle_exact_keyframes.glb"
            exact_source = root / "vehicle_exact_keyframes.source.blend"
            exact_plan = root / "vehicle_exact_keyframes.json"
            exact_frames = []
            for wheel_name in ("Vehicle_Wheel_Front_Left", "Vehicle_Wheel_Front_Right", "Vehicle_Wheel_Rear_Left", "Vehicle_Wheel_Rear_Right"):
                exact_frames.extend([
                    {"target_type": "object", "target": wheel_name, "frame": 1, "rotation_degrees": [0, 0, 0]},
                    {"target_type": "object", "target": wheel_name, "frame": 60, "rotation_degrees": [0, 0, 720]}
                ])
            exact_frames.extend([
                {"target_type": "object", "target": "Vehicle_Body", "frame": 1, "location": [0, 0, 0]},
                {"target_type": "object", "target": "Vehicle_Body", "frame": 60, "location": [0, 0, 8]}
            ])
            exact_plan.write_text(json.dumps({"keyframes": exact_frames}))
            exact_animation = subprocess.run([
                blender, "--background", "--python", str(backend / "blender" / "author_keyframe_animation.py"), "--",
                "--input", str(native_source), "--output", str(exact_output), "--source-blend", str(exact_source),
                "--keyframes", str(exact_plan), "--format", "glb", "--fps", "30", "--frame-end", "60", "--looped", "false"
            ], capture_output=True, text=True, timeout=240)
            if exact_animation.returncode != 0 or not exact_output.exists() or not exact_source.exists():
                raise SystemExit(f"explicit keyframe authoring failed:\\n{exact_animation.stdout[-2500:]}\\n{exact_animation.stderr[-2500:]}")
            exact_mesh = root / "vehicle_exact_keyframes.mesh.json"
            exact_export = subprocess.run([
                blender, "--background", "--python", str(backend / "blender" / "export_roblox_mesh.py"),
                "--", str(exact_source), str(exact_mesh)
            ], capture_output=True, text=True, timeout=180)
            if exact_export.returncode != 0 or not exact_mesh.exists():
                raise SystemExit(f"explicit keyframe manifest export failed:\\n{exact_export.stdout[-2000:]}\\n{exact_export.stderr[-2000:]}")
            exact_data = json.loads(exact_mesh.read_text())
            exact_tracks = {track.get("object") for track in exact_data.get("object_animations", [])}
            expected_tracks = {"Vehicle_Body", "Vehicle_Wheel_Front_Left", "Vehicle_Wheel_Front_Right", "Vehicle_Wheel_Rear_Left", "Vehicle_Wheel_Rear_Right"}
            if not expected_tracks.issubset(exact_tracks):
                raise SystemExit(f"explicit animation missing object tracks: {sorted(expected_tracks - exact_tracks)}")
            print(f"PASS exact custom keyframes: {len(exact_tracks)} independently animated parts; 10 authored keyframes")

