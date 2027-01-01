# Home Assistant Configuration Management

This repository manages Home Assistant configuration files with automated validation, testing, and deployment.

## Before Making Changes

**Always consult the latest Home Assistant documentation** at https://www.home-assistant.io/docs/ before suggesting configurations, automations, or integrations. HA updates frequently and syntax/features change between versions.

## Project Structure

- `config/` - Contains all Home Assistant configuration files (synced from HA instance)
- `tools/` - Validation and testing scripts
- `venv/` - Python virtual environment with dependencies
- `temp/` - Temporary directory for Claude to write and test code before moving to final locations
- `Makefile` - Commands for pulling/pushing configuration
- `.claude-code/` - Project-specific Claude Code settings and hooks
  - `hooks/` - Validation hooks that run automatically (registered in `.claude/settings.json`)
  - `settings.json` - Project configuration

## Rsync Architecture

This project uses **two separate exclude files** for different sync operations:

| File | Used By | Purpose |
|------|---------|---------|
| `.rsync-excludes-pull` | `make pull` | Less restrictive |
| `.rsync-excludes-push` | `make push` | More restrictive |

**Why separate files?**
- `make pull` downloads most files including `.storage/` (excluding sensitive auth files) for local reference
- `make push` writes never overwrites HA's runtime state (`.storage/`)

## What This Repo Can and Cannot Manage

