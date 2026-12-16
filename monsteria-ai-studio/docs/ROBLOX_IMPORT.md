# Importing Monsteria models into Roblox Studio

## Recommended format
- **FBX** is the recommended route for a rigged creature and its animation clips.
- **GLB** is useful for previewing and checking the exported mesh and animation data.
- **BLEND** is the editable Blender project file, not a direct Roblox import format.

## Android download flow
1. Open the Monsteria Studio website and build a creature.
2. Wait until the job status says COMPLETED.
3. Open the Export tab and tap the download button.
4. Save the FBX file to the device. Keep the GLB or BLEND copy if you also want a preview or editable source.

## Roblox Studio import
1. Open Roblox Studio and use the 3D Importer to select the FBX file.
2. Inspect the model scale, orientation, pivot, materials and mesh parts before confirming.
3. If the importer detects a rig, check the skeleton and joint hierarchy before using the model in an experience.
4. Import animation data separately if your Studio workflow requires a separate animation import. Verify Idle, Walk and Fly before publishing.
5. Set collision fidelity and render fidelity appropriate to the model, then test on a low-end mobile device.

## Important
Monsteria currently creates a Blender armature with rigid per-part bone weights and exports animation clips. This is a useful starting rig, not a polished production character rig: inspect limb motion, deformation, scale and animation playback in Roblox Studio before publishing.

The RuStudio preparation endpoint currently creates a transfer manifest only. It does not send the file directly into RuStudio or bypass its import flow.
