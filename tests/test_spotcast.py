"""Spotify resume with Spotcast v6 (https://github.com/Mincka/spotcast)."""
import pytest

from .conftest import (
    NOW,
    PACKAGE,
    SCRIPTS,
    SETTINGS,
    add_cast,
    add_entity,
    add_spotcast_account,
    add_spotcast_device,
    add_spotcast_devices_sensor,
    base_variables,
    find_step,
    render_complex,
    run_variables_until,
)

KITCHEN = "media_player.kitchen_hub"
LIVING = "media_player.living_hub"


def spotify_playing(entity_id, name=None, device_name=None):
    return add_cast(
        entity_id,
        "playing",
        name=name,
        device_name=device_name,
        device_class="speaker",
        app_name="Spotify",
        media_content_id="spotify:track:6rqhFgbbKwnb9MLmUQDhG6",
        media_position=42,
        media_position_updated_at=NOW,
    )


def resume_variables(**extra):
    action = [{"action": "tts.speak", "target": {"entity_id": "tts.cloud"}, "data": {"media_player_entity_id": KITCHEN, "message": "Dinner"}}]
    return run_variables_until("google_home_resume", None, base_variables(settings=SETTINGS, action=action, **extra))


def player(values, entity_id):
    return next(p for p in values["player_data"] if p["entity_id"] == entity_id)


# ---------------------------------------------------------------------------
# account detection
# ---------------------------------------------------------------------------

@pytest.mark.usefixtures("no_undefined")
def test_cast_audio_is_matched_from_active_account_devices_sensor():
    """Spotcast creates no media player for CastAudio devices, the devices sensor is used instead."""
    spotify_playing(KITCHEN, name="Renamed", device_name="Kitchen Hub")
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_devices_sensor("jane", "01JANEENTRY", [{"name": "kitchen hub", "type": "CastAudio", "is_active": True}])
    assert player(resume_variables(), KITCHEN)["spotcast"] == "01JANEENTRY"


@pytest.mark.usefixtures("no_undefined")
def test_inactive_and_unavailable_account_devices_are_ignored():
    spotify_playing(KITCHEN)
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_devices_sensor("jane", "01JANEENTRY", [{"name": "Kitchen Hub", "is_active": False}])
    add_spotcast_devices_sensor("john", "01JOHNENTRY", [{"name": "Kitchen Hub", "is_active": True}], state="unavailable")
    assert resume_variables()["spotcast_active"] == []


@pytest.mark.usefixtures("no_undefined")
def test_media_player_match_is_used_before_devices_sensor():
    """A speaker found both as a Spotcast media player and in a devices sensor uses the media player account."""
    spotify_playing(KITCHEN)
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_device("Kitchen Hub", "jane", "01JANEENTRY", active=True)
    add_spotcast_devices_sensor("john", "01JOHNENTRY", [{"name": "Kitchen Hub", "type": "Speaker", "is_active": True}])
    values = resume_variables()
    assert values["spotcast_active"][0] == {"entity": KITCHEN, "account": "01JANEENTRY"}
    assert player(values, KITCHEN)["spotcast"] == "01JANEENTRY"


@pytest.mark.usefixtures("no_undefined")
def test_devices_sensor_with_missing_or_malformed_devices():
    spotify_playing(KITCHEN)
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_devices_sensor("jane", "01JANEENTRY", ["Kitchen Hub", {"is_active": True}, {"name": None, "is_active": True}])
    add_entity("sensor.spotcast_john_spotify_devices", "0", integration="spotcast", config_entry="01JOHNENTRY")
    assert resume_variables()["spotcast_active"] == []


@pytest.mark.usefixtures("no_undefined")
def test_single_account_uses_the_default_account():
    spotify_playing(KITCHEN)
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    values = resume_variables()
    assert values["spotcast_active"] == []
    assert player(values, KITCHEN)["spotcast"] == ""


