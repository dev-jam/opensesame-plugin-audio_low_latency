# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](http://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [14.2.9] - 2027-01-02

- readme and package description: this plugin is legacy. It gets fixes for serious bugs until 31 December 2027; use opensesame-plugin-audio_direct for new experiments. The readme tells which items and variables replace those of this plugin

## [14.2.8] - 2027-01-02

- fixed: under Windows, a stop or pause/resume key 0-9 of a background item did not respond to the numeric keypad. The README lists the keys that background items support under Windows
- added: a warning when a variable in the filename of a recording changed after the record item was prepared, e.g. the response of the same trial: the recording then has the old value in its name

## [14.2.7] - 2027-01-01

- fixed: with the setting *Cache to RAM*, a recording was lost (an empty file) when the sound device gave an error or the experiment was aborted during it. What was recorded until then is now saved, as without that setting
- fixed: a recording in WASAPI exclusive mode waited forever, also for its duration and a stop, when the sound device gave no audio. After 5 s it now ends with an error
- fixed: with WASAPI and 1 channel, on a device that only accepts 2 channels, a sound played twice as fast with gaps, and a recording was half as fast with half of it missing (read in the code of PortAudio 19.7.0, which doesn't convert 1 channel to 2 for the way the items play and record). Now the init item gives an error: use 2 channels
- added: a warning when a device doesn't support the bit depth in WASAPI exclusive mode and PortAudio converts to a lower one. The README said that such a device can't be opened
- fixed: a background item with a stop or pause/resume key took key presses away from a keyboard_response that ran at the same time (Linux, backends legacy and xpyriment), and the keyboard_response took the stop key: responses were missing, or the key did nothing. Background items now read only their own keys and leave all of them for the other items, as they did under Windows. So a stop key is now also a response when the keyboard_response allows that key
- fixed: Escape during a background item with keys was sometimes taken by its thread: after Q the experiment went on, until the wait or stop item. Only the experiment itself reads Escape now
- fixed: with *Do not overwrite existing files* off, a record item emptied the existing recording in its prepare phase, also when the item was then skipped (run if) or the experiment stopped before it. It now does that right before the recording

## [14.2.6] - 2026-12-27

- fixed: a recording in WASAPI exclusive mode missed short parts, without an error: measured with opensesame-plugin-audio_direct, which had the same code, 2.7 ms every 0.28 s with 4 periods of 1024 frames (48 kHz, Realtek). It now reads whole packets of the sound card instead of whole periods, so its duration is rounded to those. With 12 or more periods parts are still missing: see the README
- added: overruns are counted for a recording in WASAPI exclusive mode, whose small buffer can overflow (before: "unknown", so a missing part went unnoticed)

## [14.2.5] - 2026-12-27

- fixed: with SoundDevice a playback ended when its last period was written, up to one buffer before the end of the sound: audio_low_latency_play_bg_wait, and audio_low_latency_play_fg with a set duration, went on too early, and time_stimulus_offset_[item_name] was too early (e.g. 90 ms with 4 periods of 1024 frames at 44.1 kHz). They now wait until the sound has been played, as with PyAlsaAudio, so the items after it start later than before. PyAlsaAudio didn't have this and doesn't change
- fixed: with SoundDevice audio_low_latency_play_fg waited too long after a pause, up to one buffer

## [14.2.4] - 2026-12-27

- fixed: a logger that ran after a bg_start item but before its playback or recording had started or ended (e.g. during its delay) logged the time_stimulus_onset_[item_name], time_stimulus_offset_[item_name] and number of underruns or overruns of the previous cycle; when that logger was the first to run, these columns were missing from the whole log file. They are now NA until the playback or recording sets them. A logger after the bg_wait or bg_stop item was and is right
- fixed: a stop during the delay (the bg_stop item, or a stop key, also of the fg items) only worked after the delay, and then about one period of the sound was still played or recorded. It now ends the item at once, without playing or recording: the onset and offset are NA, a recording is an empty wave file, and the stop delay of a recording is skipped

## [14.2.2] - 2026-12-27

- fixed: when the bg_wait, bg_stop, bg_pause or bg_resume item of a background playback or recording came in the next cycle of a loop (after OpenSesame had prepared the bg_start item for that cycle), the running playback or recording took over the settings of the next one, without a message: it ended at the duration of the next cycle (a sound with a duration of 1000 ms stopped at 500 ms), a pause ended at once instead of at the bg_resume item, the stop and pause/resume keys no longer worked, and audio_low_latency_[kind]_start_key_presses and _key_timestamps were emptied before the logger could log them. A playback or recording now keeps the settings it started with. Experiments with the bg_wait or bg_stop item in the same cycle as the bg_start item were not affected

## [14.2.1] - 2026-11-29

- fixed: with PyAlsaAudio, the stop and pause/resume keys of audio_low_latency_play_fg and _play_bg_start were not checked while the last periods of the sound played (up to one buffer, e.g. 93 ms with 4 periods of 1024 frames at 44.1 kHz): a key pressed then did nothing, was not logged, and stayed in the queue for the next keyboard item (measured: 11 of 40 stop keys in a 300 ms sound). They are now checked until the sound has played; a pause key pauses it, a stop key ends it as during the sound
- fixed: with garbage collection disabled (the default), OpenSesame collects garbage at the end of every sequence run, and that full collection holds Python's lock (the GIL) for about 20 ms (measured: 22 ms median, up to 37 ms): with a loop or sequence that ends during a background playback or recording, the thread still came late (measured with periods of 256 frames x 2: about 19 underruns per second of sound with a loop of sketchpads of 20 ms, and a delay of 50 ms ending at 50-70 ms). While a background item runs, that collection now only collects the youngest objects (at most about 1 ms; then no underruns and 50 ms); after the last background item has ended the next sequence collects fully again. Shared with opensesame-plugin-radboudbox 7.1.3 and later
- changed: the init items also warn for opensesame-plugin-radboudbox 7.1.2 (it shares the timing protection, but not the garbage collection part); the warning now says to update to 7.1.3
- readme: stopping a playback (the queued audio still plays), and the garbage collection during background items

## [14.2.0] - 2026-11-29

- fixed: with the legacy backend, audio_low_latency_play_bg_start and audio_low_latency_record_bg_start could have buffer underruns or overruns while a sketchpad or another item with a duration ran, because pygame's delay keeps Python's lock (the GIL) in its busy wait (the whole duration below 24 ms, the last 2-13 ms above it), and the thread needs the GIL to write or read the next period: measured with periods of 256 frames x 2 (44.1 kHz), about 13 underruns or overruns per 300 ms during sketchpads of 20 ms, and some during items of 5 ms. While a background playback or recording runs (from its bg_start item to its bg_wait or bg_stop item, or the end of the experiment), Python's switch interval is now 0.1 ms (5 ms by default), and with the legacy backend OpenSesame's clock.sleep() is replaced by one with the same timing whose busy wait lets the thread in
- fixed: the same lock made the delay of the bg_start items end late, at the end of the clock.sleep() that the main thread was in (a delay of 50 ms: 60-70 ms with items of 20 ms), and time_stimulus_offset_[item_name] up to 20 ms late
- added: the protection of the background items is shared with opensesame-plugin-radboudbox 7.1.2 and later: when a background playback or recording and a background button collection run at the same time, it stays until the last of them ends
- changed: audio_low_latency_play_bg_start goes on to the next item when its thread has written the first period of the sound, audio_low_latency_record_bg_start when its thread is about to read the first period (with a delay: when the delay starts). Before, the next item started as soon as the thread was started, and the main thread could keep the thread from writing (or reading) until the end of an item with a duration; measured, this happened rarely (in a few % of the trials at most, 1-11 ms), because the thread is usually at its first write within 0.4 ms. The next item now starts about 0.4 ms later
- fixed: the delay of the bg_start items (and their wait at the end of a resumed playback) ended up to about 1 ms late (median 0.6 ms on Linux; on Windows with Python 3.10 possibly more): it slept in steps of 1 ms until the delay had passed. It now sleeps until 2 ms before the end and waits the rest
- added: the init items warn when the experiment has a background item of opensesame-plugin-radboudbox 7.1.0 or 7.1.1, which protect their timing in the same way but don't share it: the one that ends first takes the protection away from the other. Not in dummy mode
- readme: what the delay of the play and record items is for (a sound after a visual stimulus while the next items run), and the timing of the background items

## [14.1.0] - 2026-11-22

- changed: pygame is no longer a requirement: the init items only use it to stop the pygame mixer before they open the audio device, and that mixer can only be running when pygame is installed. Without pygame the plug-in now loads and the init items skip that step (before: the plug-in did not load). With pygame-ce, which provides the same module, the mixer is stopped as with pygame. Installing the plug-in no longer installs pygame

## [14.0.0] - 2026-11-08

- changed: the play and record items have new names that say foreground or background: audio_low_latency_play and audio_low_latency_record are now audio_low_latency_play_fg and audio_low_latency_record_fg, and the background items have bg_ in their names (e.g. audio_low_latency_play_start is audio_low_latency_play_bg_start, audio_low_latency_play_pause is audio_low_latency_play_bg_pause). Experiments made with an older version open and run as they are (the old names are aliases) and are saved with the new names; item names, log variables (also audio_low_latency_[kind]_start_key_presses) and the init items stay the same. An experiment saved with this version can't be used with an older version. Error messages name the items by their item types
- fixed: a record item that is used twice (a linked copy in the same sequence, or in two places that are prepared before either runs) is now an error that says to use a second item; before, the first recording went into the file of the second prepare, the first file stayed empty, and the second run stopped the experiment with "'NoneType' object has no attribute 'write'" ("An unexpected error occurred" for the foreground item). Also in dummy mode. A record item in a loop, also one that some iterations skip, works as before

## [13.1.4] - 2026-11-08

- readme and package description: the two modules (PyAlsaAudio, SoundDevice) in the introduction, installation with pip, documentation link with https

## [13.1.3] - 2026-11-06

- changed: the licence is stated as GPL-3.0-or-later (README, `__license__`); the source files carry a copyright notice instead of the header of the OpenSesame example plugin; the copyright years in the README run from the first release; the authors e-mail is mail@bobrosbag.nl

## [13.1.2] - 2026-10-26

- added: the play and play start items log the number of buffer underruns as `audio_low_latency_play_underruns_<item name>`, the record and record start items the number of overruns as `audio_low_latency_record_overruns_<item name>` (before, only a warning in the debug window). PyAlsaAudio only: with SoundDevice the value is "unknown" (PortAudio doesn't report them for WASAPI, and for ALSA one write late, including the pause between sounds); "dummy mode" in dummy mode

## [13.1.1] - 2026-10-26

- changed: the host API setting of the init items no longer offers "all", which showed the devices of all host APIs together: on Windows most devices are listed once per host API with the same name, so the host API of a device couldn't be seen. Every device is still available under its own host API. PyAlsaAudio shows "ALSA" (disabled) instead of "all". Experiments with "all" (13.0.0 and 13.1.0) or without a host API setting (before 13.0.0) still open the first device with the chosen name; opening the init item in the GUI replaces "all" by the host API of that device, so the same device stays selected. The host API errors no longer list "all"

## [13.1.0] - 2026-10-26

- fixed: the record and record start items overwrote an existing file when *Do not overwrite existing files* had a value other than yes or no (e.g. `Yes` or `1` from a variable); now it is an error, also in dummy mode
- fixed: since 12.0.0, a second init item of the same kind (e.g. to switch to another device) gave the warning "failed to close audio device", although it had closed the device of the first one
- fixed: the plug-in accepted pyalsaaudio 0.8.4 and later, but since 11.0.0 the init items need 0.11.0 (`info()` reports `physical_bits` since 0.11.0): with an older pyalsaaudio, which pip keeps when it is installed already, PyAlsaAudio gave "An unexpected error occurred" (KeyError: 'physical_bits'). The plug-in now requires pyalsaaudio 0.11.0 or later
- readme: the buffer of SoundDevice follows the number of periods since 13.0.0; which log variables only SoundDevice sets, and how a text can show them with PyAlsaAudio; where recordings are saved; hw: and plughw: devices. Item texts: "at the beginning", "in the foreground"; the package description no longer says "on Linux"
- changed: the hints that were in tooltips, which OpenSesame doesn't show, are in the labels: the allowed bit depths, "ms or sound" and "ms or infinite" for the duration, the separator of the pause/resume and stop keys, and that the recording filename gets ".wav"; the other tooltips are removed (GUI texts only)
- changed: the plug-in requires sounddevice 0.5.1 or later: the ASIO devices of 13.0.0 need `SD_ENABLE_ASIO`, which sounddevice has since 0.5.1. Before, any version was accepted and pip kept an older one, which listed no ASIO devices (with the message "ASIO is not available"). Installing the plug-in now upgrades an older sounddevice

## [13.0.0] - 2026-10-25

- added: the init items log the period size and buffer size that the sound card uses as `audio_low_latency_play_period_size_actual`, `_buffer_size_actual` and the same for record (on Linux from /proc/asound for PyAlsaAudio devices with CARD= and the "(hw:X,Y)" devices of SoundDevice and PyAudio; on Windows the WASAPI buffer size with SoundDevice; else "unknown"); with SoundDevice and PyAudio, a period size other than the chosen one is a warning
- fixed: the PyAudio init items showed the estimated latency in seconds with "ms" as unit (e.g. "0.0232ms" for 23.2 ms); the record init item showed the frames recorded so far as "Buffer size", the play init item shows the frames available for writing as such instead of as "Buffer size" (messages only)
- added: with SoundDevice and PyAudio, the init items log the latency that PortAudio reports for the stream as `audio_low_latency_play_portaudio_latency` and `audio_low_latency_record_portaudio_latency` (ms, also on Windows and macOS); the message "PortAudio latency" replaces the "Estimated output/input latency" message of PyAudio
- fixed: PyAlsaAudio found the hardware parameters of the device from its name: `hdmi:CARD=X,DEV=0` was checked against PCM device 0 (e.g. the analog output) instead of the HDMI device, and only substream 0 was read; devices without "CARD=...," in the name (e.g. `default:CARD=X`, `sysdefault:CARD=X`, `hw:0,0`, `plughw:1,0`) were not checked. Now the card, device and substream that ALSA reports for the opened device are used, also for `_period_size_actual` and `_buffer_size_actual`. Behaviour change: these devices are now checked, so e.g. `default:CARD=X` through dmix gives an error when the sound card runs with another period size or number of periods than chosen
- fixed: on Windows, SoundDevice and PyAudio listed DirectSound and WDM-KS devices, but with DirectSound nothing was played or recorded, without an error (PortAudio's blocking read and write do nothing for DirectSound), and WDM-KS devices could not be opened. They are no longer listed (also not in `audio_low_latency_<play|record>_device_dict`); an experiment with such a device gives an error that says why
- changed: on Linux, SoundDevice and PyAudio no longer list the devices of PortAudio's OSS host API (/dev/dsp, the OSS emulation of the kernel), which bypass ALSA; an experiment with such a device gives an error that points to PyAlsaAudio and ALSA
- added: a host API setting in the init items for SoundDevice and PyAudio (e.g. MME or Windows WASAPI; default "all", as before): the device list shows only the devices of that host API, so a device whose name also exists under another host API can be chosen (before, the first one, MME on Windows, was always used). The host API of the opened device is logged as `audio_low_latency_play_host_api` and `audio_low_latency_record_host_api`
- added: a WASAPI exclusive mode setting in the init items for SoundDevice with host API "Windows WASAPI" (default off): the stream uses the device without the Windows mixer, so the bit depth, sample rate and buffer reach the sound card; whether it is used is logged as `audio_low_latency_play_wasapi_exclusive` and `audio_low_latency_record_wasapi_exclusive`. A sample rate that WASAPI refuses in shared mode now explains that only the rate of the Windows sound settings is accepted, and names that rate
- added: on Windows, SoundDevice lists ASIO devices: the plug-in sets `SD_ENABLE_ASIO` before SoundDevice is imported, so SoundDevice loads its PortAudio library with ASIO. Behaviour change: PortAudio then loads every installed ASIO driver when the init items are created, also in experiments without ASIO
- added: with SoundDevice and PyAudio, the init items also log `audio_low_latency_<play|record>_periods`, `_buffer_size` (the period size times the number of periods) and `_buffer_time`, as with PyAlsaAudio; PortAudio doesn't use them, the buffer it uses is in `_buffer_size_actual`
- added: a sample rate that an ASIO driver refuses explains that the driver refuses it and names the driver's current sample rate (0 Hz: the driver may not work at all)
- added: in WASAPI exclusive mode the play items write one buffer of silence after each sound and when they pause: the sound card plays its buffer again until new data comes in, which sounded as ringing after a sound (also with long pauses). The play items then end about one buffer later (when the sound has been played, as with PyAlsaAudio), which also moves `time_stimulus_offset_<item>`
- added: in WASAPI exclusive mode the init item and the play items show a message about the silence they write (with verbose mode)
- removed: the PyAudio module. PyAudio is no longer maintained (last release 0.2.14, November 2023) and has wheels for Windows only, so installing the plug-in built it from source on Linux and macOS; SoundDevice uses the same PortAudio and can do more (WASAPI exclusive mode, ASIO, 32 bit). An experiment with module PyAudio gives an error, also in dummy mode, that points to SoundDevice, which lists the same devices; the buffer and latency may differ (SoundDevice asks PortAudio for its high default latency, PyAudio asked for the low one). The plug-in no longer depends on pyaudio, and `experiment.pyaudio_module_name` is gone
- changed: with SoundDevice, the number of periods per buffer is used too: the init items ask PortAudio for a latency of (periods - 1) periods, so that its buffer becomes about periods times the period size (PortAudio and the sound card round it; see `_buffer_size_actual`). Before, SoundDevice's default latency set the buffer (e.g. 2048 frames for periods of 128 to 512 frames at 44100 Hz on Linux). The setting is now enabled in the GUI for SoundDevice. Behaviour change: with the default 4 periods the buffer is often larger than before
- changed: in WASAPI exclusive mode the silence after a sound is the WASAPI buffer that PortAudio reports (`_buffer_size_actual`), so it follows the buffer exactly; PortAudio's latency plus one period when that can't be read

## [12.0.2] - 2026-10-25

- fixed: since 10.9.0, an 8 bit sound that is not a whole number of periods long ended with a click: the last period was filled with 0x00, the most negative value of unsigned 8 bit audio, instead of silence (0x80)
- readme: list the variables that the items write to the log file
- added: the init items log the sound card of the device as `audio_low_latency_play_soundcard` and `audio_low_latency_record_soundcard` (e.g. "MOTU M2" or "Realtek ALC1220"; on Linux from /proc/asound, on Windows and macOS the device name)

## [12.0.1] - 2026-10-21

- fixed: since 12.0.0, the play items checked the duration between the stimulus onset and the first write of the audio device; the first write follows the onset directly again, as in 11.0.1
- fixed: a start item reported a stop or wait item as missing when that item was prepared before it, e.g. a stop item after a loop with the start item; and a pause item reported a missing resume item or key when a later start item in the same sequence was prepared after the resume item
- fixed: while an item waited for a background playback or recording of the same kind to end, it held up that playback or recording with the legacy backend, which caused underruns with small buffers (e.g. 2 periods of 128 frames); it also unlocked the device just before its thread ended, so in rare cases two later items could play or record at the same time
- fixed: an error in a background playback or recording was lost when the next start item came before a wait or stop item; that start item now raises it. An error that no wait or stop item raised (e.g. it was skipped) is a warning in the log at the end
- changed: an error in a background thread while the experiment ends (e.g. the closed keyboard after an error or a user abort) is no longer stored in `audio_low_latency_<play|record>_thread_error`
- fixed: a pause/resume or stop key could be lost, most often a resume key during a pause (then the playback or recording stayed paused and a wait item waited forever; 5 of 36 test runs with the legacy backend); the items no longer flush the keyboard after each key check. As a result, other events during the playback or recording (e.g. mouse clicks, and with the psycho backend other keys) are no longer discarded: a later response item with flush disabled sees them
- fixed: a paused playback or recording with pause/resume or stop keys used a full CPU core (12.0.0 fixed this only without keys)
- changed: clearer messages: a PyAudio device that can't be opened (e.g. an unsupported number of channels) gives "Could not open audio device" instead of "16bit audio not supported"; the duration errors say that sound/infinite or a positive integer is allowed (they said "greater than 1", but 1 is accepted) and show the value; spelling fixes
- fixed: in dummy mode, the play items did not check the wave file and the duration: a missing file, a file with another bit depth, sample rate or number of channels than the init item, a period size larger than the file, and an invalid duration only failed outside dummy mode. Now the dummy mode loads the file (and preloads it into RAM) and gives the same errors; `wav_duration` is now also set in dummy mode
- fixed: a record wait item after a record start item with an infinite duration and no stop key waited forever (also with a record stop item after it); now it is an error, also in dummy mode, unless the recording was already stopped (e.g. an inline script set `audio_low_latency_record_continue` to 0). The record start item stores `audio_low_latency_record_infinite` (0/1)

## [12.0.0] - 2026-10-18

- fixed: an error in a background playback or recording (e.g. an unplugged device) is raised by the wait or stop item; before, it was only printed, the experiment continued and a later item of the same kind waited forever
- fixed: a stop, wait, pause or resume item without a running start item (e.g. a skipped start item, or a stop item after a wait item) waited forever; now it is an error
- fixed: a background playback or recording that still runs at the end of the experiment (after an error or a user abort) is stopped before the audio device is closed
- fixed: a start item after a pause item without a resume item started paused
- fixed: the stop signal of a stop item right after a start item could be lost
- changed: the stop, wait, pause and resume items no longer check every 100 ms whether the thread of the start item has started
- fixed: a paused background playback or recording without pause/resume keys used a full CPU core
- fixed: after a stop key, the play item waited for the rest of the duration of the sound before going on
- fixed: 24 bit audio with PyAlsaAudio always failed (since 11.0.0) and played or recorded wrong data before: it now uses the packed format S24_3LE, as in a wave file
- fixed: PyAudio recording used the default input device instead of the selected device
- fixed: the init items check the hardware parameters of the selected ALSA device (`DEV=n`); before, they always read those of device 0
- fixed: init items without PortAudio devices or without the PortAudio library could not be loaded; a module without devices is no longer listed
- fixed: clear errors for a module or device that is not available (e.g. an experiment made on another computer), a device that can't be opened, an invalid dummy mode, and a bit depth other than 8, 16, 24 or 32; sample rate, channels, period size and periods must be positive
- fixed: failing to close the audio device is a warning in the log
- fixed: the description of the record pause item said that it waits until the recording has finished
- fixed: spaces around keys in the pause/resume and stop lists (`a; b`) made those keys never match; a list without keys (`;`) is now an error instead of a crash
- fixed: an invalid preload/cache setting played or recorded nothing without an error
- fixed: an empty recording filename saved the recording next to the log folder (`data_1.wav`); now an error
- fixed: a stop, wait, pause or resume item without any start item gave "An unexpected error occurred"
- fixed: PyAudio recording failed with "Input overflowed" when the stream had not been read for a while (e.g. between trials)
- fixed: SoundDevice recording failed when a period was not a multiple of 8 bytes (e.g. 8 bit mono)
- fixed: with the psycho backend, the key list of the pause/resume and stop keys grew with every key check
- removed: the numpy dependency (no longer used)
- added: a warning in the log after ALSA buffer underruns (periods of the sound not played) and overruns (parts of the recording missing); before, they were silent
- changed: the code shared by the items is in base modules next to the item folders; the items without their own GUI no longer have a GUI class (OpenSesame creates the same one) and don't import Qt
- changed: the record init item also logs `audio_low_latency_record_period_time` and `audio_low_latency_record_period_time_exact`, as the play init item does
- changed: the play start item logs `wait_to_finish` as 0 after a stop, as the play item does
- changed: the record pause and resume items set `audio_low_latency_record_execute_pause` to 1 and 0 (was True and False), and the record stop and wait items set `audio_low_latency_record_stop`/`_wait` to True (was 1), as the play items do
- changed: all "item is missing" messages name the item in backticks
- removed: the ossaudiodev code (it was not enabled, and Python 3.13 no longer has ossaudiodev) and `experiment.oss4_module_name`
- changed: the version in the items is read from the installed package (`unknown` when running from a source folder that is not installed)
- added: pause/resume and stop keys of the background items work under Windows: they read the key state with `GetAsyncKeyState()`, because the OpenSesame keyboard can't be read in a thread there (11.0.0 disabled these keys). Keys: a-z, 0-9, f1-f12 and a few named keys; a press is also seen when the experiment window doesn't have the focus
- changed: with a fixed duration, playback including pauses no longer exceeds the duration: a period that would end after the duration is not played (the playback ends at most one period early); a pause that lasts until the duration stops the playback without resuming it (before, about one buffer of sound played after the pause); audio queued before a late resume is cut at the duration; and the play item no longer waits afterwards for the pause time (before, it ended at duration + pause). A sound shorter than the duration still waits until the duration, pauses included. A duration shorter than one period is an error
- changed: with *Do not overwrite existing files*, a suffix is only added when the file exists, and it is added to the name as entered: `subject_1` becomes `subject_1_1.wav` when `subject_1.wav` exists. Before, a recording `rec` was always saved as `rec_1.wav`, and `subject_1` as `subject_2.wav`, the name of the next subject

## [11.0.1] - 2026-10-12

- added bg sleep method for sleep outside the main thread
- set continue variable to 1 at every start

## [11.0.0] - 2026-10-09

- bg items are now fixed under Windows. Stop, pause and resume keys are disabled under Windows when set and give a warning
- remove wait correction, interferes with the stop key
- added bit depth check

## [10.9.1] - 2025-09-28

- more precise placement of lock
- bg item: always join the thread

## [10.9.0] - 2025-09-10

- fixed early break off of audio playback in pyalsaaudio
- replaced the incorrect pcm.drop() with pcm.drain() for pyalsaaudio
- added padding to fill incomplete periods with silence (other backends)
- removed last excessive write attempt of empty data

## [10.8.0] - 2025-09-05

- convert string handling to f-strings

## [10.7.0] - 2025-07-17

- license cleanup
- improved resetting and closing audio device

## [10.6.2] - 2024-05-31

- also record items: correct accidental removal of item onset
    
## [10.6.1] - 2024-05-30

- correct accidental removal of item onset
    
## [10.6.0] - 2024-04-16

- duration check during pause in recording items
    
## [10.5.0] - 2024-04-14

- additional fix for offset correction for the stop function
- added logging of stop and pause/resume keypresses and timestamps
    
## [10.4.0] - 2024-04-13

- fixed offset correction for the stop function
- fixed reporting of duration of the recording
    
## [10.3.0] - 2023-12-04

- fixed item dependency checks when running an experiment
- small bug fixes
    
## [10.2.0] - 2023-11-12

- preload bugfixes
- playback bugfixes
- added buffer control
- increased and improved verbosity
- debug tools added
    
## [10.0.2] - 2023-08-30

- fixed dependencies
- save recordings in log file folder
    
## [10.0.0] - 2023-08-15

- new style api OpenSesame 4.0
- lots of small fixes and code cleanup
    
## [9.3.0] - 2023-08-13

Final release for OpenSesame 3 API

- small bugfixes
    
## [v9.2.0] - 2023-04-18

- bug fixes
    
## [8.9.0] - 2022-11-25

- new plugin code style
- debian packaging fixed
    
## [8.7.0] - 2022-10-21

- implemented undocumented info method for checking parameters
    
## [8.6.0] - 2022-10-14

Changes:

- Removed deprecated methods from pyalsaaudio and use linux cli to check parameters
- Small corrections
    
## [8.5.0] - 2022-07-07

New features:

-  audio recordings are saved in the experiment folder by default (thanks to Flavier Sebastien)
-  option added to prevent overwriting recordings, suffix is added when needed (thanks to Flavier Sebastien)
-  wav extension is added automatically (thanks to Flavier Sebastien)
-  audio recording is not cached by default (to prevent losing the entire recording when crashing)
    
## [8.4.0] - 2022-06-06

Bugfixes:

- corrected period size for play item when using cache
- merged play_file and play_data into play
    
## [8.3.0] - 2022-06-04

Bugfixes:

- fix for numpy data conversion for sounddevice by Flavier Sebastien
    
## [8.2.0] - 2022-06-02

Bugfixes:

- Fixed PyAudio
- Fixed Sounddevice
    
## [v8.0.2] - 2022-05-24

Bug fixes:

- fixed new parameters not Initializing
- increased verbosity

## v8.0.0 - 2022-05-20

- moved several checks to prepare phase
- fixed wav duration bug
- implemented delay for stopping the audio recording 

[Unreleased]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.2.9...HEAD
[14.2.9]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.2.8...14.2.9
[14.2.8]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.2.7...14.2.8
[14.2.7]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.2.6...14.2.7
[14.2.6]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.2.5...14.2.6
[14.2.5]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.2.4...14.2.5
[14.2.4]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.2.2...14.2.4
[14.2.2]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.2.1...14.2.2
[14.2.1]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.2.0...14.2.1
[14.2.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.1.0...14.2.0
[14.1.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/14.0.0...14.1.0
[14.0.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/13.1.4...14.0.0
[13.1.4]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/13.1.3...13.1.4
[13.1.3]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/13.1.2...13.1.3
[13.1.2]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/13.1.1...13.1.2
[13.1.1]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/13.1.0...13.1.1
[13.1.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/13.0.0...13.1.0
[13.0.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/12.0.2...13.0.0
[12.0.2]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/12.0.1...12.0.2
[12.0.1]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/12.0.0...12.0.1
[12.0.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/11.0.1...12.0.0
[11.0.1]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/11.0.0...11.0.1
[11.0.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.9.1...11.0.0
[10.9.1]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.9.0...10.9.1
[10.9.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.8.0...10.9.0
[10.8.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.7.0...10.8.0
[10.7.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.6.2...10.7.0
[10.6.2]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.6.1...10.6.2
[10.6.1]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.6.0...10.6.1
[10.6.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.5.0...10.6.0
[10.5.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.4.0...10.5.0
[10.4.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.3.0...10.4.0
[10.3.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.2.0...10.3.0
[10.2.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.0.2...10.2.0
[10.0.2]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/10.0.0...10.0.2
[10.0.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/9.3.0...10.0.0
[9.3.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/v9.2.0...9.3.0
[v9.2.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/8.9.0...v9.2.0
[8.9.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/8.7.0...8.9.0
[8.7.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/8.6.0...8.7.0
[8.6.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/8.5.0...8.6.0
[8.5.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/8.4.0...8.5.0
[8.4.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/8.3.0...8.4.0
[8.3.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/8.2.0...8.3.0
[8.2.0]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/v8.0.2...8.2.0
[v8.0.2]: https://github.com/dev-jam/opensesame-plugin-audio_low_latency/compare/v8.0.0...v8.0.2
