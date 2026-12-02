# Google Home Voice

## Table of contents

- [Description](#description)
- [How it works](#how-it-works)
- [Setup](#setup)
- [Settings](#settings)
- [How to use the script](#how-to-use-the-script)
  - [Fields](#fields)
  - [Example](#example)
- [Questions, issues, bugs and feature requests](#questions-issues-bugs-and-feature-requests)
- [☕ Coffee](#-coffee)

___

# Description

`script.google_home_voice` sends an action (like a TTS reply) to the Google Home speaker on which you just gave a voice command. It's part of the [Google Home Resume package](../readme.md).

A Google Home routine can start a Home Assistant script, but Home Assistant doesn't know which speaker heard the command. This script solves that with a trick: the routine also starts an ambient sound on the speaker you talked to, and the script looks for the speaker playing that sound.

___

# How it works

1. You say a command to a Google Home speaker. A Google Home routine starts your Home Assistant script, and as last step starts an ambient sound on that same speaker.
1. Your script calls `script.google_home_voice` with the action to perform.
1. The Voice script waits (up to 30 seconds) for a Google Cast speaker playing the ambient sound with the title from `check_for_title`. That speaker is the target.
1. It stops the ambient sound, and performs your actions on that speaker, using the [Google Home Resume script](google_home_resume.md) so what was playing before is resumed afterwards.

If no speaker plays the ambient sound within 30 seconds, the script stops without doing anything.

The script runs in single mode, a new call while it is running is ignored.

___

# Setup

1. Install the [Google Home Resume package](../readme.md#installation).
1. Make your Home Assistant scripts available in Google Home, using [Home Assistant Cloud](https://www.nabucasa.com/) or the [manual Google Assistant setup](https://www.home-assistant.io/integrations/google_assistant/). Scripts show up as scenes in Google Home.
1. Create a Home Assistant script for each command, which calls `script.google_home_voice` (see the [example](#example)).
1. Create a routine in the Google Home app with your voice command as starter, and with these actions:
   1. Activate the scene of your Home Assistant script.
   1. As **last** action, play an ambient sound (in the media actions, under sleep or ambient sounds). Pick a sound you don't use for anything else.
1. Play that ambient sound once on a speaker, and check its `media_title` attribute in Developer Tools > States. Put that title in the `check_for_title` [setting](#settings).

___

# Settings

These settings are at the top of the package file, under `voice_settings: &voice_settings`. Always keep that line.

|Setting|Required|Example|Description|
|---|---|---|---|
|`check_for_title`|Yes|`White noise`|The `media_title` of the ambient sound, exactly as shown in Developer Tools > States. It depends on the language of your Google Home.|
|`use_resume`|No|`true`|Use the Google Home Resume script to resume the speaker afterwards. Default is `true`. Can be overruled per call.|

___

# How to use the script

## Fields

|Field|Required|Description|
|---|---|---|
|`action`|Yes|The actions to perform on the speaker. Only items which call an action (start with `action:` or the old `service:`) are performed. If none are given, the script only stops the ambient sound and stops.|
|`volume`|No|The volume to set on the speaker, between `0` and `1`, or between `1` and `100` (percent). It is set right after the actions are started. With `use_resume`, the original volume is restored afterwards.|
|`target_conversion`|No|Send the actions to other speakers than the one which heard the command. A dictionary where the key is the speaker which heard the command, and the value the speaker (or list of speakers) to use instead. For example to use the speaker group when you talk to one of its members.|
|`use_resume`|No|Set to `false` to only perform the actions, without resuming. Overrules the `use_resume` setting.|
|`target_variable`|No|Set to `true` to pass the speaker to your actions. When an action calls a script, the variable `voice_target` (the `entity_id` of the speaker) is added to it, so that script can use it. With `use_resume`, the speaker is also added to `extra` of each action, so it is resumed afterwards.|

You don't need to give a `target` in the actions. Actions without a `target` are sent to the speaker which heard the command. Actions with a `target` keep that target.

The options under `extra` (like `wait` and `screen_tts`) of the [Google Home Resume script](google_home_resume.md#options-per-action-extra) also work when `use_resume` is enabled.

## Example

You have the Waze Travel Time integration set up, and want the speaker you talk to to tell when you'll be home. This script is started by a Google Home routine:

```yaml
eta_thefes:
  alias: "ETA TheFes"
  icon: mdi:car
  sequence:
    - variables:
        message: >
          {%- set minutes = states('sensor.thefes_to_home') | float(0) %}
          {%- set eta = (now() + timedelta(minutes=minutes)).strftime('%H:%M') %}
          If TheFes leaves now, he will be home at {{ eta }}.
    - alias: "TTS on the speaker which heard the voice command"
      action: script.google_home_voice
      data:
        target_conversion:
          media_player.kitchen_hub: media_player.living_room_group
        use_resume: true
        volume: 35
        action:
          - alias: "Send TTS message"
            action: tts.google_cloud_say
            data:
              message: "{{ message }}"
```

When you ask the kitchen speaker, the message is sent to the living room speaker group, because of `target_conversion`. On any other speaker, it is sent to that speaker.

___

# Questions, issues, bugs and feature requests

Please follow the [instructions](../readme.md#questions-issues-bugs-and-feature-requests) to reach out to me.

___

# ☕ Coffee

If you like this script, please feel free to buy me a coffee (I might spend it on another beverage though).
In case you decide to do so, thanks a lot!

<a href="https://www.buymeacoffee.com/thefes" target="_blank">![Buy Me A Coffee](https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png)</a>
