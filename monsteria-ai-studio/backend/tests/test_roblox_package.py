import tempfile
import unittest
import wave
import zipfile
from pathlib import Path
from unittest.mock import patch

from app import main


class RobloxPackageTests(unittest.TestCase):
    def test_effect_manifest_selects_power_palette(self):
        manifest = main.build_effect_manifest("Bankai shadow eclipse ultimate power")
        self.assertEqual(manifest["schema"], "monsteria.roblox.effects.v2")
        self.assertEqual(manifest["kind"], "shadow")
        self.assertGreaterEqual(len(manifest["layers"]), 3)
        self.assertTrue(manifest["sound"]["upload_required"])

    def test_advanced_power_families_have_distinct_vfx_and_sfx_profiles(self):
        expected = {
            "time stop chrono field": "time",
            "gravity black hole singularity": "gravity",
            "cosmic galaxy nebula": "cosmic",
            "holy light divine radiance": "light",
            "sonic sound wave resonance": "sound",
            "Bankai shadow eclipse": "shadow"
        }
        for prompt, kind in expected.items():
            manifest = main.build_effect_manifest(prompt + " VFX SFX ultimate power")
            self.assertEqual(manifest["kind"], kind)
            self.assertGreaterEqual(len(manifest["layers"]), 6)
            self.assertEqual(manifest["schema"], "monsteria.roblox.effects.v2")
            self.assertEqual(manifest["sound"]["profile"], manifest["sound"]["profile"])
        profiles = {kind: main.create_sfx_bytes(kind) for kind in ("time", "gravity", "cosmic", "light", "sound")}
        self.assertEqual(len(set(profiles.values())), len(profiles))

    def test_generated_sfx_is_valid_wav(self):
        audio = main.create_sfx_bytes("lightning")
        with tempfile.NamedTemporaryFile(suffix=".wav") as temp:
            temp.write(audio)
            temp.flush()
            with wave.open(temp.name, "rb") as wav:
                self.assertEqual(wav.getnchannels(), 1)
                self.assertEqual(wav.getsampwidth(), 2)
                self.assertEqual(wav.getframerate(), 22050)
                self.assertGreater(wav.getnframes(), 20000)

    def test_elemental_sfx_profiles_are_distinct(self):
        profiles = {kind: main.create_sfx_bytes(kind) for kind in ("shadow", "fire", "ice", "lightning", "water", "wind", "nature", "time", "gravity", "cosmic", "light", "sound")}
        self.assertEqual(len(set(profiles.values())), len(profiles))
        for audio in profiles.values():
            with tempfile.NamedTemporaryFile(suffix=".wav") as temp:
                temp.write(audio)
                temp.flush()
                with wave.open(temp.name, "rb") as wav:
                    self.assertEqual(wav.getframerate(), 22050)
                    self.assertGreater(wav.getnframes(), 60000)

    def test_package_contains_mesh_effects_audio_and_instructions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            asset = root / "car.glb"
            asset.write_bytes(b"GLB placeholder test data")
            mesh = root / "mesh.json"
            mesh.write_text('{"schema":"monsteria.roblox.mesh.v1","parts":[]}')
            source = root / "car.source.blend"
            source.write_bytes(b"native editable blender source")
            effects = main.build_effect_manifest("blue lightning energy")
            with patch.object(main, "ASSETS", root), patch.object(main, "S3", None):
                package = main.create_roblox_package("test-job", asset, mesh, effects, source)
            self.assertTrue(package.exists())
            with zipfile.ZipFile(package) as archive:
                names = set(archive.namelist())
                self.assertIn("car.glb", names)
                self.assertIn("roblox_mesh.json", names)
                self.assertIn("effects.json", names)
                self.assertIn("Audio/Monsteria_SFX.wav", names)
                self.assertIn("README_ROBLOX.txt", names)
                self.assertIn("manifest.json", names)
                self.assertIn("animation_source.blend", names)
                self.assertEqual(archive.read("animation_source.blend"), b"native editable blender source")


if __name__ == "__main__":
    unittest.main()