@pytest.mark.usefixtures("no_undefined")
def test_account_of_the_active_spotify_connect_device_is_used():
    spotify_playing(KITCHEN)
    add_cast(LIVING, "idle")
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_account("jane", "01JANEENTRY")
    # every account sees the speaker, only the account playing on it is active
    add_spotcast_device("Kitchen Hub", "john", "01JOHNENTRY", active=False)
    add_spotcast_device("Kitchen Hub", "jane", "01JANEENTRY", active=True)
    add_spotcast_device("Living Hub", "john", "01JOHNENTRY", active=False)
    values = resume_variables()
    assert values["spotcast_active"] == [{"entity": KITCHEN, "account": "01JANEENTRY"}]
    assert player(values, KITCHEN)["spotcast"] == "01JANEENTRY"
    assert "spotcast" not in player(values, LIVING)


@pytest.mark.parametrize("account", ["first.last-xx", "john_doe", "1234567890"])
def test_account_ids_with_special_characters(account):
    """The old version parsed the account from the entity_id, which broke for these ids."""
    spotify_playing(KITCHEN)
    add_spotcast_account(account, "a1b2c3d4e5f6", default=True)
    add_spotcast_account("other", "01OTHERENTRY")
    add_spotcast_device("Kitchen Hub", account, "a1b2c3d4e5f6", active=True)
    assert player(resume_variables(), KITCHEN)["spotcast"] == "a1b2c3d4e5f6"


def test_speaker_renamed_in_home_assistant_is_matched_on_device_name():
    spotify_playing(KITCHEN, name="Kitchen speaker", device_name="Kitchen Hub")
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_device("Kitchen Hub", "jane", "01JANEENTRY", active=True)
    assert player(resume_variables(), KITCHEN)["spotcast"] == "01JANEENTRY"


@pytest.mark.parametrize(
    ("entity_name", "device_name", "spotify_name"),
    [
        # issue #23: only the case differs between Home Assistant and the Google Home app
        ("Living Room speaker", "Living Room speaker", "Living room speaker"),
        ("Living room speaker", "Living Room Speaker", "LIVING ROOM SPEAKER"),
        # entity renamed in Home Assistant, device name from the speaker itself
        ("Woonkamer", "Living room speaker", "Living room speaker"),
    ],
)
def test_matching_is_case_insensitive(entity_name, device_name, spotify_name):
    spotify_playing(LIVING, name=entity_name, device_name=device_name)
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_device(spotify_name, "jane", "01JANEENTRY", active=True)
    assert player(resume_variables(), LIVING)["spotcast"] == "01JANEENTRY"


def test_spotify_connect_device_without_name_is_ignored():
    spotify_playing(KITCHEN)
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    device = add_spotcast_device("Kitchen Hub", "jane", "01JANEENTRY", active=True)
    del device.attributes["name"]
    assert resume_variables()["spotcast_active"] == []


def test_unknown_spotify_connect_device_falls_back_to_default():
    spotify_playing(KITCHEN)
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_device("Phone of Jane", "jane", "01JANEENTRY", active=True)
    values = resume_variables()
    assert values["spotcast_active"] == []
    assert player(values, KITCHEN)["spotcast"] == ""


def test_spotcast_not_installed():
    spotify_playing(KITCHEN)
    values = resume_variables()
    assert values["spotcast_active"] == []
    assert player(values, KITCHEN)["spotcast"] == ""


# ---------------------------------------------------------------------------
# the other scripts and the automation also know the account
# ---------------------------------------------------------------------------


def two_accounts_jane_on_kitchen():
    spotify_playing(KITCHEN)
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_device("Kitchen Hub", "jane", "01JANEENTRY", active=True)


@pytest.mark.usefixtures("no_undefined")
def test_voice_script_uses_the_right_account():
    two_accounts_jane_on_kitchen()
    script = SCRIPTS["google_home_voice"]
    values = dict(base_variables(), **script["variables"], action=[{"action": "tts.speak", "data": {"message": "Hi"}}])
    values = run_variables_until(script["sequence"], "Determine target for actions", values)
    assert player(values, KITCHEN)["spotcast"] == "01JANEENTRY"