### SAFE TO MANAGE (YAML files)
- `automations.yaml` - Automation definitions
- `scenes.yaml` - Scene definitions made in the UI (currently empty)
- `scripts.yaml` - Script definitions
- `configuration.yaml` - Main configuration
- `secrets.yaml` - Secret values
- `packages/` - Code-only feature packages (`!include_dir_named`, recursive; the
  package name is the file stem, so stems must be unique). The HA UI editors
  cannot change anything defined here.
  - `packages/lighting.yaml` - switch lighting (On = Adaptive Lighting, Up =
    Bright, Down = Cozy, Off): the "Lighting - remotes", fade-out and sleep mode
    automations and `script.lighting_button` (all button logic)
  - `packages/lighting_modes.yaml` - special modes: `script.lighting_mode` saves
    the lights and turns on a mode scene from `packages/modes/<mode>.yaml`
    (e.g. Halloween); `script.lighting_back_to_normal` restores them. Mode
    buttons go on the Fun view of `dashboards/home.yaml`
  - `packages/heating.yaml` - `binary_sensor.heating_on`: on while either heating
    system calls for heat (Hive `climate.thermostat` = upstairs and the rest of
    downstairs; NeoHub underfloor = Family room, Study, Utility room)
  - `packages/powercalc.yaml` - Powercalc (Marketplace) power/energy estimates per
    light; room totals `sensor.<room>_lights_power/_energy` built from HA areas
    (`include: area:`, filtered to lights and the dimmers' meters), summed into
    `sensor.all_lights_power/_energy`; Entertainment (by state) and
    Always on groups; `sensor.background_power` = all standby + wall modules +
    always on (Power tab, Background power subview). Off/unavailable states
    count as standby; don't set `unavailable_power` (it bypasses that).
    `sensor.total_power` = the seven non-overlapping segments (lights, TV and
    games, dehumidifier, wall switches and modules, always on,
    heating electrics keyed on `binary_sensor.heating_on`, the drying rack's
    plug in the Spare bedroom), with rolling
    `sensor.<segment>_last_24_hours` statistics sensors for the Overview.
    New YAML groups need a `unique_id` or the reference validator can't see them;
    reload with `powercalc.reload` (a brand-new `powercalc:` section needs a restart)
  - `packages/electricity_meter.yaml` - whole house measured by the frient
    EMIZB-141 on the meter LED (`sensor.electricity_meter_power/_energy`, 1000
    imp/kWh; energy set to the meter reading via
    `number.electricity_meter_current_summation` in Wh). `sensor.untracked_power`
    / `_last_24_hours` = meter minus `sensor.total_power`. The Energy panel (grid =
    the meter, devices = the seven segments) is stored in HA, not here:
    change it with websocket `energy/save_prefs`
  - `packages/tv.yaml` - the Family room LG webOS TV: `automation.tv_turn_on`
    answers the `webostv.turn_on` trigger with Wake-on-LAN, then presses Home
    (it otherwise wakes on the soundbar's HDMI); `script.tv_open_app` (spoken
    app names → `source_list`, turns the TV on first); `sensor.tv_app` (app or
    "Home screen"/"Off"). webOS can't report what's playing inside apps (LG
    confirmed; only Cast shows titles). TV, script and sensor are exposed to
    Assist. The Media view's remote is the Universal Remote Card (Marketplace)
  - `packages/music.yaml` - Spotify via Music Assistant (official app
    `d5369777_music_assistant`, UI at `/app/d5369777_music_assistant`; its
    settings live in the app, not here). The Soundbar is its only enabled
    player: `media_player.soundbar_music` (AirPlay; "Fake power control" so
    turn_off = stop, which the assistant uses for "stop the music"). Exposed to
    Assist with `sensor.music_playing` ("<title> by <artist>"/"Nothing").
    Play from HA with `music_assistant.play_media` (`media_id` "Artist - Title"
    or a Spotify URI). A paused player drops to idle after ~30 s
  - `packages/rooms/<room>.yaml` - each room's Bright and Cozy scenes, named
    "<Room> <scene>" so entity_ids are `scene.<room>_<scene>`
- `adaptive_lighting.yaml` - Adaptive Lighting (HACS) settings: defaults,
  profiles (lamp, ceiling, fade_out) and per-instance overrides. Not read by HA; `make
  push` applies it via `tools/adaptive_lighting_sync.py` (`--check` shows the
  differences), overwriting changes made in the UI

- `dashboards/home.yaml`, `dashboards/admin.yaml` - YAML-mode dashboards registered
  under `lovelace: dashboards:` in configuration.yaml (Home is the default panel;
  Admin is admin-only). Room buttons call `script.lighting_button` like the remotes.
  New rooms, lights, batteries and update entities must be added here by hand. The
  auto-generated Overview is kept but hidden from the sidebar. YAML dashboard edits
  need only a browser refresh; a new dashboard entry needs a restart.

To capture a scene someone tweaked in the app: read the light's state over the
REST API and write `state`, `brightness`, `color_mode` and `color_temp_kelvin` or
`xy_color` into the scene in `packages/rooms/`. Test lighting logic without
touching lights via `POST /api/services/script/lighting_button?return_response`
with `dry_run: true` (and optionally `assume_mode`).

### NEVER MODIFY LOCALLY (Runtime State)
These files in `.storage/` are managed by Home Assistant at runtime. Local modifications will be **overwritten** by HA on restart or ignored entirely.

### Entity/Device Changes (Require Confirmation)

Never edit `.storage/` files directly. Entity and device changes (renaming, removing
orphaned entities, deleting devices or integrations) may be made through the Home
Assistant API (REST or websocket, e.g. `config/entity_registry/remove`), but only
after the user has explicitly confirmed the specific change:
- First verify the target (e.g. check it is really stale, not just partially unavailable)
- State exactly what will be changed or removed, and wait for confirmation
- Run `make pull` afterwards so local `.storage/` reflects the change

The user can always make these changes manually in the UI instead:
- Settings → Devices & Services → Entities → Edit

### Prefer Doing It From Here Over the UI

Default to doing things from this session rather than sending the user to the HA UI.
If something can be done via SSH, the REST/websocket API, the Supervisor API or HACS
websocket commands, do it here (still confirming live-system changes as above). Only
hand a step to the user when it is genuinely UI-only, or needs a secret the user
must type themselves (e.g. a new third-party login). When a step needs a generated
secret (e.g. a backup encryption key), write it to a private file outside the repo
and never print it.

Useful non-UI routes:
- Config entries: `GET/DELETE /api/config/config_entries/entry[/<id>]`
- Entity registry: websocket `config/entity_registry/{get,update,remove}`
- People: websocket `person/list`, `person/update`
- Backups: websocket `backup/config/{info,update}`, action `backup.create_automatic`
- Add-on options: `POST http://supervisor/addons/<slug>/options` from the SSH add-on
  (resend the full options object)
- Marketplace (built-in HACS): websocket `marketplace/repository/info` (`repository_id`) and `marketplace/repository/install` (`repository`); repo ids are in `.storage/marketplace.repositories`
- The venv's aiohttp uses aiodns, which cannot resolve `.local` names; pass
  `aiohttp.TCPConnector(resolver=aiohttp.ThreadedResolver())`

### Reloading After YAML Changes
- Automations: `POST /api/services/automation/reload`
- Scenes: `POST /api/services/scene/reload`
- Scripts: `POST /api/services/script/reload`
- YAML helpers: `POST /api/services/input_select/reload` (etc.)
- Template sensors: `POST /api/services/template/reload`
- `make push` runs all of these (automations last); a brand-new integration
  section or the first `packages:` include needs a restart

## Workflow Rules

### Before Making Changes
1. Run `make pull` to ensure local files are current
2. Identify if the change affects YAML files or `.storage/` files
3. YAML files → edit locally, then `make push`
4. `.storage/` files → never edit directly; use the HA UI, or the HA API after explicit user confirmation

### Before Running `make push`
1. Validation runs automatically - do not push if validation fails
2. Only YAML configuration files will be synced (`.storage/` is protected)

### After `make push`
1. Reload the relevant HA components (automations, scenes, scripts)
2. Verify changes took effect in HA

## Available Commands

### Configuration Management
- `make pull` - Pull latest config from Home Assistant instance
- `make push` - Push local config to Home Assistant (with validation)
- `make backup` - Create backup of current config
- `make validate` - Run all validation tests

### Validation Tools
- `python tools/run_tests.py` - Run complete validation suite
- `python tools/yaml_validator.py` - YAML syntax validation only
- `python tools/reference_validator.py` - Entity/device reference validation
- `python tools/ha_official_validator.py` - Official HA configuration validation

### Entity Discovery Tools
- `make entities` - Explore available Home Assistant entities
- `python tools/entity_explorer.py` - Entity registry parser and explorer
  - `--search TERM` - Search entities by name, ID, or device class
  - `--domain DOMAIN` - Show entities from specific domain (e.g., climate, sensor)
  - `--area AREA` - Show entities from specific area
  - `--full` - Show complete detailed output

## Validation System

This project includes comprehensive validation to prevent invalid configurations:

### Core Goal

- Verify all agent-produced configuration and automation changes before saving YAML files to Home Assistant
- Never generate, save, or push YAML changes that fail validation
- Use a layered validation suite that combines Home Assistant's own validation with repository-specific validators

1. **YAML Syntax Validation** - Ensures proper YAML syntax with HA-specific tags
2. **Entity Reference Validation** - Checks that all referenced entities/devices exist
3. **Official HA Validation** - Uses Home Assistant's own validation tools

### Automated Validation Hooks

- **Post-Edit Hook**: Runs validation after editing any YAML files in `config/`
- **Pre-Push Hook**: Validates configuration before pushing to Home Assistant
- **Blocks invalid pushes**: Prevents uploading broken configurations

## Home Assistant Instance Details

- **Host**: Configure in Makefile `HA_HOST` variable
- **User**: Configure SSH access as needed
- **SSH Key**: Configure SSH key authentication
- **Config Path**: /config/ (standard HA path)
- **Version**: Compatible with Home Assistant Core 2024.x+

## Entity Registry

The system tracks entities across these domains:
- alarm_control_panel, binary_sensor, button, camera, climate
- device_tracker, event, image, light, lock, media_player
- number, person, scene, select, sensor, siren, switch
- time, tts, update, vacuum, water_heater, weather, zone

## Development Workflow

1. **Pull Latest**: `make pull` to sync from HA
2. **Edit Locally**: Modify files in `config/` directory
3. **Auto-Validation**: Hooks automatically validate on edits
4. **Test Changes**: `make validate` for full test suite
5. **Deploy**: `make push` to upload (blocked if validation fails)

## Key Features

- ✅ **Safe Deployments**: Pre-push validation prevents broken configs
- ✅ **Entity Validation**: Ensures all references point to real entities
- ✅ **Entity Discovery**: Advanced tools to explore and search available entities
- ✅ **Official HA Tools**: Uses Home Assistant's own validation
- ✅ **YAML Support**: Handles HA-specific tags (!include, !secret, !input)
- ✅ **Comprehensive Testing**: Multiple validation layers
- ✅ **Automated Hooks**: Validation runs automatically on file changes

## Important Notes

- **Never push without validation**: The hooks prevent this, but be aware
- **Blueprint files** use `!input` tags which are normal and expected
- **Secrets are skipped** during validation for security
- **SSH access required** for pull/push operations
- **Python venv required** for validation tools
- All python tools need to be run with `source venv/bin/activate && python <tool_path>`

## Troubleshooting

### Validation Fails
1. Check YAML syntax errors first
2. Verify entity references exist in `.storage/` files
3. Run individual validators to isolate issues
4. Check HA logs if official validation fails

### SSH Issues
1. Verify SSH key permissions: `chmod 600 ~/.ssh/your_key`
2. Test connection: `ssh your_homeassistant_host`
3. Check SSH config in `~/.ssh/config`

### Missing Dependencies
1. Activate venv: `source venv/bin/activate`
2. Install requirements: `pip install homeassistant voluptuous pyyaml`

## Security

- **SSH keys** are used for secure access
- **Secrets.yaml** is excluded from validation (contains sensitive data)
- **No credentials** are stored in this repository
- **Access tokens** in config are for authorized integrations

This system ensures you can confidently manage Home Assistant configurations with Claude while maintaining safety and reliability.

## Entity Naming Convention

Exception: whole-house and lighting helpers/scenes use plain names
(`input_select.house_mode`, `scene.<room>_<scene>`), not the `home_` prefix.

This Home Assistant setup uses a **standardized entity naming convention** for multi-location deployments:

### **Format: `location_room_device_sensor`**

**Structure:**
- **location**: `home`, `office`, `cabin`, etc.
- **room**: `basement`, `kitchen`, `living_room`, `main_bedroom`, `guest_bedroom`, `driveway`, etc.
- **device**: `motion`, `heatpump`, `sonos`, `lock`, `vacuum`, `water_heater`, `alarm`, etc.
- **sensor**: `battery`, `tamper`, `status`, `temperature`, `humidity`, `door`, `running`, etc.

### **Examples:**
```
binary_sensor.home_basement_motion_battery
binary_sensor.home_basement_motion_tamper
media_player.home_kitchen_sonos
media_player.office_main_bedroom_sonos
climate.home_living_room_heatpump
climate.office_living_room_thermostat
lock.home_front_door_august
sensor.office_driveway_camera_battery
vacuum.home_roborock
vacuum.office_roborock
```

### **Benefits:**
- **Clear location identification** - no ambiguity between properties
- **Consistent structure** - easy to predict entity names
- **Automation-friendly** - simple to target location-specific devices
- **Scalable** - supports additional locations or rooms

### **Implementation:**
- All location-based entities follow this convention
- Legacy entities have been systematically renamed
- New entities should follow this pattern
- Vendor prefixes (aquanta_, august_, etc.) are replaced with descriptive device names

### **Claude Code Integration:**
- When creating automations, always ask the user for input if there are multiple choices for sensors or devices
- Use the entity explorer tools to discover available entities before writing automations
- Follow the naming convention when suggesting entity names in automations
