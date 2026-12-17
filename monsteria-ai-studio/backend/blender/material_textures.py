import bpy, math, re
from array import array
from pathlib import Path


def generate_material_textures(output_path, resolution=128):
    """UV unwrap mesh assets and attach packed procedural albedo/roughness/bump textures."""
    texture_dir = Path(str(Path(output_path).with_suffix("")) + "_textures")
    texture_dir.mkdir(parents=True, exist_ok=True)

    for obj in [item for item in bpy.context.scene.objects if item.type == "MESH"]:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        try:
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(island_margin=0.025)
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception:
            try:
                bpy.ops.object.mode_set(mode="OBJECT")
            except Exception:
                pass

    for material in bpy.data.materials:
        if not material.use_nodes or not material.node_tree:
            continue
        bsdf = material.node_tree.nodes.get("Principled BSDF")
        if not bsdf:
            continue
        if any(node.type == "TEX_IMAGE" and node.image for node in material.node_tree.nodes):
            continue

        base = material.diffuse_color
        rgb = [max(0.0, min(1.0, float(base[i]))) for i in range(3)]
        label = material.name.lower()
        pixels = array("f")
        for y in range(resolution):
            for x in range(resolution):
                grain = math.sin(y * 0.75 + math.sin(x * 0.11) * 2.1) * 0.07
                fine = math.sin(x * 1.7 + y * 2.3) * 0.035 + math.sin(x * 0.31 - y * 0.47) * 0.025
                if any(k in label for k in ("wood", "bark")):
                    variation = 1.0 + grain + fine
                elif any(k in label for k in ("shell", "carapace", "wing")):
                    variation = 0.82 + abs(math.sin(x * 0.19) * math.cos(y * 0.17)) * 0.3 + fine
                elif any(k in label for k in ("metal", "chrome", "steel", "trim")):
                    variation = 0.78 + abs(math.sin(y * 2.4 + math.sin(x * 0.08))) * 0.22 + fine
                elif any(k in label for k in ("glass", "crystal")):
                    variation = 0.88 + 0.12 * math.sin((x + y) / resolution * math.pi * 5) + fine * 0.2
                elif any(k in label for k in ("leather", "interior", "seat")):
                    variation = 0.86 + grain * 0.4 + fine
                elif any(k in label for k in ("glow", "energy", "vfx")):
                    variation = 0.8 + 0.2 * (0.5 + 0.5 * math.sin((x + y) / resolution * math.tau * 3)) + fine
                else:
                    variation = 0.84 + grain * 0.35 + fine
                for channel in range(3):
                    pixels.append(max(0.0, min(1.0, rgb[channel] * variation)))
                pixels.append(1.0)

        safe = re.sub(r"[^A-Za-z0-9_-]+", "_", material.name)[:55]
        image = bpy.data.images.new("Monsteria_Texture_" + safe, width=resolution, height=resolution, alpha=False)
        image.pixels.foreach_set(pixels)
        image.file_format = "PNG"
        image.filepath_raw = str(texture_dir / (safe + ".png"))
        image.save()
        image.pack()

        texture_node = material.node_tree.nodes.new("ShaderNodeTexImage")
        texture_node.name = "Monsteria_BakedStyle_Texture"
        texture_node.label = "Monsteria procedural albedo texture"
        texture_node.image = image
        material.node_tree.links.new(texture_node.outputs["Color"], bsdf.inputs["Base Color"])

        grayscale = material.node_tree.nodes.new("ShaderNodeRGBToBW")
        material.node_tree.links.new(texture_node.outputs["Color"], grayscale.inputs["Color"])
        if "Roughness" in bsdf.inputs:
            roughness = material.node_tree.nodes.new("ShaderNodeMapRange")
            roughness.inputs["From Min"].default_value = 0
            roughness.inputs["From Max"].default_value = 1
            base_roughness = float(bsdf.inputs["Roughness"].default_value)
            roughness.inputs["To Min"].default_value = max(0.08, base_roughness * 0.72)
            roughness.inputs["To Max"].default_value = min(1.0, base_roughness * 1.25 + 0.08)
            material.node_tree.links.new(grayscale.outputs["Val"], roughness.inputs["Value"])
            material.node_tree.links.new(roughness.outputs["Result"], bsdf.inputs["Roughness"])

        bump = material.node_tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.12
        bump.inputs["Distance"].default_value = 0.025
        material.node_tree.links.new(grayscale.outputs["Val"], bump.inputs["Height"])
        material.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return texture_dir
