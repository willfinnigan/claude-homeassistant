"""Unit tests for reference_validator.py.

Tests for entity reference validation, specifically:
1. Template entities use default_entity_id/name (NOT unique_id)
2. Automation id is NOT treated as entity_id
3. zone.* references (except zone.home) are validated
4. persistent_notification.* references are validated
"""

# pylint: disable=import-error,redefined-outer-name

import json
import shutil
import tempfile
from pathlib import Path

import pytest
import yaml

from tools.reference_validator import ReferenceValidator


@pytest.fixture
def temp_config_dir():
    """Create a temporary config directory for testing."""
    temp = Path(tempfile.mkdtemp(prefix="validator_test_"))
    storage = temp / ".storage"
    storage.mkdir()

    # Create minimal entity registry
    entity_registry = {
        "data": {
            "entities": [
                {"entity_id": "light.living_room", "id": "abc123"},
                {"entity_id": "sensor.temperature", "id": "def456"},
            ]
        }
    }
    (storage / "core.entity_registry").write_text(json.dumps(entity_registry))

    # Create minimal device registry
    device_registry = {"data": {"devices": []}}
    (storage / "core.device_registry").write_text(json.dumps(device_registry))

    yield temp
    if temp.exists():
        shutil.rmtree(temp)


class TestTemplateEntityDerivation:
    """Tests for template entity ID derivation."""

    def test_unique_id_not_used_for_entity_derivation(self, temp_config_dir):
        """Does not use unique_id to derive entity_id."""
        config = {
            "template": [
                {
                    "sensor": [
                        {
                            "name": "My Sensor",
                            "unique_id": "my_unique_sensor_id",
                            "state": "{{ 42 }}",
                        }
                    ]
                }
            ]
        }
        (temp_config_dir / "configuration.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        # Should derive from name, NOT unique_id
        assert "sensor.my_sensor" in entities
        assert "sensor.my_unique_sensor_id" not in entities

    def test_default_entity_id_used_when_present(self, temp_config_dir):
        """Uses default_entity_id when present."""
        config = {
            "template": [
                {
                    "sensor": [
                        {
                            "name": "My Sensor",
                            "default_entity_id": "custom_sensor_name",
                            "unique_id": "my_unique_id",
                            "state": "{{ 42 }}",
                        }
                    ]
                }
            ]
        }
        (temp_config_dir / "configuration.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        # Should use default_entity_id
        assert "sensor.custom_sensor_name" in entities
        # Should NOT use unique_id or name
        assert "sensor.my_unique_id" not in entities
        assert "sensor.my_sensor" not in entities

    def test_name_used_when_no_default_entity_id(self, temp_config_dir):
        """Name should be slugified when no default_entity_id."""
        config = {
            "template": [
                {
                    "sensor": [
                        {
                            "name": "Living Room Temperature",
                            "state": "{{ 72 }}",
                        }
                    ]
                }
            ]
        }
        (temp_config_dir / "configuration.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "sensor.living_room_temperature" in entities


class TestAutomationEntityDerivation:
    """Tests for automation entity ID derivation."""

    def test_automation_id_not_used_as_entity_id(self, temp_config_dir):
        """Automation 'id' field should NOT be used as entity_id."""
        automations = [
            {
                "id": "1234567890",
                "alias": "Turn On Lights",
                "trigger": [],
                "action": [],
            }
        ]
        (temp_config_dir / "automations.yaml").write_text(yaml.dump(automations))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        # Should NOT create entity from id
        assert "automation.1234567890" not in entities
        # Should create entity from alias
        assert "automation.turn_on_lights" in entities

    def test_automation_alias_slugified(self, temp_config_dir):
        """Automation alias should be properly slugified."""
        automations = [
            {
                "id": "abc123",
                "alias": "My-Complex Automation Name!",
                "trigger": [],
                "action": [],
            }
        ]
        (temp_config_dir / "automations.yaml").write_text(yaml.dump(automations))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        # Special chars removed, spaces/dashes become underscores
        assert "automation.my_complex_automation_name" in entities


class TestConfigEntityObjectIdValidation:
    """Tests that config-defined entities only accept valid object IDs."""

    def test_groups_yaml_ignores_invalid_object_ids(self, temp_config_dir):
        """Only valid group object IDs from groups.yaml should be tracked."""
        groups = {
            "valid_group": {"name": "Valid Group"},
            "Invalid Group": {"name": "Invalid Group"},
            "UPPERCASE_GROUP": {"name": "Uppercase Group"},
        }
        (temp_config_dir / "groups.yaml").write_text(yaml.dump(groups))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "group.valid_group" in entities
        assert "group.Invalid Group" not in entities
        assert "group.UPPERCASE_GROUP" not in entities

    def test_configuration_helpers_ignore_invalid_object_ids(self, temp_config_dir):
        """Only valid group/input helper keys from configuration.yaml are tracked."""
        config = {
            "group": {
                "kitchen_lights": {"name": "Kitchen Lights"},
                "Kitchen Lights": {"name": "Invalid Group Key"},
            },
            "input_boolean": {
                "vacation_mode": {"name": "Vacation Mode"},
                "Vacation Mode": {"name": "Invalid Helper Key"},
            },
        }
        (temp_config_dir / "configuration.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "group.kitchen_lights" in entities
        assert "group.Kitchen Lights" not in entities
        assert "input_boolean.vacation_mode" in entities
        assert "input_boolean.Vacation Mode" not in entities

        bad_reference = {
            "automation": [
                {
                    "trigger": {
                        "platform": "state",
                        "entity_id": "input_boolean.Vacation Mode",
                    },
                    "action": [],
                }
            ]
        }
        bad_file = temp_config_dir / "bad_reference.yaml"
        bad_file.write_text(yaml.dump(bad_reference))

        bad_validator = ReferenceValidator(str(temp_config_dir))
        assert not bad_validator.validate_file_references(bad_file)
        assert "input_boolean.Vacation Mode" in " ".join(bad_validator.errors)

        good_reference = {
            "automation": [
                {
                    "trigger": {
                        "platform": "state",
                        "entity_id": "input_boolean.vacation_mode",
                    },
                    "action": [],
                }
            ]
        }
        good_file = temp_config_dir / "good_reference.yaml"
        good_file.write_text(yaml.dump(good_reference))

        good_validator = ReferenceValidator(str(temp_config_dir))
        assert good_validator.validate_file_references(good_file)
        assert not good_validator.errors

    def test_legacy_template_sensors_ignore_invalid_object_ids(self, temp_config_dir):
        """Legacy template sensor keys must be valid object IDs."""
        config = {
            "sensor": [
                {
                    "platform": "template",
                    "sensors": {
                        "valid_sensor_name": {
                            "friendly_name": "Valid Sensor",
                            "value_template": "{{ 1 }}",
                        },
                        "Bad Name": {
                            "friendly_name": "Invalid Sensor",
                            "value_template": "{{ 2 }}",
                        },
                    },
                }
            ]
        }
        (temp_config_dir / "configuration.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "sensor.valid_sensor_name" in entities
        assert "sensor.Bad Name" not in entities

        bad_reference = {
            "automation": [
                {
                    "trigger": {
                        "platform": "state",
                        "entity_id": "sensor.Bad Name",
                    },
                    "action": [],
                }
            ]
        }
        bad_file = temp_config_dir / "bad_legacy_template_reference.yaml"
        bad_file.write_text(yaml.dump(bad_reference))

        bad_validator = ReferenceValidator(str(temp_config_dir))
        assert not bad_validator.validate_file_references(bad_file)
        assert "sensor.Bad Name" in " ".join(bad_validator.errors)

    def test_scripts_yaml_ignores_invalid_object_ids(self, temp_config_dir):
        """Script entities derived from scripts.yaml must use valid object IDs."""
        scripts = {
            "good_script": {"sequence": []},
            "Bad Script": {"sequence": []},
        }
        (temp_config_dir / "scripts.yaml").write_text(yaml.dump(scripts))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "script.good_script" in entities
        assert "script.Bad Script" not in entities

        bad_reference = {
            "automation": [
                {
                    "trigger": {
                        "platform": "state",
                        "entity_id": "script.Bad Script",
                    },
                    "action": [],
                }
            ]
        }
        bad_file = temp_config_dir / "bad_script_reference.yaml"
        bad_file.write_text(yaml.dump(bad_reference))

        bad_validator = ReferenceValidator(str(temp_config_dir))
        assert not bad_validator.validate_file_references(bad_file)
        assert "script.Bad Script" in " ".join(bad_validator.errors)


class TestSceneEntityDerivation:
    """Tests for scene entity ID derivation."""

    def test_scene_id_not_used_as_entity_id(self, temp_config_dir):
        """Scene 'id' field should NOT be used as entity_id."""
        scenes = [
            {
                "id": "1234567890",
                "name": "Movie Time!",
                "entities": {},
            }
        ]
        (temp_config_dir / "scenes.yaml").write_text(yaml.dump(scenes))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "scene.1234567890" not in entities
        assert "scene.movie_time" in entities


class TestSceneEntityReferences:
    """Tests that lights listed inside scene bodies are validated."""

    def test_unknown_light_in_scene_body_produces_error(self, temp_config_dir):
        """Scene `entities:` is a dict keyed by entity_id; the keys are checked."""
        scenes = [
            {
                "id": "1",
                "name": "Chill",
                "entities": {
                    "light.living_room": {"state": "on", "brightness": 100},
                    "light.removed_lamp": {"state": "on"},
                },
            }
        ]
        (temp_config_dir / "scenes.yaml").write_text(yaml.dump(scenes))

        validator = ReferenceValidator(str(temp_config_dir))
        assert validator.validate_all() is False
        errors = " ".join(validator.errors)
        assert "light.removed_lamp" in errors
        assert "light.living_room" not in errors

    def test_scene_attribute_values_are_not_treated_as_entities(self, temp_config_dir):
        """Attribute values inside a scene body are not entity references."""
        scenes = [
            {
                "id": "1",
                "name": "Chill",
                "entities": {
                    "light.living_room": {"state": "on", "effect_list": ["a.b"]}
                },
            }
        ]
        (temp_config_dir / "scenes.yaml").write_text(yaml.dump(scenes))

        validator = ReferenceValidator(str(temp_config_dir))
        assert validator.validate_all() is True


class TestVariableEntityReferences:
    """Tests that literal entity_ids in `variables` lookup tables are validated."""

    def test_unknown_light_in_variables_produces_error(self, temp_config_dir):
        """A typo in a variables table is caught, plain words are ignored."""
        scripts = {
            "lighting": {
                "variables": {
                    "rooms": {
                        "lounge": {"lamp": "light.living_room"},
                        "den": {"lamp": "light.den_lamp_typo"},
                    },
                    "categories": {"on": ["standard", "relax"]},
                },
                "sequence": [],
            }
        }
        (temp_config_dir / "scripts.yaml").write_text(yaml.dump(scripts))

        validator = ReferenceValidator(str(temp_config_dir))
        assert validator.validate_all() is False
        errors = " ".join(validator.errors)
        assert "light.den_lamp_typo" in errors
        assert "light.living_room" not in errors
        assert "standard" not in errors


class TestPackages:
    """Tests for entities defined in and referenced from packages/."""

    def _write_package(self, config_dir, relative, data):
        path = config_dir / "packages" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.dump(data))
        return path

    def test_package_definitions_are_known_entities(self, temp_config_dir):
        """Helpers, scripts, automations and scenes in nested packages count."""
        self._write_package(
            temp_config_dir,
            "lighting.yaml",
            {
                "input_select": {"house_mode": {"options": ["day", "night"]}},
                "script": {"lighting_button": {"sequence": []}},
                "automation": [{"id": "x", "alias": "Lighting remotes"}],
            },
        )
        self._write_package(
            temp_config_dir,
            "rooms/den.yaml",
            {"scene": [{"id": "den_relax", "name": "Den relax", "entities": {}}]},
        )

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "input_select.house_mode" in entities
        assert "script.lighting_button" in entities
        assert "automation.lighting_remotes" in entities
        assert "scene.den_relax" in entities

    def test_package_files_are_validated(self, temp_config_dir):
        """References inside package files are checked like top-level files."""
        self._write_package(
            temp_config_dir,
            "rooms/den.yaml",
            {
                "scene": [
                    {
                        "id": "den_relax",
                        "name": "Den relax",
                        "entities": {"light.den_lamp": {"state": "on"}},
                    }
                ]
            },
        )

        validator = ReferenceValidator(str(temp_config_dir))
        assert validator.validate_all() is False
        assert "light.den_lamp" in " ".join(validator.errors)

    def test_duplicate_package_names_warn(self, temp_config_dir):
        """HA names packages by file stem, so duplicate stems collide."""
        self._write_package(temp_config_dir, "den.yaml", {})
        self._write_package(temp_config_dir, "rooms/den.yaml", {})

        validator = ReferenceValidator(str(temp_config_dir))
        validator.get_config_defined_entities()

        assert any("duplicates" in warning for warning in validator.warnings)


class TestNoIntegrationDomainSkip:
    """Tests that integration domains are not blindly accepted."""

    def test_unknown_weather_entity_produces_error(self, temp_config_dir):
        """Unknown weather.* should produce validation errors."""
        config = {
            "automation": [
                {
                    "trigger": {
                        "platform": "state",
                        "entity_id": "weather.fake_weather",
                    },
                    "action": [],
                }
            ]
        }
        (temp_config_dir / "test_config.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        validator.validate_file_references(temp_config_dir / "test_config.yaml")

        error_messages = " ".join(validator.errors)
        assert "weather.fake_weather" in error_messages


class TestRestoreStateFallback:
    """Tests for restore state diagnostics behavior."""

    def test_entity_in_restore_state_still_fails_validation(self, temp_config_dir):
        """Unknown entities in restore state should still fail validation."""
        restore_payload = {"data": [{"state": {"entity_id": "sensor.restored_entity"}}]}
        (temp_config_dir / ".storage" / "core.restore_state").write_text(
            json.dumps(restore_payload)
        )

        config = {
            "automation": [
                {
                    "trigger": {
                        "platform": "state",
                        "entity_id": "sensor.restored_entity",
                    },
                    "action": [],
                }
            ]
        }
        (temp_config_dir / "test_config.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        assert not validator.validate_file_references(
            temp_config_dir / "test_config.yaml"
        )

        error_messages = " ".join(validator.errors)
        assert "sensor.restored_entity" in error_messages

        warning_messages = " ".join(validator.warnings)
        assert "sensor.restored_entity" in warning_messages


class TestZoneValidation:
    """Tests for zone entity validation."""

    def test_zone_home_is_builtin(self, temp_config_dir):
        """Recognizes zone.home as a built-in."""
        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "zone.home" in entities

    def test_unknown_zone_produces_error(self, temp_config_dir):
        """Unknown zone.* references should produce validation errors."""
        # Use entity_id field to reference a zone - this is how zones
        # are referenced in conditions and other places
        config = {
            "automation": [
                {
                    "condition": {
                        "condition": "zone",
                        "entity_id": "zone.nonexistent_zone",
                    },
                    "action": [],
                }
            ]
        }
        (temp_config_dir / "test_config.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        validator.validate_file_references(temp_config_dir / "test_config.yaml")

        # Should have an error for the unknown zone
        error_messages = " ".join(validator.errors)
        assert "zone.nonexistent_zone" in error_messages

    def test_zone_not_in_builtin_domains(self, temp_config_dir):
        """Does not treat zone as a built-in domain."""
        validator = ReferenceValidator(str(temp_config_dir))

        assert "zone" not in validator.BUILTIN_DOMAINS
        assert not validator.is_builtin_domain("zone.some_zone")

    def test_configured_zone_is_valid(self, temp_config_dir):
        """Zones defined in configuration should be recognized."""
        config = {
            "zone": [
                {"name": "Work", "latitude": 40.0, "longitude": -74.0, "radius": 100}
            ]
        }
        (temp_config_dir / "configuration.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "zone.work" in entities

    def test_storage_zone_is_valid(self, temp_config_dir):
        """Zones defined in storage (UI) should be recognized."""
        zone_storage = {
            "data": {
                "items": [{"name": "Office", "latitude": 40.0, "longitude": -74.0}]
            }
        }
        (temp_config_dir / ".storage" / "core.zone").write_text(
            json.dumps(zone_storage)
        )

        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "zone.office" in entities


class TestPersistentNotificationValidation:
    """Tests for persistent_notification entity validation."""

    def test_persistent_notification_not_in_builtin_domains(self, temp_config_dir):
        """Does not treat persistent_notification as a built-in domain."""
        validator = ReferenceValidator(str(temp_config_dir))

        assert "persistent_notification" not in validator.BUILTIN_DOMAINS
        assert not validator.is_builtin_domain("persistent_notification.test")

    def test_unknown_persistent_notification_produces_error(self, temp_config_dir):
        """Unknown persistent_notification.* should produce validation errors."""
        config = {
            "automation": [
                {
                    "trigger": {
                        "platform": "state",
                        "entity_id": "persistent_notification.fake_notification",
                    },
                    "action": [],
                }
            ]
        }
        (temp_config_dir / "test_config.yaml").write_text(yaml.dump(config))

        validator = ReferenceValidator(str(temp_config_dir))
        validator.validate_file_references(temp_config_dir / "test_config.yaml")

        # Should have an error for the unknown persistent_notification
        error_messages = " ".join(validator.errors)
        assert "persistent_notification.fake_notification" in error_messages


class TestBuiltinEntities:
    """Tests for built-in entity handling."""

    def test_sun_sun_is_builtin(self, temp_config_dir):
        """Recognizes sun.sun as built-in."""
        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "sun.sun" in entities

    def test_zone_home_is_builtin(self, temp_config_dir):
        """Recognizes zone.home as built-in."""
        validator = ReferenceValidator(str(temp_config_dir))
        entities = validator.get_config_defined_entities()

        assert "zone.home" in entities

    def test_builtin_domains_is_empty(self, temp_config_dir):
        """BUILTIN_DOMAINS should be empty (no domain-wide skips)."""
        validator = ReferenceValidator(str(temp_config_dir))

        assert len(validator.BUILTIN_DOMAINS) == 0


class TestDashboards:
    """Tests for YAML-mode dashboards (lovelace: dashboards: in configuration)."""

    def _write_dashboard(self, config_dir, cards, register=True, badges=None):
        path = config_dir / "dashboards" / "home.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        view = {"type": "sections", "sections": [{"type": "grid", "cards": cards}]}
        if badges is not None:
            view["badges"] = badges
        path.write_text(yaml.dump({"views": [view]}))
        if register:
            dashboards = {
                "home-main": {
                    "mode": "yaml",
                    "filename": "dashboards/home.yaml",
                    "title": "Home",
                }
            }
            (config_dir / "configuration.yaml").write_text(
                yaml.dump({"lovelace": {"dashboards": dashboards}})
            )
        return path

    def _errors_for(self, config_dir):
        validator = ReferenceValidator(str(config_dir))
        valid = validator.validate_all()
        return valid, " ".join(validator.errors)

    def test_known_card_entity_passes(self, temp_config_dir):
        """A card naming an existing entity is valid."""
        self._write_dashboard(
            temp_config_dir, [{"type": "tile", "entity": "light.living_room"}]
        )
        assert self._errors_for(temp_config_dir)[0] is True

    def test_unknown_card_entity_is_reported(self, temp_config_dir):
        """A card's single "entity" key is checked."""
        self._write_dashboard(
            temp_config_dir,
            [
                {"type": "tile", "entity": "light.den_lamp"},
                {"type": "heading", "heading": "Den", "icon": "mdi:sofa"},
            ],
        )
        valid, errors = self._errors_for(temp_config_dir)
        assert valid is False
        assert "light.den_lamp" in errors

    def test_malformed_card_entity_is_reported(self, temp_config_dir):
        """Typos that are not valid entity ids are reported, not skipped."""
        self._write_dashboard(
            temp_config_dir, [{"type": "tile", "entity": "Light.Den"}]
        )
        valid, errors = self._errors_for(temp_config_dir)
        assert valid is False
        assert "Light.Den" in errors

    def test_entity_rows_and_badges_are_checked(self, temp_config_dir):
        """Entities given as {entity: ...} rows and badges are checked."""
        self._write_dashboard(
            temp_config_dir,
            [
                {
                    "type": "history-graph",
                    "entities": [{"entity": "sensor.den_temperature", "name": "Den"}],
                },
                {
                    "type": "heading",
                    "heading": "Den",
                    "badges": [{"type": "entity", "entity": "sensor.den_humidity"}],
                },
            ],
            badges=["person.nobody"],
        )
        valid, errors = self._errors_for(temp_config_dir)
        assert valid is False
        for entity in (
            "sensor.den_temperature",
            "sensor.den_humidity",
            "person.nobody",
        ):
            assert entity in errors

    def test_templates_are_skipped(self, temp_config_dir):
        """Template values under "entity" are not entity ids."""
        self._write_dashboard(
            temp_config_dir, [{"type": "tile", "entity": "{{ 'light.den_lamp' }}"}]
        )
        assert self._errors_for(temp_config_dir)[0] is True

    def test_unregistered_dashboard_files_are_ignored(self, temp_config_dir):
        """Only dashboards HA loads (listed in configuration.yaml) are checked."""
        self._write_dashboard(
            temp_config_dir,
            [{"type": "tile", "entity": "light.den_lamp"}],
            register=False,
        )
        assert self._errors_for(temp_config_dir)[0] is True

    def test_blueprint_entity_selector_is_not_an_entity(self, temp_config_dir):
        """An automation-side "entity:" selector dict is not a reference."""
        (temp_config_dir / "scripts.yaml").write_text(
            yaml.dump(
                {
                    "pick": {
                        "fields": {
                            "target": {"selector": {"entity": {"domain": "light"}}}
                        },
                        "sequence": [],
                    }
                }
            )
        )
        assert self._errors_for(temp_config_dir)[0] is True
