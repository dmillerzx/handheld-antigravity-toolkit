import json
import os
import sys

force = "--force" in sys.argv[1:]

with open("configs/obtainium_export.json", "r", encoding="utf-8") as f:
    export_data = json.load(f)

export_apps = export_data.get("apps", [])
master_path = "configs/rp5_master_obtainium.json"

if os.path.exists(master_path) and not force:
    with open(master_path, "r", encoding="utf-8") as f:
        existing_apps = json.load(f).get("apps", [])
    if len(export_apps) < len(existing_apps):
        print(
            f"Refusing to overwrite {master_path} ({len(existing_apps)} apps) "
            f"with smaller obtainium_export.json ({len(export_apps)} apps). Pass --force to override.",
            file=sys.stderr,
        )
        sys.exit(1)

master_data = {
    "apps": export_apps
}

with open(master_path, "w", encoding="utf-8") as f:
    json.dump(master_data, f, indent=2)

print(f"Successfully synced {master_path} with {len(master_data['apps'])} apps from configs/obtainium_export.json")
