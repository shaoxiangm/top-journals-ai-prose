"""Step 0: verify OpenAlex field/subfield IDs (single-entity GETs) and freeze the field definitions."""
import json, os
from oa_client import get, ROOT

FIELDS = {  # label: (group, works filter, entity path)
    "Computer Science": ("STEM", "primary_topic.field.id:17", "/fields/17"),
    "Physics & Astronomy": ("STEM", "primary_topic.field.id:31", "/fields/31"),
    "Medicine": ("STEM", "primary_topic.field.id:27", "/fields/27"),
    "Economics": ("HSS", "primary_topic.field.id:20", "/fields/20"),
    "Sociology": ("HSS", "primary_topic.subfield.id:3312", "/subfields/3312"),
    "History": ("HSS", "primary_topic.subfield.id:1202", "/subfields/1202"),
}
if __name__ == "__main__":
    out = {}
    for k, (g, flt, path) in FIELDS.items():
        d = get(path, {}, "taxonomy" + path.replace("/", "_"))
        parent = (d.get("field") or {}).get("display_name")
        out[k] = dict(group=g, filter=flt, openalex_id=d["id"], openalex_name=d["display_name"], parent_field=parent)
        print(k, "->", d["id"], d["display_name"], "| parent:", parent)
    json.dump(out, open(os.path.join(ROOT, "data", "field_definitions.json"), "w"), indent=1)
