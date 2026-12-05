"""Check known/required resource properties against a downloaded official specification."""
import json
from pathlib import Path
import sys


def validate(spec_path):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    root = Path(__file__).resolve().parent
    count = 0
    for filename in ("admin-foundation.template.json", "infrastructure.template.json"):
        template = json.loads((root / filename).read_text(encoding="utf-8"))
        for logical, resource in template["Resources"].items():
            schema = spec["ResourceTypes"][resource["Type"]]
            properties = resource.get("Properties", {})
            assert not (set(properties) - set(schema["Properties"])), (logical, "Unknown property")
            for name, definition in schema["Properties"].items():
                assert not definition.get("Required") or name in properties, (logical, "Missing", name)
            count += 1
        for output in template.get("Outputs", {}).values():
            value = output["Value"]
            if isinstance(value, dict) and "Fn::GetAtt" in value:
                logical, attribute = value["Fn::GetAtt"]
                resource_type = template["Resources"][logical]["Type"]
                assert attribute in spec["ResourceTypes"][resource_type].get("Attributes", {}), (logical, attribute)
    print(f"PASS: {count} resources: known/required top-level properties and output attributes match official specification")
    print("Not AWS ValidateTemplate, IAM evaluation, change-set execution, or nested-property validation")


if __name__ == "__main__":
    validate(sys.argv[1])
