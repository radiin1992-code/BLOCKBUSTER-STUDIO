import assert from "node:assert/strict";
import { RobloxFile, Model, Folder, StringValue, ModuleScript } from "rbxm-parser";

const file = new RobloxFile();
const model = new Model();
model.Name = "Monsteria_RBXM_Smoke";
const data = new Folder();
data.Name = "MonsteriaData";
data.Parent = model;
const chunk = new StringValue();
chunk.Name = "Chunk_00001";
chunk.Value = JSON.stringify({ schema: "monsteria.roblox.mesh.v1", parts: [] });
chunk.Parent = data;
const importer = new ModuleScript();
importer.Name = "MonsteriaImporter";
importer.Source = "return { Import = function() end }";
importer.Parent = model;
file.AddRoot(model);

const bytes = file.WriteToBuffer();
assert.ok(bytes.length > 64, "RBXM writer returned an empty file");
assert.equal(bytes.subarray(0, 8).toString("binary"), "<roblox!", "Output does not have the Roblox binary model header");
const parsed = RobloxFile.ReadFromBuffer(bytes);
assert.ok(parsed && parsed.Roots.length === 1, "RBXM output could not be parsed back");
assert.equal(parsed.Roots[0].Name, "Monsteria_RBXM_Smoke");
assert.equal(parsed.Roots[0].ClassName, "Model");
console.log("RBXM writer smoke test passed:", bytes.length, "bytes");
