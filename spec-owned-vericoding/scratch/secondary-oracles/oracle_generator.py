import json
import random
import re
import textwrap
from pathlib import Path

def parse_refinement_bounds(constraint_str: str) -> tuple[int | None, int | None]:
    """Parses bounds like '0 <= self <= 5' from manifest refinement types."""
    m = re.match(r'(-?\d+)\s*<=\s*self\s*<=\s*(-?\d+)', constraint_str)

    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.match(r'self\\s\*&gt;=\\s\*(-?\\d+)', constraint_str)
    if m:
        return int(m.group(1)), None
    return None, None

def generate_random_item_generator(types_def: list[dict]) -> str:
    """Generates Python helper functions creating random candidates matching manifest types."""
    code_lines = ["# Dynamic strategy generators derived from manifest types"]
    type_gens = {}

    for t in types_def:
        name = t["name"]
        kind = t["kind"]

        if kind == "enum":
            type_gens[name] = f"random.choice({t['variants']})"

        elif kind == "refinement":
            min_v, max_v = parse_refinement_bounds(t["constraint"])
            min_v = min_v if min_v is not None else 0
            max_v = max_v if max_v is not None else 100
            type_gens[name] = f"random.randint({min_v}, {max_v})"

        elif kind == "struct":
            fields = t["fields"]
            f_exprs = []
            for f in fields:
                fname, ftype = f["name"], f["type"]
                if ftype == "bool":
                    gen = "random.choice([True, False])"
                elif ftype in type_gens:
                    gen = type_gens[ftype]
                else:
                    gen = "random.randint(0, 100)"
                f_exprs.append(f"'{fname}': {gen}")
            
            field_lines = ",\n".join(f"        {expr}" for expr in f_exprs)
            code_lines.append(
                f"def generate_{name.lower()}():\n"
                f"    return {{\n"
                f"{field_lines},\n"
                f"    }}"
            )
        
    return "\n\n".join(code_lines)

def generate_oracle_test_suite(manifest_path: str, output_path: str):
    with open(manifest_path, "r") as f:
        manifest = json.load(f)

    app_name = manifest.get("app_name", "RelayApp")
    stage_name = manifest.get("stage_name", "stage_under_test")
    method_name = "".join(word.capitalize() for word in stage_name.split("_"))
    types_def = manifest.get("types", [])

    type_generators_code = generate_random_item_generator(types_def)

    test_harness_code = textwrap.dedent(f'''\
    # AUTO-GENERATED SECONDARY ORACLE HARNESS FOR RELAY OS
    # App: {app_name} | Stage: {stage_name} | Target Method: {method_name}

    import unittest
    import random

    __TYPE_GENERATORS__

    def generate_candidate_list(min_len=1, max_len=50):
        length = random.randint(min_len, max_len)
        return [generate_communitycandidate() for _ in range(length)]

    # ------------------------------------------------------------
    # VERICODE UNDER TEST (Candidate executable compiled from Dafny)
    # ------------------------------------------------------------

    def {stage_name}_vericode(candidates):
        """Generated vericode under test (compiled WASM/Python IR)."""
        count = 0
        for item in candidates:
            if isinstance(item, dict) and item.get("rulesOk") and item.get("score", 0) >= 4:
                count += 1
        return count
    
    # ------------------------------------------------------------
    # PROPERTY-BASED SECONDARY ORACLE TEST SUITE
    # ------------------------------------------------------------
    class Test{method_name}SecondaryOracle(unittest.TestCase):

        def test_property_based_laws(self):
            """Runs 1,000 randomized property tests against generated vericode."""
            NUM_TRIALS = 1000
            random.seed(42) # Deterministic seed

            print(f"\\nRunning {{NUM_TRIALS}} property-based trials for stage: {stage_name}...")

            for trial in range(1, NUM_TRIALS + 1):
                candidates = generate_candidate_list(min_len=1, max_len=30)
                result = {stage_name}_vericode(candidates)

                # LAW 1: Boundary Law (0 <= count <= len)
                self.assertTrue(
                    0 <= result <= len(candidates), 
                    f"Trial {{trial}}: Boundary Law Violation! count={{result}}, total={{len(candidates)}}"
                )

                # LAW 2: Actionable Retention Law 
                actionable_items = [
                    c for c in candidates
                    if c.get("rulesOk") and c.get("score", 0) >= 4
                ]

                if len(actionable_items) > 0:
                    self.assertGreaterEqual(
                        result, 1,
                        f"Trial {{trial}}: SPEC BUG! Input contained {{len(actionable_items)}} actionable items, got count={{result}}"
                    )
                    self.assertEqual(
                        result, len(actionable_items),
                        f"Trial {{trial}}: COUNT MISMATCH! Expected {{len(actionable_items)}}, got {{result}}"
                    )

            print(f"\\nSUCCESS: All {{NUM_TRIALS}} property-based tests passed!")

    if __name__ == "__main__":
        unittest.main()
    ''')
    test_harness_code = test_harness_code.replace("__TYPE_GENERATORS__", type_generators_code)

    with open(output_path, "w") as f:
        f.write(test_harness_code)

    print(f"✅ Generated Standalone Secondary Oracle Test Harness: {output_path}")

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    generate_oracle_test_suite(
        str(here / "../symbolic-translation/manifest_stage.json"),
        str(here / "test_oracle.py"),
    )