# Changelog

* General changes for the [Google Home Resume package](../../google_home_resume.yaml)
* More information [here](../../readme.md)

### Version 2026.12.1

#### 🐛 Bug fixes

* `max_runtime` had no effect. It now limits how long the script waits for a speaker to finish the interruption. If that takes longer, the speaker is not resumed and a warning is logged, so it can't stay stuck as "being resumed" ([#30](https://github.com/TheFes/Google-Home-Resume/pull/30)).
* `resume_volume` of the Google Home Event script had no effect. The speakers are now resumed with this volume ([#30](https://github.com/TheFes/Google-Home-Resume/pull/30)).

#### 📖 Documentation

* The documentation is reviewed and rewritten to match the package, with clearer installation and update steps ([#29](https://github.com/TheFes/Google-Home-Resume/pull/29)).
* Added a [reference for AI assistants](../llm_reference.md) and [`llms.txt`](../../llms.txt) ([#29](https://github.com/TheFes/Google-Home-Resume/pull/29)).

### Version 2026.12.0

#### 🚨 Breaking

* Spotify resume now requires [Spotcast](https://github.com/Mincka/spotcast) version 6 or newer, the maintained fork by [Mincka](https://github.com/Mincka). The old Spotcast repository is no longer maintained, and support for older Spotcast versions (`spotcast.start`) is removed. See [Spotify resume](../../readme.md#spotify-resume) for the setup.
* The `primary_spotcast` setting is removed, the account playing on a speaker is now detected automatically. You can remove it from your settings.
* Home Assistant 2024.10 or newer is required (Spotify resume needs the version Spotcast requires).

#### 🌟 Improvements

* The Spotify account playing on a speaker is detected using the Spotify Connect devices of Spotcast. This now also works for the Google Home Voice script, the Google Home Event script and the automation.
* Spotify data is refreshed by updating the Spotcast entities, instead of reloading Spotcast.
* Speakers are also matched to Spotify Connect devices on the device name, and the matching is case insensitive, so the entity name in Home Assistant no longer needs to match the name in the Google Home app ([#23](https://github.com/TheFes/Google-Home-Resume/issues/23)).
* Use `action`, `triggers`, `conditions` and `actions` everywhere in the package.
* Added tests for the templates in the package, which run on every change in this repository.

#### 🐛 Bug fixes

* Speakers which were already being resumed by another run of the script were not detected, so the second run could store and resume the TTS message of the first run.
* `resume_this_action: false` had no effect.
* The resume of one speaker could remove all other speakers from the group of entities which should not be resumed.
* Speakers which became `unavailable` after a `wait` action were not seen as finished.
* The Google Home Voice script failed for actions using `action:` instead of `service:` with `use_resume: false` and `target_variable`.
* The automation stopped working if all settings were removed from the package.
* The automation could wait forever if the speaker never became idle before setting the announcement volume.

### Version 2024.9.0

#### 🌟 Improvements

* Add support for the change from `service` to `action`

### Version 2023.8.0

#### 🚨 BREAKING

* Removed support for Music Assistant. The integration is broken for a couple of months already, and the new version is still in beta. Will look at it again if the final version of MA2 is released

### Version 2022.12.3

#### 🌟 Improvements

* The automation is now also triggered if a Home Assistant group is targeted which has cast entities as its members

### Version 2022.12.2

#### 🐛 Bug fixes

* Add default to provide empty dictionary for `settings` in case no settings are provided.

### Version 2022.12.1

#### 🌟 Improvements

* (2022.12.1) New setting: `max_runtime` has been added. Here you can define a time period after which the scripts should be stopped, to avoid them waiting for ages. Take into account that this has to be longer than the interruption, so if you play a song of 10 minutes, the `max_runtime` has to be set longer than that
* (2022.12.1) The `spotcast.start` service call is now issued twice, this should help in resuming Spotify

### Version 2022.12.0

#### 🚨 Breaking
* The settings in the top section now also have a section with `voice_settings`. This needs to be added to versions prior to 2022.12, otherwise your configuration will not work. More information can be found in the  [update instructions](../../readme.md#updating)

#### 🌟 Improvements

* All scripts related to the Google Home devices are now combined in one package. This brings toghether the Google Home Resume, Google Home Voice and Google Home Event script. For me it makes it easier to update them, I can make more efficient usage of YAML anchors,so I don't need to update templates and settings in 3 places.
* A lot of bigger and smaller template fixes
* More usage of YAML anchors, which also reduces the total number of lines for the combined scripts
