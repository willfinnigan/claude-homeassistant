#!/usr/bin/env python3
"""Adaptive Lighting sync tool.

Applies config/adaptive_lighting.yaml to the Adaptive Lighting integration
(HACS) through its options flow: each instance gets the defaults, then its
profile, then its own settings, and anything unset goes back to the factory
default. Creates missing instances; instances not in the file are only
reported. Use --check to show the differences without changing anything.
"""

import argparse
import os
import sys
from pathlib import Path

import requests
import yaml

SPEC_FILE = Path("config/adaptive_lighting.yaml")

# Factory defaults of Adaptive Lighting 1.32 (the options form of a new
# instance). "None" is how the form represents an unset time.
FACTORY = {
    "interval": 90,
    "transition": 45,
    "min_brightness": 1,
    "max_brightness": 100,
    "min_color_temp": 2000,
    "max_color_temp": 5500,
    "sleep_brightness": 1,
    "sleep_color_temp": 1000,
    "initial_transition": 1,
    "prefer_rgb_color": False,
    "sleep_rgb_or_color_temp": "color_temp",
    "sleep_rgb_color": [255, 56, 0],
    "sleep_transition": 1,
    "transition_until_sleep": False,
    "sunrise_time": "None",
    "min_sunrise_time": "None",
    "max_sunrise_time": "None",
    "sunrise_offset": 0,
    "sunset_time": "None",
    "min_sunset_time": "None",
    "max_sunset_time": "None",
    "sunset_offset": 0,
    "brightness_mode": "default",
    "brightness_mode_time_dark": 900,
    "brightness_mode_time_light": 3600,
    "take_over_control": True,
    "take_over_control_mode": "pause_all",
    "detect_non_ha_changes": False,
    "autoreset_control_seconds": 0,
    "only_once": False,
    "adapt_only_on_bare_turn_on": False,
    "manual_control_on_external_turn_on": False,
    "reset_manual_control_on_sleep_mode_change": True,
    "separate_turn_on_commands": False,
    "send_split_delay": 0,
    "adapt_delay": 0,
    "skip_redundant_commands": False,
    "intercept": True,
    "multi_light_intercept": True,
    "include_config_in_attributes": False,
    "expand_light_groups": True,
}


def load_env_file():
    """Load environment variables from .env file."""
    env_file = Path(".env")
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class HomeAssistant:
    """Minimal REST client for config entry flows."""

    def __init__(self, url, token):
        self.url = url.rstrip("/")
        self.session = requests.Session()
        self.session.headers["Authorization"] = f"Bearer {token}"

    def get(self, path):
        response = self.session.get(self.url + path, timeout=30)
        response.raise_for_status()
        return response.json()

    def post(self, path, body):
        response = self.session.post(self.url + path, json=body, timeout=30)
        if not response.ok:
            raise RuntimeError(f"{path}: {response.status_code} {response.text}")
        return response.json()

    def delete(self, path):
        self.session.delete(self.url + path, timeout=30)


def desired_settings(spec, name, instance):
    """Defaults, then the profile, then the instance's own keys."""
    settings = dict(FACTORY)
    settings.update(spec.get("defaults") or {})
    profile = instance.get("profile")
    if profile:
        if profile not in (spec.get("profiles") or {}):
            raise ValueError(f"{name}: unknown profile {profile!r}")
        settings.update(spec["profiles"][profile])
    settings.update(
        {k: v for k, v in instance.items() if k not in ("profile", "lights")}
    )
    unknown = set(settings) - set(FACTORY)
    if unknown:
        raise ValueError(f"{name}: unknown settings {sorted(unknown)}")
    settings["lights"] = list(instance.get("lights") or [])
    return settings


def normalise(value):
    """Make form values and YAML values comparable."""
    if value is None:
        return "None"
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, (list, tuple)):
        return [normalise(v) for v in value]
    return value


def create_instance(ha, name):
    flow = ha.post("/api/config/config_entries/flow", {"handler": "adaptive_lighting"})
    if flow.get("step_id") == "menu":
        flow = ha.post(
            f"/api/config/config_entries/flow/{flow['flow_id']}", {"action": "new"}
        )
    result = ha.post(f"/api/config/config_entries/flow/{flow['flow_id']}", {"name": name})
    return result["result"]["entry_id"]


def sync_instance(ha, entry_id, name, settings, check):
    """Compare an instance's options with `settings` and apply any change."""
    flow = ha.post(
        "/api/config/config_entries/options/flow",
        {"handler": entry_id, "show_advanced_options": True},
    )
    current, advanced_keys = {}, set()
    for field in flow["data_schema"]:
        if field["name"] == "advanced":
            for sub in field["schema"]:
                advanced_keys.add(sub["name"])
                current[sub["name"]] = sub.get("default")
        else:
            current[field["name"]] = field.get("default")

    changes = [
        (key, current.get(key), value)
        for key, value in settings.items()
        if normalise(current.get(key)) != normalise(value)
    ]
    if check or not changes:
        ha.delete(f"/api/config/config_entries/options/flow/{flow['flow_id']}")
        return changes

    data = {k: v for k, v in settings.items() if k not in advanced_keys}
    data["advanced"] = {k: v for k, v in settings.items() if k in advanced_keys}
    result = ha.post(f"/api/config/config_entries/options/flow/{flow['flow_id']}", data)
    if result.get("type") != "create_entry":
        raise RuntimeError(f"{name}: options not saved: {result.get('errors')}")
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check", action="store_true", help="show differences, change nothing"
    )
    args = parser.parse_args()

    load_env_file()
    token = os.getenv("HA_TOKEN", "")
    if not token:
        print("❌ Error: HA_TOKEN not found in environment or .env file")
        return 1
    ha = HomeAssistant(os.getenv("HA_URL", "http://homeassistant.local:8123"), token)

    spec = yaml.safe_load(SPEC_FILE.read_text())
    entries = {
        e["title"]: e["entry_id"]
        for e in ha.get("/api/config/config_entries/entry")
        if e["domain"] == "adaptive_lighting"
    }

    print("💡 Adaptive Lighting" + (" (check only)" if args.check else ""))
    for name, instance in spec["instances"].items():
        settings = desired_settings(spec, name, instance)
        if name not in entries:
            if args.check:
                print(f"   + {name}: would be created")
                continue
            entries[name] = create_instance(ha, name)
            print(f"   + {name}: created")
        changes = sync_instance(ha, entries[name], name, settings, args.check)
        if not changes:
            print(f"   ✓ {name}")
        for key, old, new in changes:
            print(f"   {'~' if args.check else '✓'} {name}: {key} {old} -> {new}")
    for name in sorted(set(entries) - set(spec["instances"])):
        print(f"   ⚠️  {name}: not in {SPEC_FILE}, left as it is")
    return 0


if __name__ == "__main__":
    sys.exit(main())
