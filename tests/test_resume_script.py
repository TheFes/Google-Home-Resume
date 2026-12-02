"""Actions, targets and players to resume of the Google Home Resume script."""
import pytest

from .conftest import (
    NOW,
    SCRIPTS,
    add_cast,
    add_device,
    add_entity,
    base_variables,
    find_step,
    render,
    render_complex,
    run_variables_until,
)

KITCHEN = "media_player.kitchen_hub"
LIVING = "media_player.living_hub"
BEDROOM = "media_player.bedroom_mini"
GROUP = "media_player.downstairs"
GROUPS = {GROUP: [KITCHEN, LIVING]}
MAIN = SCRIPTS["google_home_resume"]["sequence"]


def resume(action, settings=None, **extra):
    values = base_variables(settings=settings if settings is not None else {}, action=action, **extra)
    return run_variables_until("google_home_resume", None, values)


def radio(entity_id, artist="NPO Radio 2", **attributes):
    return add_cast(
        entity_id,
        "playing",
        device_class="speaker",
        app_name="TuneIn",
        media_content_id="http://icecast.omroep.nl/radio2-bb-mp3",
        media_content_type="music",
        media_artist=artist,
        media_title="Live",
        entity_picture="/api/media_player_proxy/x",
        media_position=0,
        media_position_updated_at=NOW,
        **attributes,
    )


def tts(entity_id):
    return {"action": "tts.speak", "target": {"entity_id": "tts.cloud"}, "data": {"media_player_entity_id": entity_id, "message": "Hello"}}


# ---------------------------------------------------------------------------
# actions
# ---------------------------------------------------------------------------

ACTIONS = find_step(MAIN, "Set variables for actions")["variables"]


@pytest.mark.parametrize(
    ("action", "count", "skipped"),
    [
        ({"action": "media_player.media_stop"}, 1, 0),
        ({"service": "media_player.media_stop"}, 1, 0),
        ([{"service": "light.turn_on"}, {"action": "tts.speak"}], 2, 0),
        ([{"action": "tts.speak"}, {"delay": 2}, {"wait_template": "{{ true }}"}], 1, 2),
        ([], 0, 0),
        (None, 0, 0),
    ],
)
def test_actions_are_split_from_other_items(action, count, skipped):
    values = render_complex_block(ACTIONS, {"action": action})
    assert len(values["actions"]) == count
    assert values["no_action_count"] == skipped


def test_warning_reports_the_total_number_of_items():
    step = find_step(MAIN, "Wrong actions provided")
    message = step["choose"][1]["sequence"][0]["data"]["message"]
    assert render(message, actions=[{"action": "tts.speak"}], no_action_count=2).strip() == "2 out of 3 items were not performed because they are not actions."


def render_complex_block(block, values):
    values = dict(values)
    for name, source in block.items():
        values[name] = render_complex(source, values)
    return values


# ---------------------------------------------------------------------------
# targets
# ---------------------------------------------------------------------------


@pytest.mark.usefixtures("no_undefined")
def test_tts_speak_target_is_the_media_player():
    radio(KITCHEN)
    add_cast(LIVING)
    values = resume([tts(KITCHEN)])
    assert values["target_list"] == [KITCHEN]
    assert values["players_to_resume"] == [KITCHEN]
    assert values["target_not_playing"] == []


def test_targets_from_action_target_data_and_extra():
    for entity in (KITCHEN, LIVING, BEDROOM):
        add_cast(entity)
    action = [
        {"action": "media_player.play_media", "target": {"entity_id": KITCHEN}, "data": {}},
        {"action": "media_player.play_media", "data": {"entity_id": f"{LIVING}, light.hallway"}},
        {"action": "script.play_sound", "extra": {"entity_id": [BEDROOM]}},
    ]
    assert sorted(resume(action)["target_list"]) == sorted([KITCHEN, LIVING, BEDROOM])


def test_target_field_with_area_and_device():
    add_device("device_kitchen", "Kitchen Hub", area="kitchen")
    add_entity(KITCHEN, "idle", integration="cast", config_entry="cast", device="device_kitchen", friendly_name="Kitchen Hub")
    add_cast(BEDROOM)
    add_entity("light.kitchen", "on", area="kitchen")
    action = [{"action": "script.play_sound"}]
    values = resume(action, target={"area_id": "kitchen", "device_id": "device_bedroom_mini"})
    assert sorted(values["target_list"]) == [BEDROOM, KITCHEN]
    assert sorted(values["target_not_playing"]) == [BEDROOM, KITCHEN]


def test_group_target_does_not_also_target_its_members():
    for entity in (KITCHEN, LIVING, GROUP):
        add_cast(entity)
    action = [{"action": "media_player.play_media", "target": {"entity_id": [GROUP, KITCHEN]}}]
    values = resume(action, settings={"speaker_groups": GROUPS})
    assert values["target_list"] == [GROUP]
    # the members are turned on and get their volume restored
    assert sorted(values["target_not_playing"]) == [KITCHEN, LIVING]


def test_playing_group_is_resumed_instead_of_its_members():
    radio(KITCHEN)
    radio(LIVING)
    radio(GROUP)
    values = resume([tts(KITCHEN)], settings={"speaker_groups": GROUPS})
    group = next(p for p in values["player_data"] if p["entity_id"] == GROUP)
    member = next(p for p in values["player_data"] if p["entity_id"] == KITCHEN)
    assert group["type"] == "group" and group["state"] == "playing"
    assert member["type"] == "playing_member"
    assert values["players_to_resume"] == [GROUP]


def test_radio_data_overrides_title_and_picture():
    radio(KITCHEN)
    settings = {"radio_data": {"NPO Radio 2": {"picture": "https://example.com/r2.png", "title": "Er is maar een"}}}
    kitchen = resume([tts(KITCHEN)], settings=settings)["player_data"][0]
    assert kitchen["media_title"] == "Er is maar een"
    assert kitchen["entity_picture"] == "https://example.com/r2.png"
    assert kitchen["media_content_id"].startswith("http")


def test_volume_of_players_which_are_off_uses_default_volume():
    add_cast(KITCHEN, "off", volume_level=None)
    values = resume([tts(KITCHEN)], settings={"default_volume_level": 0.4})
    assert values["target_no_volume"] == [KITCHEN]
    assert values["player_data"][0]["volume_level"] == 0.4


# ---------------------------------------------------------------------------
# players which are already being resumed by another run
# ---------------------------------------------------------------------------


def test_player_which_is_already_being_resumed_is_not_resumed_again():
    """The TTS of the first run should not be resumed by the second run."""
    radio(KITCHEN)
    add_entity("group.resume_active_ghresume_01kbotherrun", "on", integration="group", entity_id=[KITCHEN])
    values = resume([tts(KITCHEN)])
    assert values["resume_active"] == [KITCHEN]
    assert values["players_to_resume"] == []


def test_resume_this_action_false_is_respected_by_the_next_run():
    radio(KITCHEN)
    add_entity("group.resume_action_false_ghresume_01kbotherrun", "on", integration="group", entity_id=[KITCHEN])
    values = resume([tts(KITCHEN)])
    assert values["resume_action_false"] == [KITCHEN]
    assert values["players_to_resume"] == []


@pytest.mark.parametrize(("value", "created"), [(None, False), (True, False), (False, True), ("false", True)])
def test_resume_action_false_group_only_when_set_to_false(value, created):
    step = find_step(MAIN, "Create group for resume_this_action setting")
    variables = {} if value is None else {"resume_this_action": value}
    assert render_complex(step["if"], variables) is created
