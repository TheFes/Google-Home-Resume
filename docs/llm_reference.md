# Google Home Resume: reference for LLMs and AI assistants

This page describes the Google Home Resume package in one place, for AI assistants (LLMs) helping users write automations and scripts with it, or helping them debug it. It is written to be precise rather than friendly. Humans should start at the [readme](../readme.md).

- Package version: **2026.12.2**
- Repository: https://github.com/TheFes/Google-Home-Resume
- Package file: https://raw.githubusercontent.com/TheFes/Google-Home-Resume/main/google_home_resume.yaml
- When this page and the package file disagree, the package file is right.

## Rules for assistants

1. The package is **one YAML file** (`google_home_resume.yaml`) in the `packages` folder of the Home Assistant configuration. It is not a blueprint, not an integration, and not installable through HACS.
2. Call `script.google_home_resume` and put the interrupting action **inside** its `action` field. Don't call the TTS action first and the script afterwards: the script must store the state before the interruption.
3. Items in `action` must be actions (`action:` or the legacy `service:` key). `delay`, `choose`, `if`, `wait_template`, `variables` and other script syntax are skipped with a warning. Put such logic in a separate script and call that script.
4. Use current Home Assistant syntax in examples: `action:` (not `service:`), `triggers:`/`- trigger:` (not `trigger:`/`- platform:`), `conditions:`, `actions:`.
5. `volume` in `extra` of `script.google_home_resume` must be between `0` and `1`. Only `script.google_home_voice` (`volume`) and `script.google_home_event` (`resume_volume`) also accept `1`–`100` as a percentage.
6. Never put `wait: true` on the last action in `action`; it blocks the resume.
7. Only `media_player` entities of the **Google Cast** integration (`cast`) are stored and resumed. Other media players are ignored as targets.
8. The settings live in the package file under `homeassistant: customize: script.google_home_resume:`, using YAML anchors `settings: &settings` and `voice_settings: &voice_settings`. Those two lines must stay, even when all settings below them are removed. Settings can't be passed in a script call.
9. Don't invent fields or settings. Everything that exists is listed below. Removed settings: `primary_spotcast` (removed in 2026.12.0), `players_screen` (screens are detected automatically). There is no `reject_list` field; use `ignore` in `script.google_home_event`.
10. Spotify resume needs **Spotcast version 6 or newer** from https://github.com/Mincka/spotcast. The old `spotcast.start` action is not used anymore.
11. Updating means replacing everything below the line `#### TO UPDATE TO A NEW VERSION, REPLACE EVERYTHING BELOW THIS LINE ####` and keeping the settings above it.

## Requirements

