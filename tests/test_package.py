"""Structure of the package: it loads, all templates compile, and nothing refers to the old Spotcast anymore."""
import re

import pytest

from .conftest import ENV, PACKAGE, PACKAGE_FILE, SCRIPTS, walk_steps

RAW = PACKAGE_FILE.read_text(encoding="utf-8")


def all_strings(node, path="package"):
    """Yield (path, string) for every string in the package."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield from all_strings(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from all_strings(value, f"{path}[{index}]")
    elif isinstance(node, str):
        yield path, node


TEMPLATES = [(p, s) for p, s in all_strings(PACKAGE) if "{{" in s or "{%" in s]


def test_package_has_all_parts():
    assert set(SCRIPTS) == {"google_home_resume", "google_home_resume_helper", "google_home_voice", "google_home_event"}
    assert PACKAGE["automation"][0]["alias"] == "Google Home Automatic Resume"
    assert PACKAGE["template"][0]["binary_sensor"][0]["name"] == "Resume Data Google Home Event"


@pytest.mark.parametrize(("path", "source"), TEMPLATES, ids=[p for p, _ in TEMPLATES])
def test_template_compiles(path, source):
    ENV.parse(source)


def test_version_is_the_same_everywhere():
    version = SCRIPTS["google_home_resume"]["sequence"][0]["variables"]["version"]
    assert re.fullmatch(r"\d{4}\.\d{1,2}\.\d+", version)
    assert SCRIPTS["google_home_resume_helper"]["sequence"][0]["variables"]["version"] == version
    assert SCRIPTS["google_home_event"]["sequence"][0]["variables"]["version"] == version
    assert PACKAGE["automation"][0]["variables"]["version"] == version
    assert PACKAGE["template"][0]["binary_sensor"][0]["attributes"]["version"] == version


def test_readme_describes_the_current_version():
    version = SCRIPTS["google_home_resume"]["sequence"][0]["variables"]["version"]
    readme = (PACKAGE_FILE.parent / "readme.md").read_text(encoding="utf-8")
    latest = readme.split("## Latest version", 1)[1]
    assert re.search(r"^### (\S+)", latest, re.M).group(1) == version


@pytest.mark.parametrize(
    "old",
    ["spotcast.start", "primary_spotcast", "integration_entities('spotify')", "fondberg", "HA-configuration", "reload_config_entry"],
)
def test_no_references_to_the_old_spotcast_or_repository(old):
    assert old not in RAW


def test_uses_action_syntax():
    for path, step in steps_of_everything():
        assert "service" not in step or "event_type" in str(step), f"service: used in {path}"
    automation = PACKAGE["automation"][0]
    assert {"triggers", "conditions", "actions"} <= set(automation)
    assert all("trigger" in t and "platform" not in t for t in automation["triggers"])


def steps_of_everything():
    for name, script in SCRIPTS.items():
        for step in walk_steps(script["sequence"]):
            yield name, step
    for step in walk_steps(PACKAGE["automation"][0]["actions"]):
        yield "automation", step


def test_spotcast_refresh_runs_before_the_player_data_is_stored():
    """All scripts and the automation refresh Spotcast before player_data is determined."""
    sequences = {
        "google_home_resume": SCRIPTS["google_home_resume"]["sequence"],
        "google_home_voice": SCRIPTS["google_home_voice"]["sequence"],
        "google_home_event": SCRIPTS["google_home_event"]["sequence"][2]["choose"][1]["sequence"],
        "automation": PACKAGE["automation"][0]["actions"],
    }
    for name, sequence in sequences.items():
        aliases = [s.get("alias") for s in sequence]
        refresh = aliases.index("Refresh Spotcast data if multiple Spotify accounts are used")
        player_data = next(i for i, s in enumerate(sequence) if "player_data" in s.get("variables", {}))
        spotcast_active = next(i for i, s in enumerate(sequence) if "spotcast_active" in s.get("variables", {}) and i > refresh)
        assert refresh < spotcast_active < player_data, name


def test_only_transfer_playback_is_used_for_spotify():
    spotcast_actions = {step["action"] for _, step in steps_of_everything() if str(step.get("action", "")).startswith("spotcast.")}
    assert spotcast_actions == {"spotcast.transfer_playback"}