@pytest.mark.usefixtures("no_undefined")
def test_event_script_uses_the_right_account():
    two_accounts_jane_on_kitchen()
    store = SCRIPTS["google_home_event"]["sequence"][2]["choose"][1]["sequence"]
    values = run_variables_until(store, None, base_variables(resume_id="away"))
    assert player(values, KITCHEN)["spotcast"] == "01JANEENTRY"


@pytest.mark.usefixtures("no_undefined")
def test_automation_uses_the_right_account():
    two_accounts_jane_on_kitchen()
    automation = PACKAGE["automation"][0]
    trigger = {"id": "play", "event": {"data": {"domain": "media_player", "service": "play_media", "service_data": {"entity_id": KITCHEN, "announce": True}}}}
    values = base_variables(trigger=trigger, start_time=NOW)
    values = render_complex_block(automation["variables"], values)
    values = run_variables_until(automation["actions"], None, values)
    assert values["target_list"] == [KITCHEN]
    assert player(values, KITCHEN)["spotcast"] == "01JANEENTRY"


def render_complex_block(block, values):
    values = dict(values)
    for name, source in block.items():
        values[name] = render_complex(source, values)
    return values


# ---------------------------------------------------------------------------
# refreshing Spotcast
# ---------------------------------------------------------------------------

REFRESH = find_step(SCRIPTS["google_home_resume"]["sequence"], "Refresh Spotcast data if multiple Spotify accounts are used")


def refresh_needed() -> bool:
    return render_complex(REFRESH["if"], base_variables()) is True


def test_no_refresh_for_one_account():
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_device("Kitchen Hub", "john", "01JOHNENTRY", active=True)
    assert not refresh_needed()


def test_refresh_for_multiple_accounts():
    add_spotcast_account("john", "01JOHNENTRY", default=True)
    add_spotcast_account("jane", "01JANEENTRY")
    add_spotcast_device("Kitchen Hub", "jane", "01JANEENTRY", active=True)
    add_spotcast_device("Living Hub", "jane", "01JANEENTRY", active=False)
    assert refresh_needed()
    sensors, players = (render_complex(step["target"]["entity_id"], base_variables()) for step in REFRESH["then"])
    # updating the sensors refreshes the coordinator (and the device list), then the devices write their state
    assert sensors == ["sensor.spotcast_john_spotify_profile", "sensor.spotcast_jane_spotify_profile"]
    assert sorted(players) == ["media_player.kitchen_hub_jane_spotcast", "media_player.living_hub_jane_spotcast"]
    assert all(step["action"] == "homeassistant.update_entity" for step in REFRESH["then"])


# ---------------------------------------------------------------------------
# the resume action
# ---------------------------------------------------------------------------

RESUME = find_step(SCRIPTS["google_home_resume_helper"]["sequence"], "Resume Spotify using Spotcast")


@pytest.mark.parametrize(
    ("spotcast", "expected"),
    [
        ("01JANEENTRY", {"media_player": {"entity_id": KITCHEN}, "account": "01JANEENTRY"}),
        # lowercase ids of older config entries must not be changed
        ("f9e2df6f5f5b29104d357923ee7c4ce9", {"media_player": {"entity_id": KITCHEN}, "account": "f9e2df6f5f5b29104d357923ee7c4ce9"}),
        # no account found: Spotcast uses the default account
        ("", {"media_player": {"entity_id": KITCHEN}}),
        # data stored by the event script of a previous version
        ("primary_account", {"media_player": {"entity_id": KITCHEN}}),
        (None, {"media_player": {"entity_id": KITCHEN}}),
    ],
)
def test_transfer_playback_data(spotcast, expected):
    player_data = {"entity_id": KITCHEN, "app_name": "Spotify"}
    if spotcast is not None:
        player_data["spotcast"] = spotcast
    assert RESUME["action"] == "spotcast.transfer_playback"
    assert render_complex(RESUME["data"], {"player": player_data}) == expected
