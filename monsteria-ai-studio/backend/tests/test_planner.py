import unittest
from app.main import ScenePlan, heuristic_plan

class PlannerTests(unittest.TestCase):
    def test_spider_uses_eight_legs(self):
        plan = ScenePlan.model_validate(heuristic_plan("a detailed black spider with eight legs", "High"))
        self.assertEqual(plan.species, "spider")
        self.assertEqual(plan.legs, 8)

    def test_dragon_has_four_legs_and_wings(self):
        plan = ScenePlan.model_validate(heuristic_plan("a red dragon with wings and a long tail", "Very High"))
        self.assertEqual(plan.species, "dragon")
        self.assertEqual(plan.legs, 4)
        self.assertGreaterEqual(plan.wing_pairs, 1)
        self.assertTrue(plan.tail)

    def test_robot_color_and_style(self):
        plan = ScenePlan.model_validate(heuristic_plan("a silver mechanical robot insect", "High"))
        self.assertEqual(plan.species, "robot")
        self.assertEqual(plan.style, "mechanical")

    def test_chest_prompt_selects_general_prop_family(self):
        plan = ScenePlan.model_validate(heuristic_plan("a detailed wooden treasure chest with gold trim", "Very High"))
        self.assertEqual(plan.species, "prop")

    def test_detailed_car_prompt_selects_prop_family(self):
        plan = ScenePlan.model_validate(heuristic_plan("a detailed realistic sports car with full interior and alloy wheels", "Very High"))
        self.assertEqual(plan.species, "prop")

    def test_natural_terrain_prompt_selects_prop_family(self):
        plan = ScenePlan.model_validate(heuristic_plan("a realistic forest meadow landscape with hills and rocks", "Very High"))
        self.assertEqual(plan.species, "prop")

    def test_bankai_vfx_prompt_selects_prop_family(self):
        plan = ScenePlan.model_validate(heuristic_plan("a Bankai shadow energy VFX power effect with aura", "Very High"))
        self.assertEqual(plan.species, "prop")

    def test_prompt_features_are_bounded(self):
        plan = ScenePlan.model_validate(heuristic_plan("a green beetle with shell spots and spikes", "Mobile Optimized"))
        self.assertEqual(plan.primary_color, "green")
        self.assertEqual(plan.shell_markings, "spots")
        self.assertTrue(plan.armor_spikes)
        self.assertGreaterEqual(plan.body_segments, 2)
        self.assertLessEqual(plan.body_segments, 8)

if __name__ == "__main__":
    unittest.main()
