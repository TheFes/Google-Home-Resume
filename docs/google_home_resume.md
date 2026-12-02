# Google Home Resume

## Table of contents

- [Description](#description)
- [How to use the script](#how-to-use-the-script)
  - [Fields](#fields)
  - [Options per action (`extra`)](#options-per-action-extra)
  - [Not resuming the action itself (`resume_this_action`)](#not-resuming-the-action-itself-resume_this_action)
- [What happens when the script runs](#what-happens-when-the-script-runs)
- [The automation for automatic resume](#the-automation-for-automatic-resume)
- [Questions, issues, bugs and feature requests](#questions-issues-bugs-and-feature-requests)
- [☕ Coffee](#-coffee)

___

# Description

`script.google_home_resume` performs the actions you give it on your Google Cast devices, and afterwards resumes what was playing and restores the volume. It's part of the [Google Home Resume package](../readme.md).

It can resume:

* Web streams (like TuneIn radio) and other media with an `http(s)` URL
* Spotify, using [Spotcast](../readme.md#spotify-resume)
* YouTube Music played using the [YouTube Music player](../readme.md#youtube-music-resume) custom integration
* YouTube and YouTube Music videos on devices with a screen
* BBC Sounds, and BBC iPlayer on devices with a screen
* A complete speaker group after one of its members was interrupted, and the members after the speaker group was interrupted

Devices with a screen which were not playing are turned off afterwards, so they go back to their photo frame.

___

# How to use the script

Call `script.google_home_resume` and put the action which interrupts the speakers (a TTS, playing a sound, …) in the `action` field. The script performs that action, waits until the speakers are done, and resumes them.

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
```

The script runs in parallel mode, so you can call it again while it is still running. Speakers which are already being resumed by another run are not stored again, so a second TTS message doesn't make the script resume the first one.

You can also start the script from the UI, both in YAML mode and in the visual editor.

More examples are in the [examples](examples/examples_google_home_resume.md).

## Fields

|Field|Required|Description|
|---|---|---|
|`action`|Yes|The actions to perform. Only items which call an action (start with `action:` or the old `service:`) are performed, other items (like `delay` or `choose`) are skipped and a warning is written to the log. Need more than that? Put it in a separate script, and call that script here.|
|`target`|No|The speakers to resume, in case they are not clear from the actions, for example when `action` calls a script. Supports `entity_id`, `device_id` and `area_id`. The script adds the targets it finds in the actions.|
|`resume_this_action`|No|Set to `false` if the actions in this call should not be resumed by a later interruption. Default is `true`. See [below](#not-resuming-the-action-itself-resume_this_action).|
|`resume_delay`|No|How long an image or a cast dashboard stays on the screen before the resume starts. Default is the `default_resume_delay` setting, or 20 seconds if that isn't set.|

### How the targets are found

The script looks for `entity_id`, `device_id` and `area_id` in each action:

* directly in the action, under `target:` and under `data:`
* in `extra` and `script_extra` (see below)
* for `tts.speak`, in `data: media_player_entity_id`

Areas and devices are converted to their entities, and only `media_player` entities of the Google Cast integration are kept. If a speaker group and one of its members are both targeted, only the speaker group is used.

## Options per action (`extra`)

Each action in `action` can have additional options. Put them under `extra`, on the same level as `action`, `target` and `data`. If you can't add keys on that level (for example in the visual editor), put them under `data` as `script_extra` instead. The script removes `script_extra` from `data` before the action is performed.

|Option|Example|Description|
|---|---|---|
|`volume`|`0.5`|The volume to set on the targets before this action is performed, between `0` and `1`. The original volume is restored afterwards.|
|`wait`|`true`|Wait until the targets of this action are finished (`idle`, `off` or `unavailable`) before the next action is performed. Use it when several actions go to the same speaker. **Don't use it on the last action**, it would block the resume.|
|`screen_tts`||Send the TTS together with a picture and text to devices with a screen. Needs the [`dummy_player`](../readme.md#dummy-player-for-tts-with-picture-and-text) setting. Speakers without a screen get the normal TTS. Contains the three options below.|
|> `large_text`|`DING DONG`|Shown large on the screen (the place of the title).|
|> `small_text`|`Someone is at the door`|Shown small on the screen (the place of the artist).|
|> `picture_url`|`http://10.0.0.5:8123/local/doorbell.jpg`|The picture to show. Must be a full URL starting with `http://` or `https://`, it can be a URL within your network.|
|`entity_id`|`media_player.kitchen`|A target of this action, if the target is not clear from the action itself (for example when calling a script). Use this to make `volume` work for such an action.|
|`device_id`|`a1b2c3…`|Same as `entity_id`, for devices.|
|`area_id`|`kitchen`|Same as `entity_id`, for areas.|

`screen_tts` works for TTS actions (any action in the `tts` domain). Devices with a screen are recognized automatically, you don't need to configure them.

## Not resuming the action itself (`resume_this_action`)

With `resume_this_action: false`, the actions of this call are not resumed when they are interrupted by a next call.

A real life example: my kids can scan a card on a tag reader to play a song. If a TuneIn stream was playing, I want that stream to resume after the song. But the kids tend to scan a card again when they don't like the song. Without this setting, the first kids song would be resumed after the second one. With `resume_this_action: false` the TuneIn stream is resumed instead.

___

# What happens when the script runs

1. The state of all Google Cast speakers is stored: what is playing, the position and the volume. Speakers which are already being resumed by another run are skipped.
1. Targets which are off are turned on, so their volume can be read and restored.
1. If YouTube Music player is playing on a target, it is paused.
1. The actions are performed one by one, with the `volume`, `wait` and `screen_tts` options of each action. With the `stop_before_action` setting, playing targets are stopped first.
1. For each target, the helper script `script.google_home_resume_helper`:
   1. waits 2 seconds, and up to 30 seconds for the speaker to change (so the interruption actually started),
   1. waits until the speaker (and its group members) is `idle`, `off` or `paused` again (at most `max_runtime`, if set; after that the speaker is not resumed),
   1. waits `resume_delay` if an image or dashboard was shown,
   1. restores the volume,
   1. resumes what was playing, and seeks to the position where it was interrupted,
   1. turns devices with a screen which were not playing off, so they go back to their photo frame.
1. The script waits until all helper scripts are finished, and cleans up.

While it runs, the script keeps track of the speakers it handles in temporary groups (`group.*_ghresume_*`). These are removed when the script is done. If a run was stopped halfway, the next run removes the groups it left behind.

___

# The automation for automatic resume

The package contains the automation **Google Home Automatic Resume**. It starts a resume automatically when:

* `media_player.play_media` is called with `announce: true` on a Google Cast speaker. TTS actions do this automatically. A `media_player.play_media` without `announce: true` (or with `announce: false`) does not start the automation.
* A Home Assistant dashboard is cast using `cast.show_lovelace_view`. Disable this with `dashboard_cast: false`.

It is a backup: the automation is started by the interruption itself, so it can be too late to store what was playing. If you know you are going to interrupt a speaker, [call the script yourself](#how-to-use-the-script).

If a target is already being resumed by the script, the automation does not start a resume for it.

Settings for the automation (see [Settings](../readme.md#settings)):

* `enable_automation`: set to `false` to disable the automation. The example settings in the package have it on `false`.
* `dashboard_cast`: set to `false` to only trigger on announcements.
* `announce_volume_automation`: the volume (between `0` and `1`) to set for announcements.

___

# Questions, issues, bugs and feature requests

Please follow the [instructions](../readme.md#questions-issues-bugs-and-feature-requests) to reach out to me.

___

# ☕ Coffee

If you like this script, please feel free to buy me a coffee (I might spend it on another beverage though).
In case you decide to do so, thanks a lot!

<a href="https://www.buymeacoffee.com/thefes" target="_blank">![Buy Me A Coffee](https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png)</a>
