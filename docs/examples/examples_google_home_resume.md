# Examples for the Google Home Resume script

Examples for `script.google_home_resume`, which is part of the [Google Home Resume package](../../readme.md). The fields and options are explained in the [documentation of the script](../google_home_resume.md).

All examples call the script directly with `action: script.google_home_resume`, which waits until the script is finished. To start it in the background, use `action: script.turn_on` with the fields under `variables`, like in the [last example](#start-the-script-without-waiting-for-it).

___

# Table of contents

1. [Play a sound](#play-a-sound)
1. [TTS using `tts.speak`](#tts-using-ttsspeak)
1. [Call a script, and provide the target](#call-a-script-and-provide-the-target)
1. [Set the volume for a TTS message](#set-the-volume-for-a-tts-message)
1. [Set the volume for an action which calls a script](#set-the-volume-for-an-action-which-calls-a-script)
1. [Send TTS with picture and text for a player with a screen](#send-tts-with-picture-and-text-for-a-player-with-a-screen)
   1. [Using `extra`](#using-extra-on-the-same-level-as-data-and-target)
   1. [Using `script_extra`](#using-script_extra-under-data)
1. [Multiple actions to the same target](#multiple-actions-to-the-same-target-which-need-to-wait-for-each-other)
1. [Don't resume the action itself](#dont-resume-the-action-itself)
1. [Start the script without waiting for it](#start-the-script-without-waiting-for-it)

___

# Play a sound

Play an mp3 on the speakers in the living room, the bedroom and the guest room. The targets are taken from the action.

```yaml
alias: "Play sound when there is someone at the door"
action: script.google_home_resume
data:
  action:
    - action: media_player.play_media
      target:
        area_id: living_room
        entity_id:
          - media_player.bedroom
          - media_player.guestroom
      data:
        media_content_type: music
        media_content_id: "media-source://media_source/local/dingdong.mp3"
```

___

# TTS using `tts.speak`

For `tts.speak` the speakers are taken from `media_player_entity_id`.

```yaml
alias: "Announce that the laundry is done"
action: script.google_home_resume
data:
  action:
    - action: tts.speak
      target:
        entity_id: tts.google_translate_en_com
      data:
        media_player_entity_id: media_player.kitchen_hub
        message: "The laundry is done"
```

___

# Call a script, and provide the target

Here a script is called instead of an action on the speakers. The script can't see which speakers that script will use, so they are provided in `target`.

```yaml
alias: "Play sound when there is someone at the door via a script"
action: script.google_home_resume
data:
  target:
    area_id: living_room
    entity_id:
      - media_player.bedroom
      - media_player.guestroom
  action:
    - action: script.play_sound
      data:
        file: "media-source://media_source/local/dingdong.mp3"
```

___

# Set the volume for a TTS message

Add `volume` under `extra`. The volume is set before the TTS message, and the original volume is restored afterwards.

```yaml
alias: "Doorbell TTS at a set volume"
action: script.google_home_resume
data:
  action:
    - alias: "Send TTS message"
      action: tts.google_cloud_say
      target:
        entity_id: media_player.living_mini
      data:
        message: "Ding Dong! There is someone at the door!"
      extra:
        volume: 0.5
```

___

# Set the volume for an action which calls a script

The volume can only be set if the script knows the target of the action. When the action calls a script, add the target under `extra` as well.

```yaml
alias: "Doorbell sound via a script at a set volume"
action: script.google_home_resume
data:
  action:
    - action: script.play_sound
      data:
        file: "media-source://media_source/local/dingdong.mp3"
      extra:
        entity_id: media_player.living_mini
        volume: 0.6
```

___

# Send TTS with picture and text for a player with a screen

Add `screen_tts` under `extra`, it can be combined with `volume`. This needs the [`dummy_player`](../../readme.md#dummy-player-for-tts-with-picture-and-text) setting.

The script checks which targets have a screen. Those get the TTS with picture and text (sent by the helper script), the other targets get a normal TTS message.

The `picture_url` must be a full URL, starting with `http://` or `https://`. It can be a URL within your network, but not a Home Assistant internal path like `/local/picture.jpg`.

## Using `extra` on the same level as `data` and `target`

```yaml
alias: "Doorbell TTS with picture"
action: script.google_home_resume
data:
  action:
    - alias: "Send TTS message"
      action: tts.google_cloud_say
      target:
        entity_id:
          - media_player.living_mini
          - media_player.office_hub
      data:
        message: "Ding Dong! There is someone at the door!"
      extra:
        screen_tts:
          large_text: DING DONG
          small_text: There is someone at the door
          picture_url: http://10.0.0.5:8123/local/snapshots/front_door.jpg
        volume: 0.5
```

## Using `script_extra` under `data`

Use this if you can't add keys next to `data`, for example in the visual editor.

```yaml
alias: "Doorbell TTS with picture"
action: script.google_home_resume
data:
  action:
    - alias: "Send TTS message"
      action: tts.google_cloud_say
      target:
        entity_id:
          - media_player.living_mini
          - media_player.office_hub
      data:
        message: "Ding Dong! There is someone at the door!"
        script_extra:
          screen_tts:
            large_text: DING DONG
            small_text: There is someone at the door
            picture_url: http://10.0.0.5:8123/local/snapshots/front_door.jpg
          volume: 0.5
```

___

# Multiple actions to the same target, which need to wait for each other

When you send several actions to the same speaker, add `wait: true` under `extra`, so each action waits until the previous one is finished.

**Don't put `wait: true` on the last action**, that would block the resume.

```yaml
alias: "Send multiple TTS messages to the same target"
action: script.google_home_resume
data:
  action:
    - alias: "First TTS message"
      action: tts.google_cloud_say
      target:
        entity_id: media_player.living_mini
      data:
        message: "I'm the first!"
      extra:
        wait: true
    - alias: "Second message"
      action: tts.google_cloud_say
      target:
        entity_id: media_player.living_mini
      data:
        message: "I'm second!"
      extra:
        wait: true
    - alias: "Third and last message"
      action: tts.google_cloud_say
      target:
        entity_id: media_player.living_mini
      data:
        message: "I'm third.. and last.."
```

___

# Don't resume the action itself

A song started by scanning a tag. If another tag is scanned while the song is playing, the song should not be resumed, but whatever was playing before the first scan should.

```yaml
alias: "Play a song from a tag"
action: script.google_home_resume
data:
  resume_this_action: false
  action:
    - action: media_player.play_media
      target:
        entity_id: media_player.kids_room_mini
      data:
        media_content_type: music
        media_content_id: "media-source://media_source/local/kids_song.mp3"
```

___

# Start the script without waiting for it

`script.turn_on` starts the script and continues your automation right away. The fields go under `variables`.

```yaml
alias: "Doorbell TTS without waiting"
action: script.turn_on
target:
  entity_id: script.google_home_resume
data:
  variables:
    action:
      - action: tts.google_cloud_say
        target:
          entity_id: media_player.living_mini
        data:
          message: "Ding Dong! There is someone at the door!"
```
