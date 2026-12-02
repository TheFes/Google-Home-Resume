<picture>
  <source media="(prefers-color-scheme: dark)" srcset="/logo/TheFesCasa_logo_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="/logo/TheFesCasa_logo_light.png">
  <img alt="Shows a black thefes.casa logo in light color mode and a white one in dark color mode." src="/logo/TheFesCasa_logo_light.png">
</picture>

# Google Home Resume Package

A Home Assistant package which resumes what was playing on your Google Cast devices (Google Home / Nest speakers and displays, Chromecasts) after it was interrupted by a TTS message, a sound, an image or a dashboard cast. It also restores the volume afterwards.

## Table of contents

- [What is in the package](#what-is-in-the-package)
- [🚨 Start the script yourself, use the automation as a backup 🚨](#-start-the-script-yourself-use-the-automation-as-a-backup-)
- [Latest version](#latest-version)
- [Requirements](#requirements)
- [Installation](#installation)
- [Updating](#updating)
- [Settings](#settings)
- [Optional integrations](#optional-integrations)
  - [Spotify resume](#spotify-resume)
  - [YouTube Music resume](#youtube-music-resume)
  - [Dummy player for TTS with picture and text](#dummy-player-for-tts-with-picture-and-text)
- [Known limitations](#known-limitations)
- [Questions, issues, bugs and feature requests](#questions-issues-bugs-and-feature-requests)
- [Why not a blueprint?](#why-not-a-blueprint)
- [Documentation for AI assistants](#documentation-for-ai-assistants)
- [☕ Coffee](#-coffee)

___

## What is in the package

This package started in 2020 as a simple script to resume a Google Cast device after a TTS message. Over the years more functionality was added, and related scripts were combined into this one package.

|Part|Entity|What it does|Documentation|
|---|---|---|---|
|**Google Home Resume** script|`script.google_home_resume`|Performs the actions you give it (TTS, play a sound, show an image, …) and resumes the interrupted speakers afterwards, restoring the volume.|[Google Home Resume](docs/google_home_resume.md)<br>[Examples](docs/examples/examples_google_home_resume.md)|
|Google Home Resume - Helper Script|`script.google_home_resume_helper`|Does the actual resume of one speaker. Used by the other scripts, you don't call it yourself.||
|Google Home Automatic Resume automation|`automation.google_home_automatic_resume`|Starts the resume automatically on announcements and dashboard casts.|[The automation](docs/google_home_resume.md#the-automation-for-automatic-resume)|
|**Google Home Voice** script|`script.google_home_voice`|Sends an action (like a TTS reply) to the speaker on which you just gave a voice command.|[Google Home Voice](docs/google_home_voice.md)|
|**Google Home Event** script|`script.google_home_event`|Stores what your speakers are playing, and resumes it later (for example when you come back home).|[Google Home Event](docs/google_home_event.md)|
|Resume data binary sensor|`binary_sensor.resume_data_google_home_event`|Holds the data stored by the Google Home Event script.|[Google Home Event](docs/google_home_event.md)|

The scripts can resume:

* Web streams (like TuneIn radio) and other media with an `http(s)` URL
* Spotify (requires [Spotcast](#spotify-resume))
* YouTube Music played using the [YouTube Music player](#youtube-music-resume) custom integration
* YouTube and YouTube Music videos on devices with a screen
* BBC Sounds, and BBC iPlayer on devices with a screen
* A complete Google Home speaker group after one of its members was interrupted, and the members after the group was interrupted

___

# 🚨 Start the script yourself, use the automation as a backup 🚨

The automation which starts the resume automatically is meant as a backup, it is a bit flaky. If you know you are going to send something (like a TTS or an mp3) and want to resume what was playing afterwards, **call `script.google_home_resume` yourself** and put your action in it. See [How to use the script](docs/google_home_resume.md#how-to-use-the-script).

___

## Latest version

### 2026.12.0

#### 🚨 BREAKING

* Spotify resume now requires [Spotcast](https://github.com/Mincka/spotcast) version 6 or newer, the maintained fork by [Mincka](https://github.com/Mincka). The old Spotcast repository is no longer maintained, and support for older Spotcast versions (`spotcast.start`) is removed. See [Spotify resume](#spotify-resume) for the setup.
* The `primary_spotcast` setting is removed, the account playing on a speaker is now detected automatically. You can remove it from your settings.
* Home Assistant 2024.10 or newer is required (Spotify resume needs the version Spotcast requires).

#### 🌟 IMPROVEMENTS

* The Spotify account playing on a speaker is detected using the Spotify Connect devices of Spotcast. This now also works for the Google Home Voice script, the Google Home Event script and the automation.
* Spotify data is refreshed by updating the Spotcast entities, instead of reloading Spotcast.
* Speakers are also matched to Spotify Connect devices on the device name, and the matching is case insensitive, so the entity name in Home Assistant no longer needs to match the name in the Google Home app ([#23](https://github.com/TheFes/Google-Home-Resume/issues/23)).
* Use `action`, `triggers`, `conditions` and `actions` everywhere in the package.
* Added tests for the templates in the package, which run on every change in this repository.

#### 🐛 BUG FIXES

* Speakers which were already being resumed by another run of the script were not detected, so the second run could store and resume the TTS message of the first run.
* `resume_this_action: false` had no effect.
* The resume of one speaker could remove all other speakers from the group of entities which should not be resumed.
* Speakers which became `unavailable` after a `wait` action were not seen as finished.
* The Google Home Voice script failed for actions using `action:` instead of `service:` with `use_resume: false` and `target_variable`.
* The automation stopped working if all settings were removed from the package.
* The automation could wait forever if the speaker never became idle before setting the announcement volume.

### Previous versions

* [General package changes](docs/changelogs/changelog_general.md)
* [Google Home Resume script and automation](docs/changelogs/changelog_google_home_resume.md)
* [Google Home Voice script](docs/changelogs/changelog_google_home_voice.md)
* [Google Home Event script and template sensor](docs/changelogs/changelog_google_home_event.md)

___

## Requirements

* Home Assistant 2024.10 or newer.
* The [Google Cast integration](https://www.home-assistant.io/integrations/cast/). Only `media_player` entities of this integration are resumed.
* Optional: [Spotcast](https://github.com/Mincka/spotcast) version 6 or newer, for [Spotify resume](#spotify-resume).
* Optional: the [YouTube Music player](https://github.com/KoljaWindeler/ytube_music_player) custom integration, for [YouTube Music resume](#youtube-music-resume).
* Optional: a [dummy player](#dummy-player-for-tts-with-picture-and-text), to send a TTS together with a picture and text to a device with a screen.

___

## Installation

The package is one YAML file, [`google_home_resume.yaml`](google_home_resume.yaml). Use a file editor (like the [Studio Code Server](https://my.home-assistant.io/redirect/supervisor_addon/?addon=a0d7b954_vscode) or [File editor](https://my.home-assistant.io/redirect/supervisor_addon/?addon=core_configurator) add-on) for these steps, they can't be done in the Home Assistant UI.

1. If you don't use packages yet, add this to your `configuration.yaml`:
   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```
1. Create a folder named `packages` in your configuration folder (the folder where `configuration.yaml` is located).
1. Create a file named `google_home_resume.yaml` in that folder, and paste the [contents of the package](https://raw.githubusercontent.com/TheFes/Google-Home-Resume/main/google_home_resume.yaml) in it.
1. Change the [settings](#settings) at the top of the file to match your setup. All settings are optional.
1. Restart Home Assistant ([![Open your Home Assistant instance and show your server controls.](https://my.home-assistant.io/badges/server_controls.svg)](https://my.home-assistant.io/redirect/server_controls/)).

___

## Updating

The package file has two parts, separated by this line:

```yaml
#### TO UPDATE TO A NEW VERSION, REPLACE EVERYTHING BELOW THIS LINE ####
```

1. Read the [latest version](#latest-version) notes for breaking changes, and change your settings if needed.
1. Keep everything above that line (your settings).
1. Replace everything below that line with the same part of the [new package file](https://raw.githubusercontent.com/TheFes/Google-Home-Resume/main/google_home_resume.yaml).
1. Restart Home Assistant. If only the scripts or the automation changed, reloading Scripts, Automations and Template entities in Developer Tools > YAML is enough.

The version you have installed is shown in the `version` variable of the script traces, and in the `version` attribute of `binary_sensor.resume_data_google_home_event`.

<details>
<summary>Updating from a version older than 2022.12</summary>

**Older than 2022.11** (versions not using the `YYYY.MM` numbering, so not a package yet): remove the existing Google Home scripts (Resume, Voice and Event), the Google Home Resume automation and the template sensor of the Google Home Event script. Reload Scripts, Automations and Template entities in Developer Tools > YAML, or restart Home Assistant. Then follow the [installation](#installation).

**2022.11**: remove the separate Google Home Voice script and the Google Home Event package if you used those, and reload Scripts and Template entities. Then add the `voice_settings` to your settings, **next to** `settings`, not inside it. The line `voice_settings: &voice_settings` is required, otherwise you will get errors while loading the configuration.

```yaml
## correct
settings: &settings
  default_volume_level: 0.25
voice_settings: &voice_settings

## also correct
voice_settings: &voice_settings
settings: &settings
  default_volume_level: 0.25

## not correct, default_volume_level is now part of voice_settings
settings: &settings
voice_settings: &voice_settings
  default_volume_level: 0.25
```

After that, replace everything below the update line as described above.

</details>

___

## Settings

The settings are at the top of the package file, under `settings: &settings`. All settings are optional, you can remove the ones you don't need, but **always keep the line `settings: &settings`** (and `voice_settings: &voice_settings`). If you use speaker groups created in the Google Home app, you should add them to `speaker_groups`.

|Setting|Default|Example|Description|
|---|---|---|---|
|`speaker_groups`|none|[Example](google_home_resume.yaml#L20-L28)|The speaker groups created in the Google Home app, with their members. The key is the `media_player` entity of the speaker group, the value is a list with the `media_player` entities of its members. Groups created in Home Assistant (media player groups) don't need to be added, their members are found automatically.|
|`radio_data`|none|[Example](google_home_resume.yaml#L16-L19)|A picture and title to show on devices with a screen when a web stream is resumed. The key is the `media_artist` of the stream (check the attributes of the speaker in Developer Tools > States). The picture should be a full URL (starting with `http://` or `https://`), not a Home Assistant internal path.|
|`default_volume_level`|`0.25`|`0.5`|The volume to restore if the volume before the interruption could not be read. This is a failsafe, and is not used for the TTS message.|
|`dummy_player`|none|`media_player.vlc_telnet`|The media player used to generate the TTS message for a TTS with picture and text. See [Dummy player](#dummy-player-for-tts-with-picture-and-text). Required for that feature only.|
|`default_resume_delay`|`20` seconds|`seconds: 20`|How long an image or a cast dashboard stays on the screen before the resume starts. Accepts the [delay](https://www.home-assistant.io/docs/scripts/#wait-for-time-to-pass-delay) formats, so `20`, `"00:00:20"` and `seconds: 20` all work. Can be overruled per call with `resume_delay`.|
|`max_runtime`|none|`minutes: 10`|The maximum time the script waits for a speaker to finish the interruption. If it takes longer, the speaker is not resumed and a warning is logged. This avoids speakers being stuck as "being resumed", which would block them from being resumed after a new interruption. Make it longer than your longest interruption (a 10 minute song needs more than 10 minutes). Accepts the [delay](https://www.home-assistant.io/docs/scripts/#wait-for-time-to-pass-delay) formats.|
|`stop_before_action`|`false`|`true`|Stop the targets which are playing before each action is performed.|
|`enable_automation`|`true`|`false`|Use the [automation](docs/google_home_resume.md#the-automation-for-automatic-resume) for automatic resume. Note that the example settings in the package set this to `false`.|
|`dashboard_cast`|`true`|`false`|Let the automation also start a resume when a Home Assistant dashboard is cast to a device.|
|`announce_volume_automation`|none|`0.4`|The volume the automation sets for announcements (between `0` and `1`). Remove it or leave it empty to keep the current volume.|

The two settings under `voice_settings` are for the Google Home Voice script, and are described in its [documentation](docs/google_home_voice.md#settings).

___

## Optional integrations

### Spotify resume

Spotify is resumed using [Spotcast](https://github.com/Mincka/spotcast) version 6 or newer, the maintained fork of Spotcast by [Mincka](https://github.com/Mincka) (the original repository is no longer maintained). Install it using the [Spotcast documentation](https://github.com/Mincka/spotcast#readme). Spotcast is set up in the UI, and uses the [Spotify integration](https://www.home-assistant.io/integrations/spotify/) for the application credentials.

The script uses `spotcast.transfer_playback` to continue the playback on the speaker where it was interrupted, and then seeks to the position where it stopped.

**One Spotify account:** nothing else is needed.

**Multiple Spotify accounts:**

* Add each Spotify account as a separate Spotcast entry, and make one of them the default account in Spotcast.
* Spotcast creates a media player for each Spotify Connect device of an account (like `media_player.kitchen_hub_john_doe_spotcast`). The device which is playing for an account has the state `on`. The script uses these media players to find out which account is playing on which speaker, and resumes the speaker using that account.
* A Spotify Connect device is linked to a speaker by name: the name of the Spotify Connect device (the name in the Google Home app) is compared, case insensitive, to the name of the cast `media_player` and the name of its device in Home Assistant. The device name comes from the speaker itself, so renaming the entity or device in Home Assistant is no problem.
* If no account can be found, the default Spotcast account is used.
* Just before the state of the speakers is stored, the script refreshes the Spotcast entities.

**Updating from the old Spotcast:** remove the old Spotcast integration (and the `spotcast:` section in `configuration.yaml` if you still have that), install Spotcast from [Mincka/spotcast](https://github.com/Mincka/spotcast), and remove `primary_spotcast` from your settings.

### YouTube Music resume

YouTube Music on a speaker without a screen can only be resumed if it was started with the custom [YouTube Music player](https://github.com/KoljaWindeler/ytube_music_player) integration. That's easy using the media browser [![Open your Home Assistant instance and browse available media.](https://my.home-assistant.io/badges/media_browser.svg)](https://my.home-assistant.io/redirect/media_browser/). No settings are needed.

### Dummy player for TTS with picture and text

On devices with a screen (like a Nest Hub) you can send a TTS together with a picture and text. This needs a dummy `media_player` which accepts TTS messages:

1. The script sends the TTS to the dummy player, so Home Assistant generates the audio file.
2. It takes the URL of that audio file, and plays it on the real target together with your picture and text.

The dummy player must support TTS. The `media_player` of the [VLC Telnet integration](https://www.home-assistant.io/integrations/vlc_telnet/) does:

* On Home Assistant OS or a supervised install, install the [VLC add-on](https://my.home-assistant.io/redirect/supervisor_addon/?addon=core_vlc) and start it. Home Assistant detects it, and you can add the VLC Telnet integration. Use the created `media_player.vlc_telnet` as `dummy_player`.
* Otherwise, you can possibly use the media player of the [browser_mod](https://github.com/thomasloven/hass-browser_mod) custom integration. Or buy an extra Nest Mini, set the volume to `0` and hide it somewhere 😉

Set the entity in the `dummy_player` setting, and use `screen_tts` in your call, see [the example](docs/examples/examples_google_home_resume.md#send-tts-with-picture-and-text-for-a-player-with-a-screen).

___

## Known limitations

* Speaker groups created on the fly in the Google Home app (for example adding the Living Room speaker to Spotify playing on the Kitchen speaker) are not recognized. The Google Cast integration no longer reports these speakers as playing, so they won't be resumed.
* When Spotify starts playing or switches to a new song, Spotcast can briefly report no active device. If the script starts at that moment, the default Spotcast account is used for the resume. To minimize this, the Spotcast entities are refreshed just before the state of the speakers is stored when multiple accounts are used.
* YouTube and YouTube Music resume only the video or song which was playing at the time of the interruption, not the playlist. Without the [YouTube Music player](#youtube-music-resume) integration this only works on devices with a screen.
* The automation can miss an interruption, or start too late. That's why it's a backup, see [above](#-start-the-script-yourself-use-the-automation-as-a-backup-).

___

## Questions, issues, bugs and feature requests

Open an [issue](https://github.com/TheFes/Google-Home-Resume/issues) on this GitHub repository.

If something isn't working, a trace of the script is needed in most cases to find the cause. To download a trace:

1. Go to Settings > Automations & scenes > Scripts [![Open your Home Assistant instance and show your scripts.](https://my.home-assistant.io/badges/scripts.svg)](https://my.home-assistant.io/redirect/scripts/).
1. Find the Google Home script you used, open the three dots menu on the right of it, and select **Traces**.
1. Select the trace which contains the error.
1. Open the three dots menu in the top right corner, and select **Download trace**.
1. Repeat this for the **Google Home Resume - Helper Script** if the problem is in the resume itself.

Attach the json files to the GitHub issue. If you ask for help somewhere else, share each json file using a code sharing website like [dpaste.org](https://dpaste.org), with a separate link for each file.

___

## Why not a blueprint?

I've been asked a couple of times if I considered making a blueprint of this script. It would make updates easier, but there are some things which make it complicated:

* You need to provide information on your speaker groups and other settings. That would mean entering it each time you create a script from the blueprint, or adding it again each time the blueprint is updated, which removes the advantage of easy updates.
* I tried to work around this using includes, but the blueprint resolves the include once and puts the content in the YAML, instead of keeping the include.
* The package uses large and complicated templates, which would be converted to messy one-line templates, making them impossible to read and debug.

So, basically, I gave it a try, and decided it would not work :)

___

## Documentation for AI assistants

If you use an AI assistant (LLM) to help you with this package, point it to [`llms.txt`](llms.txt) or the [LLM reference](docs/llm_reference.md). The reference describes all scripts, fields, settings and their behavior in one page, and lists common mistakes to avoid.

___

## ☕ Coffee

If you like this package, please feel free to buy me a coffee (I might spend it on another beverage though).
In case you decide to do so, thanks a lot!

<a href="https://www.buymeacoffee.com/thefes" target="_blank">![Buy Me A Coffee](https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png)</a>
