import json
import os

def _paren_list(items: list[str]) -> str:
    """One item stays inline. Several items get a 2-space hanging indent."""
    if len(items) <= 1:
        return ", ".join(items)
    inner = ",\n".join(f"  {item}" for item in items)
    return f"\n{inner}\n"


def lower_types(type_defs: list[dict]) -> str:
    """Translates manifest type declarations into target Dafny data types."""
    dafny_types = []
    for t in type_defs:
        kind = t["kind"]
        name = t["name"]

        if kind == "enum":
            variants_str = " | ".join(t["variants"])
            dafny_types.append(f"datatype {name} = {variants_str}")
        elif kind == "refinement":
            base = t["base_type"]
            # Replace 'self' placeholder with Dafny variable x
            constraint = t["constraint"].replace("self", "x")
            dafny_types.append(f"type {name} = x: {base} | {constraint}")
        elif kind == "struct":
            fields = [f"{field['name']}: {field['type']}" for field in t["fields"]]
            dafny_types.append(f"datatype {name} = {name}({_paren_list(fields)})")
        else:
            raise ValueError(f"Unsupported type kind: {kind}")

    return "\n\n".join(dafny_types)


def lower_manifest_to_dafny(manifest_data: dict) -> str:
    """Translates a Relay OS manifest stage definition into a Dafny spec stub."""
    app_name = manifest_data["app_name"]
    stage_name = manifest_data["stage_name"]
    permissions = manifest_data["permissions"]

    # Convert snake_case to PascalCase for Dafny method name
    method_name = "".join(word.capitalize() for word in stage_name.split("_"))

    # 1. Lower dynamic types
    type_definitions = manifest_data.get("types", [])
    types_block = lower_types(type_definitions)

    # 2. Format inputs & outputs
    inputs = [f"{i['name']}: {i['type']}" for i in manifest_data["inputs"]]
    outputs = [f"{o['name']}: {o['type']}" for o in manifest_data["outputs"]]
    signature = f"method {method_name}({_paren_list(inputs)})"
    if outputs:
        signature += f" returns ({_paren_list(outputs)})"

    # 3. Format pre & post conditions at the method indent
    clauses = [f"  requires {req}" for req in manifest_data["preconditions"]]
    clauses += [f"  ensures {ens}" for ens in manifest_data["postconditions"]]

    # 4. Assemble pure specification stub at column 0
    lines = [
        "// AUTO-GENERATED FROM RELAY OS SYMBOLIC TRANSLATOR",
        f"// App: {app_name} | Stage: {stage_name}",
        f"// Permissions Required: {permissions}",
        "",
    ]
    if types_block:
        lines.append(types_block.rstrip("\n"))
        lines.append("")
    lines.append(signature)
    lines.extend(clauses)
    return "\n".join(lines) + "\n"

def main():
    manifest_file = "manifest_stage.json"
    output_file = "contract.dfy"

    if not os.path.exists(manifest_file):
        print(f"Error: {manifest_file} not found. Please ensure the stage manifest exists.")
        return
    
    with open(manifest_file, "r") as f:
        stage_manifest = json.load(f)

    dafny_contract = lower_manifest_to_dafny(stage_manifest)

    with open(output_file, "w") as f:
        f.write(dafny_contract)

    print(f"✅ Successfully translated Relay OS stage manifest -> {output_file}")
    print("--- Generated Dafny Contract Preview ---")
    print(dafny_contract)

if __name__ == "__main__":
    main()