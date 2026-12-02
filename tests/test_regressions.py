"""Bugs which were fixed, they should stay fixed."""
import pytest

from .conftest import (
    PACKAGE,
    SCRIPTS,
    add_cast,
    add_entity,
    base_variables,
    find_step,
    render_variables,
    walk_steps,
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


RESUME_VARIABLES = find_step(SCRIPTS["google_home_resume"]["sequence"], "Set variables to be used in the script")["variables"]


@pytest.mark.parametrize(
    ("settings", "seconds"),
    [
        ({"max_runtime": {"minutes": 10}}, 600),
        ({"max_runtime": 600}, 600),
        ({"max_runtime": "600"}, 600),
        ({"max_runtime": "00:10:00"}, 600),
        ({"max_runtime": None}, 0),
        ({}, 0),
    ],
)
def test_max_runtime_setting_in_seconds(settings, seconds):
    """max_runtime never reached the helper script, so it had no effect."""
    assert render_complex(RESUME_VARIABLES["max_runtime_seconds"], {"settings": settings}) == seconds


@pytest.mark.parametrize("script", ["google_home_resume", "google_home_voice"])
def test_max_runtime_is_passed_to_the_helper_script(script):
    calls = [
        s for s in walk_steps(SCRIPTS[script]["sequence"])
        if "script.google_home_resume_helper" in str(s.get("target")) and s["data"]["variables"].get("action_type") == "resume"
    ]
    assert calls
    assert all(c["data"]["variables"]["max_runtime_seconds"] == "{{ max_runtime_seconds }}" for c in calls)


@pytest.mark.parametrize(("values", "timeout"), [({"max_runtime_seconds": 600}, 600), ({"max_runtime_seconds": 0}, 31536000), ({}, 31536000)])
def test_helper_waits_at_most_max_runtime(values, timeout):
    wait = find_step(HELPER, "Wait until player is idle again, and all other scripts are finished")
    assert render_complex(wait["timeout"], values) == timeout


def test_helper_does_not_resume_after_max_runtime():
    variables = {"in_time": False, "ytube_resume": True, "state_changed": True, "resume": True, "data_volume": 0.5, "current_volume": 0.3}
    assert render_complex(find_step(HELPER, "Resume needed?")["if"], variables) is False
    assert render_complex(find_step(HELPER, "Restore volume in case volume has changed")["if"], variables) is False
    variables["in_time"] = True
    assert render_complex(find_step(HELPER, "Resume needed?")["if"], variables) is True
    assert render_complex(find_step(HELPER, "Restore volume in case volume has changed")["if"], variables) is True


def test_old_max_runtime_check_is_removed():
    assert "script_finished" not in str(SCRIPTS["google_home_resume_helper"])


EVENT = SCRIPTS["google_home_event"]["sequence"]


@pytest.mark.parametrize(("given", "expected"), [(0.3, 0.3), (30, 0.3), (100, 1.0), (None, None)])
@pytest.mark.usefixtures("no_undefined")
def test_event_script_stores_resume_volume(given, expected):
    """resume_volume was calculated, but never stored, so it had no effect."""
    add_cast(KITCHEN, "playing", volume_level=0.8, app_name="TuneIn", media_content_id="http://stream", media_artist="Radio")
    fields = {"resume_id": "away"} if given is None else {"resume_id": "away", "resume_volume": given}
    values = render_variables(EVENT[1]["variables"], base_variables(**fields))
    values = run_variables_until(EVENT[2]["choose"][1]["sequence"], None, values)
    stored = values["resume_data"][0]["player_data"][0]
    assert stored["volume_level"] == (0.8 if expected is None else expected)
