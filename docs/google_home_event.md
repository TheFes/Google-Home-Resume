# Google Home Event

## Table of contents

- [Description](#description)
- [How it works](#how-it-works)
- [How to use the script](#how-to-use-the-script)
  - [Fields](#fields)
  - [Example](#example)
- [Questions, issues, bugs and feature requests](#questions-issues-bugs-and-feature-requests)
- [☕ Coffee](#-coffee)

___

# Description

`script.google_home_event` stores what your Google Cast speakers are playing, and resumes it later. For example: store and stop the music when you leave home, and resume it when you come back. It's part of the [Google Home Resume package](../readme.md).

___

# How it works

**Storing** (`resume: false`, the default):

1. The state of the targeted speakers (what is playing, the position and the volume) is stored under the `resume_id` in the `resume_data` attribute of `binary_sensor.resume_data_google_home_event`. Data stored earlier under the same `resume_id` is replaced, data of other `resume_id`s is kept.
1. **The targeted speakers are turned off**, together with the media players in `also_stop`.

**Resuming** (`resume: true`):

1. The data stored under the `resume_id` is read.
1. The speakers which were playing at the time of storing, and which are in the targets now, are resumed using the [Google Home Resume script](google_home_resume.md).
1. The data of that `resume_id` is removed.

The binary sensor is `on` when there is stored data. It's a trigger based template sensor, so the data survives a restart of Home Assistant.

___

# How to use the script

## Fields

|Field|Required|Description|
|---|---|---|
|`resume`|No|`false` to store the data (and stop the speakers), `true` to resume. Default is `false`.|
|`resume_id`|No|An ID to match storing and resuming, so you can store several situations at the same time. Default is `not provided`.|
|`target`|No|The speakers to store or resume. Supports `entity_id`, `device_id` and `area_id`. Default is all `media_player` entities of the Google Cast integration (including Chromecasts and Google TV devices).|
|`ignore`|No|Speakers which should not be stored or resumed. Supports `entity_id`, `device_id` and `area_id`.|
|`also_stop`|No|Other media players which should be turned off when storing the data. They are not stored or resumed. Supports `entity_id`, `device_id` and `area_id`.|
|`resume_volume`|No|The volume to resume the speakers with, provide it when storing the data. Between `0` and `1`, or between `1` and `100` (percent). Default is the volume of the speaker at the time of storing. Handy if you play loud music while getting ready for work, and don't want to be greeted by blasting music when you come home in the middle of the night. 😉|
|`remove_data`|No|Set to `true` to remove all stored data, of all `resume_id`s. Default is `false`.|

The targets of the resume don't have to be the same as when storing. Only speakers which are in both are resumed.

The script can also be started from the UI, both in YAML mode and in the visual editor.

## Example

Store the state of the speakers in the living room when everyone leaves, and resume them when someone comes home. The TV is not resumed.

```yaml
alias: "Resume living room music when coming home"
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
  - choose:
      - conditions: "{{ trigger.id == 'leaving' }}"
        sequence:
          - action: script.google_home_event
            data:
              resume: false
              resume_id: resume_when_home
              target:
                area_id: living_room
      - conditions: "{{ trigger.id == 'arriving' }}"
        sequence:
          - action: script.google_home_event
            data:
              resume: true
              resume_id: resume_when_home
              target:
                area_id: living_room
              ignore:
                entity_id: media_player.living_room_tv
```

`zone.home` has the number of persons at home as its state, so `to: "0"` means everyone left.

___

# Questions, issues, bugs and feature requests

Please follow the [instructions](../readme.md#questions-issues-bugs-and-feature-requests) to reach out to me.

___

# ☕ Coffee

If you like this script, please feel free to buy me a coffee (I might spend it on another beverage though).
In case you decide to do so, thanks a lot!

<a href="https://www.buymeacoffee.com/thefes" target="_blank">![Buy Me A Coffee](https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png)</a>