|Requirement|Needed for|
|---|---|
|Home Assistant 2024.10 or newer|Everything|
|Google Cast integration|Everything|
|`packages` enabled in `configuration.yaml` (`homeassistant: packages: !include_dir_named packages`)|Installation|
|Spotcast 6+ ([Mincka/spotcast](https://github.com/Mincka/spotcast)), set up in the UI, with the Spotify integration for credentials|Spotify resume|
|[ytube_music_player](https://github.com/KoljaWindeler/ytube_music_player) custom integration|YouTube Music resume on speakers without a screen|
|A TTS capable dummy media player (for example `media_player.vlc_telnet` from the VLC add-on and VLC Telnet integration)|TTS with picture and text (`screen_tts`)|

## Entities created by the package

|Entity|Type|Purpose|
|---|---|---|
|`script.google_home_resume`|script, `mode: parallel`|Main script: performs actions and resumes the interrupted speakers.|
|`script.google_home_resume_helper`|script, `mode: parallel`, `max: 30`|Internal. Resumes one speaker, or sends a TTS with picture. Never call it directly.|
|`script.google_home_voice`|script, `mode: single`, `max_exceeded: silent`|Sends actions to the speaker which heard a voice command.|
|`script.google_home_event`|script, `mode: parallel`|Stores speaker states and resumes them later.|
|`binary_sensor.resume_data_google_home_event`|trigger based template binary sensor|Storage for `script.google_home_event`. `on` when data is stored. Attributes: `version`, `resume_data`.|
|`automation.google_home_automatic_resume`|automation, `mode: parallel`|Starts a resume on announcements and dashboard casts.|
|`group.resume_script_active_ghresume_<context_id>`|temporary group|Speakers handled by a running script.|
|`group.resume_active_ghresume_<context_id>`|temporary group|Speakers being resumed by a helper script.|
|`group.resume_action_false_ghresume_<context_id>`|temporary group|Speakers targeted with `resume_this_action: false`.|

The temporary groups (all contain `ghresume`) are created with `group.set` and removed with `group.remove` when the script is done. Leftover groups are removed by the next run when no other run is active. The package contains an empty `group:` key so these actions exist.

## Settings

Location in the package file:

```yaml
homeassistant:
  customize:
    script.google_home_resume:
      settings: &settings # LEAVE THIS LINE IN
        speaker_groups:
          media_player.ground_floor_group:
            - media_player.kitchen_hub
            - media_player.living_hub
        radio_data:
          Radio Example:
            picture: "http://192.168.2.3:8123/local/pictures/radio/example.png"
            title: "Radio Example Brings all the hits"
        default_volume_level: 0.25
        dummy_player: media_player.vlc_telnet
        default_resume_delay:
          seconds: 20
        max_runtime:
          minutes: 10
        stop_before_action: false
        enable_automation: false
        dashboard_cast: true
        announce_volume_automation: 0.4
      voice_settings: &voice_settings # LEAVE THIS LINE IN
        check_for_title: "White noise"
        use_resume: true
```

|Setting|Type|Default|Meaning|
|---|---|---|---|
|`speaker_groups`|map: group entity → list of member entities|`{}`|Speaker groups created in the Google Home app. Keys and members are cast `media_player` entity_ids. Media player groups created in Home Assistant don't need to be listed.|
|`radio_data`|map: `media_artist` → `{picture, title}`|`{}`|Picture (full `http(s)` URL) and title shown when a web stream with that `media_artist` is resumed.|
|`default_volume_level`|float 0–1|`0.25`|Fallback volume to restore when the original volume could not be read.|
|`dummy_player`|entity_id|none|TTS capable media player used to generate the audio for `screen_tts`. Required for `screen_tts`.|
|`default_resume_delay`|delay (seconds, `"HH:MM:SS"` or `{seconds: n}`)|`20`|Time an image or cast dashboard stays on screen before the resume.|
|`max_runtime`|delay|none|Maximum time the helper script waits for a speaker to finish the interruption. When reached, the speaker is not resumed and its volume is not restored, and a warning is logged.|
|`stop_before_action`|bool|`false`|Stop playing targets before each action.|
|`enable_automation`|bool|`true`|Enable the automatic resume automation. The example settings in the package file set it to `false`.|
|`dashboard_cast`|bool|`true`|Let the automation also trigger on `cast.show_lovelace_view`.|
|`announce_volume_automation`|float 0–1|none|Volume the automation sets for announcements. Empty or absent: volume unchanged.|
|`voice_settings.check_for_title`|string|none (required for the Voice script)|The `media_title` of the ambient sound used by Google Home routines.|
|`voice_settings.use_resume`|bool|`true`|Default for `use_resume` in `script.google_home_voice`.|

## `script.google_home_resume`

### Fields

|Field|Required|Type|Default|Meaning|
|---|---|---|---|---|
|`action`|yes|list of actions, or one action mapping|—|Actions to perform. Only items with an `action` or `service` key are performed.|
|`target`|no|target (`entity_id`, `device_id`, `area_id`; lists or comma separated strings)|`{}`|Extra speakers to store and resume, needed when the actions don't name them (for example when `action` calls a script).|
|`resume_this_action`|no|bool|`true`|`false`: the actions of this call are not resumed when a later call interrupts them.|
|`resume_delay`|no|delay|`default_resume_delay` or `20`|Time an image or cast dashboard stays on screen before the resume.|

### Options per action (`extra` and `script_extra`)

Each item in `action` can contain `extra:` next to `action`, `target` and `data`. The same options can be put under `data: script_extra:` instead (useful in the visual editor). `script_extra` wins on conflicts and is removed from `data` before the action is called.

|Option|Type|Meaning|
|---|---|---|
|`volume`|float 0–1|Set this volume on the targets (and members of targeted speaker groups) before the action. Restored afterwards.|
|`wait`|bool|Wait until the targets of this action changed state and are `idle`, `off` or `unavailable` before the next action. Not on the last action.|
|`screen_tts`|map|Only for actions in the `tts` domain. Targets with a screen get the TTS with picture and text, via `dummy_player`. Keys: `large_text` (title position), `small_text` (artist position), `picture_url` (full `http(s)` URL).|
|`entity_id`, `device_id`, `area_id`|target values|Targets of this action, when they are not in the action itself. Needed for `volume` and `screen_tts` on actions which call a script.|

### Target resolution

The speakers to store and resume are the union of:

- the `target` field;
- per action: top level `entity_id`/`device_id`/`area_id`, the same keys under `target:`, under `data:`, under `extra:` and under `data: script_extra:`;
- for `tts.speak`: `data: media_player_entity_id`.

Areas and devices are expanded to entities, groups are expanded, and only `media_player` entities of the `cast` integration are kept. If both a speaker group (from `speaker_groups`) and one of its members are targets, the member is dropped.

Which speakers are resumed: targets (and members of targeted groups) which were `playing`, plus playing speaker groups which contain such a target. Speakers already in a `resume_active` or `resume_action_false` group of another run are excluded. Targets which were not playing get their volume restored and, if they have a screen, are turned off so they return to the photo frame.

### Sequence

1. Remove leftover `ghresume` groups if this is the only run.
2. Validate `action`: stop with an error if no actions remain; log a warning for skipped items.
3. If more than one Spotcast account is configured, call `homeassistant.update_entity` on the Spotcast sensors and media players.
4. Store `player_data` for every cast entity (see below).
5. Determine `target_list`, `players_to_resume` and `target_not_playing`. Create the temporary groups.
6. Turn on targets which are `off` (to read their volume).
7. Send `interrupt_start` to ytube_music_player if it plays on a target.
8. For each action: optionally stop playing targets (`stop_before_action`), set `volume`, send `screen_tts` via the helper, call the action (`continue_on_error: true`), optionally `wait`.
9. Start `script.google_home_resume_helper` (with `script.turn_on`) for each speaker in `players_to_resume` and `target_not_playing`.
10. Wait until all helper runs are finished, then remove this run's groups.

### Helper script (per speaker)

1. Wait 2 seconds. Detect an image (`media_content_id` contains jpg, jpeg, png, gif or webp) or a cast dashboard (`app_name` is `Home Assistant Lovelace`).
2. Wait up to 30 seconds for the speaker state to change after the script started (skipped for images, dashboards and Event script resumes). If it doesn't change, the speaker is not resumed (the volume is still restored).
3. Wait until the speaker and its group members are `idle`, `off` or `paused`, at most `max_runtime`. If that is reached: log a warning and skip steps 4–7.
4. For images and dashboards: wait `resume_delay`.
5. Restore the volume (per member for speaker groups).
6. Screen devices which were not playing: `media_player.turn_off`.
7. Resume, based on the stored data:

|Stored as|Detected by|Resumed with|
|---|---|---|
|BBC Sounds / BBC iPlayer (screen only)|`app_name`|`media_player.play_media` with `media_content_type: cast` and a JSON `media_content_id`; iPlayer also seeks|
|YouTube Music player|ytube_music_player entity with `remote_player_id` equal to the speaker|`ytube_music_player.call_method` with `command: interrupt_resume`, then seek|
|YouTube / YouTube Music (screen only)|`app_name`|`media_player.play_media` with `media_content_type: cast`, `app_name: youtube`, then seek|
|Spotify|`app_name: Spotify`|`spotcast.transfer_playback` with `media_player.entity_id`, plus `account` (the Spotcast config entry ID) when the account was detected, otherwise the default Spotcast account is used; then seek|
|Google Podcasts|`app_name`|`media_player.play_media` with metadata, then seek|
|Web stream|`media_content_id` starts with `http`|`media_player.play_media` with title, artist and picture metadata, then `media_player.media_play`|

Seeking goes to the stored position minus 3 seconds. Media which matches none of these (for example local `media-source://` files) is not resumed.

### Stored player data

`player_data` is a list with one item per cast entity. This is also what `script.google_home_event` stores in `resume_data`.

|Key|When|Meaning|
|---|---|---|
|`data_source`|always*|`resume_script`, `voice_script`, `event_script` or `automation`|
|`entity_id`|always|The cast entity|
|`state`|always*|State at storing time; `off` for speaker groups which are not completely playing the same media|
|`type`|always|`speaker`, `screen` (no `device_class`), `group` (key in `speaker_groups`) or `playing_member` (member of a playing speaker group)|
|`members`|always|Members from `speaker_groups`, or `[]`|
|`volume_level`|not off/unavailable/unknown|Volume, rounded to 2 decimals|
|`app_name`, `media_content_id`, `media_position`|playing|What was playing and where|
|`spotcast`|Spotify|Spotcast config entry ID, empty for the default account|
|`yt_player`|YouTube Music player|The ytube_music_player entity|
|`media_artist`, `media_title`, `media_content_type`, `entity_picture`|other playing media|Metadata, `radio_data` applied|

\* not for `playing_member` items.

## The automation: Google Home Automatic Resume

Triggers (both are `call_service` events):

- `media_player.play_media` with `announce: true` in the service data. TTS actions send this automatically. A `play_media` call without `announce: true` does not trigger a resume.
- `cast.show_lovelace_view` (only when `dashboard_cast` is not `false`).

Conditions: `enable_automation` is not `false`, and at least one target (after expanding speaker groups) is not already handled by a running script.

Actions: refresh Spotcast (multiple accounts), store `player_data`, interrupt ytube_music_player, set `announce_volume_automation` (waits up to 10 seconds for the first target to be `idle`), wait 0.5 seconds, check again, and start `script.google_home_resume` with `automation: true`, `target_list` and `player_data`.

The automation starts after the interruption was requested, so it can be too late to see what was playing. Prefer calling the script.

## `script.google_home_voice`

Purpose: perform actions on the Google Home speaker which heard a voice command. A Google Home routine starts a Home Assistant script (exposed through the Google Assistant integration as a scene) and, as last step, plays an ambient sound. The Voice script finds the cast speaker whose `media_title` equals `check_for_title`, stops the sound and uses that speaker as target.

|Field|Required|Type|Meaning|
|---|---|---|---|
|`action`|yes|list of actions|Actions to perform. Actions without `target` get the detected speaker as target; actions with a `target` keep it.|
|`volume`|no|float 0–1, or 1–100 (%)|Volume set on the speaker(s) right after the actions are started.|
|`target_conversion`|no|map: entity_id → entity_id, comma separated string or list|Replace the detected speaker by other speakers, for example its speaker group.|
|`use_resume`|no|bool|Overrules `voice_settings.use_resume`. `true`: actions are sent through `script.google_home_resume` (so `extra` options work). `false`: actions are called directly.|
|`target_variable`|no|bool|`true`: actions calling a script get `voice_target: <speaker entity_id>` (for `script.turn_on` under `data: variables:`), and the speaker is added to `extra.entity_id`.|

Behavior: waits up to 30 seconds for the ambient sound, and stops (without error) if it doesn't appear. Stops with an error when `action` has no actions (after stopping the ambient sound). `mode: single`, extra calls are ignored.

Example (this script is what the Google Home routine starts):

```yaml
script:
  tell_eta:
    alias: "Tell ETA"
    sequence:
      - action: script.google_home_voice
        data:
          volume: 40
          target_conversion:
            media_player.kitchen_hub: media_player.ground_floor_group
          action:
            - action: tts.google_cloud_say
              data:
                message: "You will be home at {{ (now() + timedelta(minutes=states('sensor.travel_time_home') | float(0))).strftime('%H:%M') }}"
```

## `script.google_home_event`

Purpose: store the state of cast speakers now, resume it later.

|Field|Required|Type|Default|Meaning|
|---|---|---|---|---|
|`resume`|no|bool|`false`|`false`: store data and turn the targets off. `true`: resume and delete the data of this `resume_id`.|
|`resume_id`|no|string|`not provided`|Key of the stored data. Storing again under the same ID replaces it.|
|`target`|no|target|all cast entities|Speakers to store or resume.|
|`ignore`|no|target|none|Speakers excluded from storing and resuming.|
|`also_stop`|no|target|none|Other media players to turn off when storing. Not stored.|
|`resume_volume`|no|float 0–1, or 1–100 (%)|current volume|Volume to resume with; give it when storing.|
|`remove_data`|no|bool|`false`|`true`: delete all stored data (all IDs).|

Storing turns off all targeted cast entities, whether they were playing or not. On resume, only entities which were `playing` when stored and are in the current target list are resumed, through `script.google_home_resume` (with `event_script: true`, so the state change check is skipped). Data is stored with the `store_data` event in the `resume_data` attribute of `binary_sensor.resume_data_google_home_event`, as a list of `{resume_id, player_data}`.

Example:

```yaml
automation:
  - alias: "Pause and resume music when away"
    triggers:
      - trigger: state
        entity_id: zone.home
        to: "0"
        id: leaving
      - trigger: state
        entity_id: zone.home
        from: "0"
        id: arriving
    actions:
      - action: script.google_home_event
        data:
          resume: "{{ trigger.id == 'arriving' }}"
          resume_id: away
          target:
            area_id: living_room
```

## Recipes for `script.google_home_resume`

TTS with `tts.speak`, at 50% volume:

```yaml
action: script.google_home_resume
data:
  action:
    - action: tts.speak
      target:
        entity_id: tts.google_translate_en_com
      data:
        media_player_entity_id: media_player.kitchen_hub
        message: "The laundry is done"
      extra:
        volume: 0.5
```

Play a sound in an area:

```yaml
action: script.google_home_resume
data:
  action:
    - action: media_player.play_media
      target:
        area_id: living_room
      data:
        media_content_type: music
        media_content_id: "media-source://media_source/local/dingdong.mp3"
```

Call another script (targets must be given):

```yaml
action: script.google_home_resume
data:
  target:
    entity_id: media_player.office_hub
  action:
    - action: script.doorbell_sequence
      extra:
        entity_id: media_player.office_hub
        volume: 0.6
```

TTS with picture and text on a display (needs `dummy_player`):

```yaml
action: script.google_home_resume
data:
  action:
    - action: tts.google_cloud_say
      target:
        entity_id: media_player.kitchen_hub
      data:
        message: "Someone is at the door"
      extra:
        screen_tts:
          large_text: "Doorbell"
          small_text: "Someone is at the door"
          picture_url: "http://192.168.1.10:8123/local/doorbell.jpg"
```

Start without waiting for the script to finish:

```yaml
action: script.turn_on
target:
  entity_id: script.google_home_resume
data:
  variables:
    action:
      - action: media_player.play_media
        target:
          entity_id: media_player.kitchen_hub
        data:
          media_content_type: music
          media_content_id: "media-source://media_source/local/chime.mp3"
```

## Troubleshooting checklist

|Symptom|Likely cause|
|---|---|
|Nothing resumes, trace stops with "There were no actions defined"|`action` contains no items with an `action`/`service` key, or the fields were put at the wrong level (with `script.turn_on` they belong under `data: variables:`).|
|Speaker is not resumed after calling a script|The target is not in the action. Add `target` to the call, or `extra: entity_id`.|
|Volume is not changed for an action calling a script|Add the speaker to `extra` (`entity_id`, `device_id` or `area_id`).|
|Volume error|`extra: volume` above `1` in `script.google_home_resume`. Use `0`–`1`.|
|Resume never happens, script keeps running|`wait: true` on the last action, or a speaker never becomes `idle`.|
|Wrong or no Spotify resume|Old Spotcast (needs 6+ from Mincka/spotcast), Spotify Connect device name doesn't match the speaker or device name (for devices without a Spotcast media player, check the `devices` attribute of the Spotify Devices sensor), or the default Spotcast account was used because the account could not be determined.|
|Speaker group not resumed|Group from the Google Home app not listed in `speaker_groups`, or the group was created on the fly in the Google Home app (not supported).|
|`screen_tts` shows no picture|`dummy_player` not set or not TTS capable, the target has no screen, or `picture_url` is not a full `http(s)` URL.|
|Automation didn't resume|`enable_automation: false` (the example settings in the package), `play_media` without `announce: true`, or the speaker was already handled by a running script.|
|Configuration error after editing settings|The line `settings: &settings` or `voice_settings: &voice_settings` was removed, or settings were indented under the wrong anchor.|
|Voice script does nothing|`check_for_title` doesn't exactly match the `media_title` of the ambient sound, or the ambient sound is not the last step in the Google Home routine.|

For bug reports, download the traces of the script and of `script.google_home_resume_helper` (Settings > Automations & scenes > Scripts > ⋮ > Traces > ⋮ > Download trace) and open an issue at https://github.com/TheFes/Google-Home-Resume/issues.
