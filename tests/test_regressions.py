"""Bugs which were fixed, they should stay fixed."""
import pytest

from .conftest import (
    PACKAGE,
    SCRIPTS,
    add_cast,
    add_entity,
    base_variables,
    find_step,
    render,
    render_complex,
    run_variables_until,
)

KITCHEN = "media_player.kitchen_hub"
LIVING = "media_player.living_hub"
HELPER = SCRIPTS["google_home_resume_helper"]["sequence"]
AUTOMATION = PACKAGE["automation"][0]


def test_resume_action_false_group_keeps_other_players():
    """The group name lacked an underscore, so the whole group was emptied."""
    add_entity("group.resume_action_false_ghresume_01kbcontextid0000000000000", "on", integration="group", entity_id=[KITCHEN, LIVING])
    step = find_step(HELPER, "Check if resume_action_false group exists")["then"][0]
    player = {"entity_id": KITCHEN, "members": []}
    entities = render_complex(step["data"]["entities"], base_variables(player=player))
    assert entities == [LIVING]


@pytest.mark.parametrize(("state", "finished"), [("idle", True), ("off", True), ("unavailable", True), ("playing", False)])
def test_wait_until_targets_are_idle_again(state, finished):
    add_cast(KITCHEN, state)
    repeat = find_step(SCRIPTS["google_home_resume"]["sequence"], "Perform actions defined in action")["repeat"]
    wait = find_step(repeat["sequence"], "Wait until targets are playing and idle again if needed")["then"][2]
    assert render_complex(wait["wait_template"], {"cast_target": [KITCHEN]}) is finished


@pytest.mark.parametrize("key", ["action", "service"])
def test_voice_script_without_resume_supports_action_and_service(key):
    perform = find_step(SCRIPTS["google_home_voice"]["sequence"], "Perform service calls defined in action")
    data = perform["repeat"]["sequence"][0]["variables"]["data"]
    item = {key: "script.goodnight", "data": {"brightness": 10}}
    variables = {"repeat": {"item": item}, "target_variable": True, "target_list": [KITCHEN]}
    assert render_complex(data, variables) == {"brightness": 10, "voice_target": KITCHEN}


def test_voice_script_with_resume_supports_action_and_service():
    step = find_step(SCRIPTS["google_home_voice"]["sequence"], "Send actions using Google Home Resume script")
    template = step["data"]["variables"]["action"]
    actions = [{"action": "script.turn_on", "target": {"entity_id": "script.x"}}, {"service": "tts.speak"}]
    result = render_complex(template, {"actions": actions, "target_variable": True, "target_list": [KITCHEN]})
    assert [a["service"] for a in result] == ["script.turn_on", "tts.speak"]
    assert result[0]["data"] == {"variables": {"voice_target": KITCHEN}}


@pytest.mark.parametrize(
    ("settings", "enabled", "dashboard"),
    [
        (None, True, True),
        ({}, True, True),
        ({"enable_automation": False}, False, True),
        ({"enable_automation": True, "dashboard_cast": False}, True, False),
    ],
)
def test_automation_conditions_with_missing_settings(settings, enabled, dashboard):
    enable, _, dashboard_cast = AUTOMATION["conditions"]
    assert render_complex(enable["value_template"], {"settings": settings}) is enabled
    trigger = {"id": "cast"}
    assert render_complex(dashboard_cast["value_template"], {"settings": settings, "trigger": trigger}) is dashboard


def test_announce_volume_when_script_has_no_settings():
    add_entity("script.google_home_resume", "off")
    announce = AUTOMATION["triggers"][0]["variables"]["announce_volume"]
    assert render(announce).strip() == "None"
    add_entity("script.google_home_resume", "off", settings={"announce_volume_automation": 0.4})
    assert render_complex(announce, {}) == 0.4


def test_wait_for_idle_before_announce_volume_has_a_timeout():
    step = next(s for s in AUTOMATION["actions"] if "announce_volume" in str(s.get("if", "")))
    assert step["then"][0]["timeout"]


@pytest.mark.usefixtures("no_undefined")
def test_event_script_stores_data_when_nothing_was_stored_before():
    add_cast(KITCHEN, "idle")
    store = SCRIPTS["google_home_event"]["sequence"][2]["choose"][1]["sequence"]
    values = run_variables_until(store, None, base_variables(resume_id="away"))
    assert [d["resume_id"] for d in values["resume_data"]] == ["away"]


def test_event_script_resume_with_unknown_resume_id():
    add_cast(KITCHEN, "idle")
    add_entity("binary_sensor.resume_data_google_home_event", "off")
    resume = SCRIPTS["google_home_event"]["sequence"][2]["choose"][2]["sequence"]
    values = run_variables_until(resume, None, base_variables(resume_id="away", target_list=[KITCHEN]))
    assert values["players_to_resume"] == []


def test_event_script_settings_can_be_empty():
    add_cast(KITCHEN, "idle")
    store = SCRIPTS["google_home_event"]["sequence"][2]["choose"][1]["sequence"]
    store = [dict(s, variables=dict(s["variables"], settings=None)) if s.get("variables", {}).get("data_source") else s for s in store]
    values = run_variables_until(store, None, base_variables(resume_id="away"))
    assert values["settings"] == {}
    assert values["player_data"][0]["entity_id"] == KITCHEN
