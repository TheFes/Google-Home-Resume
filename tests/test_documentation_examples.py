"""The script calls in the documentation must be understood by the script.

The YAML code blocks are read from the documentation itself, so they can't
drift from the package. For every example the cast entities it mentions are
created, and the variables of the Google Home Resume script are rendered.
"""
import re
from pathlib import Path

import pytest
import yaml

from .conftest import add_cast, base_variables, run_variables_until

ROOT = Path(__file__).resolve().parent.parent
DOCS = [
    ROOT / "docs" / "google_home_resume.md",
    ROOT / "docs" / "examples" / "examples_google_home_resume.md",
    ROOT / "docs" / "llm_reference.md",
]


def script_calls():
    """Yield (id, data) for every call of script.google_home_resume in the docs."""
    for path in DOCS:
        blocks = re.findall(r"^```yaml\n(.*?)^```", path.read_text(encoding="utf-8"), re.M | re.S)
        for index, block in enumerate(blocks):
            try:
                content = yaml.safe_load(block)
            except yaml.YAMLError:
                continue
            for item in content if isinstance(content, list) else [content]:
                data = script_data(item)
                if data is not None:
                    yield f"{path.name}#{index}", data


def script_data(item):
    if not isinstance(item, dict):
        return None
    action = item.get("action") or item.get("service")
    data = item.get("data") or {}
    if action == "script.google_home_resume":
        return data
    if action == "script.turn_on" and "google_home_resume" in str(item.get("target")):
        return data.get("variables")
    return None


CALLS = list(script_calls())


def media_players(node) -> list:
    """All media_player entity_ids used as entity_id in the example."""
    found = set()
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("entity_id", "media_player_entity_id"):
                values = value if isinstance(value, list) else str(value).replace(" ", "").split(",")
                found.update(v for v in values if v.startswith("media_player."))
            else:
                found.update(media_players(value))
    elif isinstance(node, list):
        for value in node:
            found.update(media_players(value))
    return sorted(found)


def test_examples_are_found():
    assert len(CALLS) >= 6


@pytest.mark.parametrize(("name", "data"), CALLS, ids=[name for name, _ in CALLS])
def test_example(name, data):
    players = media_players(data)
    for entity_id in players:
        add_cast(entity_id, "idle")
    values = base_variables(settings={"dummy_player": "media_player.vlc_telnet"}, **data)
    values = run_variables_until("google_home_resume", None, values)
    assert len(values["actions"]) == len(data["action"] if isinstance(data["action"], list) else [data["action"]])
    assert values["no_action_count"] == 0
    # every cast player in the example is a target (the dummy player is not a cast player)
    expected = [p for p in players if p != "media_player.vlc_telnet"]
    assert sorted(values["target_list"]) == expected
