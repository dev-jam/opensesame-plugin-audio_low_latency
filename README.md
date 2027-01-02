OpenSesame Plugin: Audio Low Latency
==========

> **Legacy: use [opensesame-plugin-audio_direct](https://github.com/dev-jam/opensesame-plugin-audio_direct) for new experiments.**
>
> This plugin gets fixes for serious bugs until 31 December 2027, and no new features. Existing experiments keep working. Finish a running study with this plugin: the items and the variables in the log file have other names in audio_direct. Both plugins can be installed side by side. See "Moving to audio_direct" below.

*An OpenSesame plugin for playing and recording audio files with low, predictable latency.*  

Copyright (C) 2017-2026 Bob Rosbag and contributors


## About

The main goal of this plugin is to play and record audio with minimal and predictable latencies, for a high accuracy and precision. The init items offer two modules:

- **PyAlsaAudio** uses the Linux ALSA audio system directly; it gave the best results within Python (Linux only).
- **SoundDevice (PortAudio)** is cross-platform: Linux and Windows (macOS not tested).

This plugin consists of playback and recording items as well as foreground and background (multi-threaded) items.
Both playback and recording have their own *init* item. These should be placed at the beginning of an experiment.


Difference between foreground and background:

- **Foreground** items play/record until the file ends or the set duration has passed. 
- **Background** items consist of a 'bg_start', 'bg_wait' and 'bg_stop' item (and 'bg_pause' and 'bg_resume'). These are fully multi-threaded. After the start of the playback/recording, the item will immediately advance to the next item. When it reaches the 'bg_stop' or 'bg_wait' item, it will stop the audio or wait until the file ends or duration has passed.


Seven items for playback:

- **audio_low_latency_play_init** initialization of the playback audio device, this should be placed at the beginning of an experiment.

Foreground:
- **audio_low_latency_play_fg** starts the playback of audio, it will play the entire audio file or will stop after the set duration has passed before continuing to the next item in the experiment.

Background:
- **audio_low_latency_play_bg_start** starts the playback of audio, it will directly advance to the next item in the experiment.
- **audio_low_latency_play_bg_wait** waits until the thread from audio_low_latency_play_bg_start is finished (end of audio or surpassing the duration) before advancing to the next item in the experiment.
- **audio_low_latency_play_bg_stop** sends a stop signal to the audio_low_latency_play_bg_start thread to stop immediately and checks if the thread has finished.
- **audio_low_latency_play_bg_pause** pauses the background playback of audio.
- **audio_low_latency_play_bg_resume** resumes the background playback of audio.


Seven items for recording:

- **audio_low_latency_record_init** initialization of the recording audio device, this should be placed at the beginning of an experiment.

Foreground:
- **audio_low_latency_record_fg** starts the recording of audio, it will record for the set duration before continuing to the next item in the experiment.

Background:
- **audio_low_latency_record_bg_start** starts the recording of audio, it will directly advance to the next item in the experiment.
- **audio_low_latency_record_bg_wait** waits until the thread from audio_low_latency_record_bg_start is finished (surpassing the duration) before advancing to the next item in the experiment.
- **audio_low_latency_record_bg_stop** sends a stop signal to the audio_low_latency_record_bg_start thread to stop immediately and checks if the thread has finished.
- **audio_low_latency_record_bg_pause** pauses the background recording of audio.
- **audio_low_latency_record_bg_resume** resumes the background recording of audio.

**Delay** (*Delay* of the play items, *Start delay* of the record items): the playback or recording starts this many ms after the onset of the item. In the background this is what the delay is for: the next items run during the delay, so the sound can start after a visual stimulus while the experiment goes on. For example, a picture at 0 ms, a tone at 150 ms, and the response collected from the picture on: a sketchpad with duration 0, audio_low_latency_play_bg_start with a delay of 150, a keyboard_response, then audio_low_latency_play_bg_wait. The delay counts from the start of the audio item, so put that item after the sketchpad: before it, the sound comes too early by the time that the sketchpad needs to appear (up to one refresh of the display, 16.7 ms at 60 Hz). With an advanced_delay before the start item instead, the keyboard_response would only start at 150 ms. In the foreground the delay does the same as an advanced_delay before the item. *Stop delay* of the record items keeps recording this many ms after the stop (a stop key or the duration), e.g. for the end of a spoken response.

**Keys in the background.** A background item reads only its own keys (stop, pause/resume), and leaves every key press for the other items: a keyboard_response that runs at the same time gets all responses, also the stop key when that is one of its allowed responses. Exception: with the backend psycho on Linux such a shared key goes to one of the two.

Under Windows a background item reads its keys directly from the key state (the keyboard of the backend can't be read from a thread there), so the stop and pause/resume keys are limited to a-z, 0-9 (also on the numeric keypad with Num Lock on), f1-f12, space, return, tab, backspace, left, up, right, down, insert, delete, home, end, pageup and pagedown. Another key (e.g. a punctuation mark) gives an error when the item is prepared. Linux has no such limit.

**Timing of the background items.** A background playback or recording runs in a thread of the experiment, which needs Python's lock (the GIL) to write or read each period and to take its timestamps; while the main thread of the experiment holds it, the next period comes late (a buffer underrun or overrun when that is later than the buffer allows), the delay ends late and the timestamps are late. So while a background playback or recording runs (from its bg_start item to its bg_wait or bg_stop item, or the end of the experiment), the plugin sets Python's switch interval to 0.1 ms (`sys.setswitchinterval()`, 5 ms by default), and with the legacy backend it replaces `clock.sleep()` by one with the same timing that doesn't hold the GIL in its busy wait (pygame's does: the whole duration below 24 ms). With garbage collection disabled (OpenSesame's default) every sequence collects garbage at its end, which holds the GIL for about 20 ms; while a background item runs, that collection only collects the youngest objects (about 1 ms), and the next sequence after the last background item collects fully again. The bg_wait or bg_stop item restores both, unless another background item that uses the same protection still runs (a background playback and recording at the same time, or opensesame-plugin-radboudbox 7.1.2 or later): the last one that ends restores them. The init items warn when the experiment has a background item of radboudbox 7.1.0, 7.1.1 or 7.1.2, which don't share (all of) it. The bg_start item goes on to the next item when its thread has written the first period of the sound (record: when it is about to read the first period; with a delay: when the delay starts). Measured on a test computer without a sound card (PyAlsaAudio on a paced fake device, periods of 256 frames x 2 at 44.1 kHz, sketchpads of 20 ms during the sound), there were no underruns or overruns, where there were about 13 per 300 ms before; a delay of 50 ms ended after 50.4 ms (before: 60-70 ms), and time_stimulus_offset_[item_name] was late by a median of 0.5 ms, at most about 5 ms (before: up to 20 ms). Code that still holds the GIL for long, e.g. an inline script calling `pygame.time.delay()` itself, still delays the thread. The keys (stop, pause/resume) of a background item are checked once per period, so their timestamps are up to one period late.

**Stopping a playback** (a stop key, or audio_low_latency_play_bg_stop): the periods that are still queued (up to one buffer) are played, so the sound ends without a click, up to one buffer after the stop (e.g. 93 ms with 4 periods of 1024 frames at 44.1 kHz); a smaller buffer ends it sooner. With PyAlsaAudio the keys are also checked while the last periods of a sound play.

**Renamed items (14.0.0).** The foreground items were audio_low_latency_play and audio_low_latency_record, and the background items had no "bg_" (e.g. audio_low_latency_play_start is now audio_low_latency_play_bg_start). Experiments made with an older version open and run as they are, and OpenSesame saves them with the new item types; the names of the items, and so the variables in the log file, stay the same. An experiment saved with 14.0.0 or later needs 14.0.0 or later: an older version doesn't know the new item types (OpenSesame 4.1 then runs the experiment without these items, after a warning that a plugin is missing).


Linux (PyAlsaAudio): "hw:" devices use the sound card directly, so the card must support the bit depth, sample rate and number of channels; "plughw:" devices let ALSA convert what the card doesn't support.

A record item can't be used twice as a linked copy (e.g. twice in one sequence): each use needs its own recording, so use a second record item (a copy, not a linked copy) with its own name. A record item in a loop is fine.

Recordings are saved as [Audio Filename].wav in the folder of the log file; a filename with a folder (e.g. recordings/subject_1) saves into that folder below the log folder and creates it when needed, and a full path is used as it is.

The filename is read when OpenSesame prepares the record item: for all items of a sequence before the first one runs. Variables of a loop and the subject number are fine, but a variable that an earlier item in the same sequence sets while it runs (e.g. the response of that trial) still has its old value, so the recording would get the response of the previous trial in its name; the debug window then shows a warning. Put the record item in a loop of its own (1 repeat) after that item: a loop prepares its item only when it runs.

Linux (SoundDevice): devices of PortAudio's OSS host API (/dev/dsp, the OSS emulation of the kernel) are not listed: they bypass ALSA, so the sound card and the actual sizes can't be found; use PyAlsaAudio, or the ALSA devices of SoundDevice. An experiment with such a device gives an error.

PyAudio is no longer supported (after 12.0.2): an experiment with module "PyAudio (PortAudio)" gives an error; choose "SoundDevice (PortAudio)", which lists the same devices (the latency may differ).

Variables in the log file ([kind] is play or record):

- Init items: audio_low_latency_[kind]_module, _device_name, _period_size, _period_time, _period_time_exact, _periods, _buffer_size (the period size times the number of periods), _buffer_time (with SoundDevice, PortAudio is asked for a buffer of that size and rounds it: see _buffer_size_actual), _bitdepth, _samplewidth, _samplerate and _channels; and audio_low_latency_[kind]_soundcard, _period_size_actual and _buffer_size_actual (see below); with SoundDevice also audio_low_latency_[kind]_portaudio_latency: the latency in ms that PortAudio reports for the stream, and audio_low_latency_[kind]_host_api: the host API of the device, e.g. "Windows WASAPI" (on all systems, "dummy mode" in dummy mode); with SoundDevice also audio_low_latency_[kind]_wasapi_exclusive (yes when WASAPI exclusive mode is used, else no).
- The fg and bg_start items: the timestamps time_stimulus_onset_[item_name] and time_stimulus_offset_[item_name] (no offset in dummy mode). For a bg_start item they are NA until the playback or recording has started or ended. The offset of a playback is when the last period has been played. PyAlsaAudio waits for that itself; SoundDevice can't, so there it is calculated from the onset and the length of the sound; after a stop, SoundDevice doesn't wait: the item ends at once, and the sound up to one buffer later.
- Buffer underruns and overruns: audio_low_latency_play_underruns_[item_name] (audio_low_latency_play_fg and _play_bg_start items) and audio_low_latency_record_overruns_[item_name] (audio_low_latency_record_fg and _record_bg_start items): the number of underruns (periods of the sound that were not played) or overruns (parts of the recording that are missing) during that item, set when the playback or recording ends (bg_start items: before the bg_wait or bg_stop item ends). With PyAlsaAudio a number, also for a recording with SoundDevice in WASAPI exclusive mode (the number of times that its buffer was full); else with SoundDevice "unknown": PortAudio doesn't report them for WASAPI, and with ALSA it reports them one write late, also those of the pause between two sounds, so they can't be counted per item. "dummy mode" in dummy mode. A warning in the debug window still reports them too.
- Keys: audio_low_latency_[kind]_key_presses and audio_low_latency_[kind]_key_timestamps (fg items), audio_low_latency_[kind]_start_key_presses and audio_low_latency_[kind]_start_key_timestamps (bg_start items; these names come from the item names before 14.0.0), separated by ';'.
- The audio_low_latency_play_fg and _play_bg_start items: wav_duration and wait_to_finish (in ms; wait_to_finish not in dummy mode).

The host API, WASAPI and PortAudio variables exist only with SoundDevice: a text that shows them (e.g. in a feedback item) stops with an error when the experiment uses PyAlsaAudio. To show a default instead, write e.g. {var.get('audio_low_latency_play_host_api', 'n/a')}.

The sound card (audio_low_latency_[kind]_soundcard) is found as follows:

- Linux (PyAlsaAudio, and the "(hw:X,Y)" devices of SoundDevice): the codec of an onboard (HD Audio) device, e.g. "Realtek ALC1220", else the name of the card, e.g. "MOTU M2", from /proc/asound. Devices that are not on a sound card, such as "default" with a sound server, "pipewire" or "null", give "unknown".
- Windows and macOS (SoundDevice): the device name, e.g. "Speakers (Realtek(R) Audio)".
- In dummy mode: "dummy mode".

The period size and buffer size that are actually used, in frames (audio_low_latency_[kind]_period_size_actual and _buffer_size_actual):

- Linux (PyAlsaAudio devices on a sound card, also through a plug or dmix device such as "default:CARD=X", and the "(hw:X,Y)" devices of SoundDevice): the hardware parameters of the sound card, from /proc/asound. With PyAlsaAudio, a period size or number of periods other than the chosen one is an error; with SoundDevice, a period size other than the chosen one is a warning in the debug window, and the buffer size is not checked (PortAudio is asked for a buffer of the chosen number of periods and may round it). Other devices, such as "default" with a sound server, "pipewire" or "null", give "unknown".
- Windows, SoundDevice with a WASAPI device: the buffer size of WASAPI (from PortAudio); the period size is "unknown". Other host APIs (MME, ASIO) give "unknown" for both: PortAudio doesn't report them.
- macOS: "unknown".
- In dummy mode: "dummy mode".

Windows (SoundDevice, through PortAudio):

- Host API: Windows lists most devices once per host API (MME, Windows WASAPI, ...), often with the same name. The init item lists the devices of the chosen host API, so it is always clear which one a device uses. PyAlsaAudio uses ALSA directly: its host API is "ALSA" and can't be changed. Experiments made with 13.1.0 or earlier have the host API "all" (or none), which uses the first device with the chosen name (MME on Windows): they still run with the same device, and opening the init item in the GUI replaces "all" by the host API of that device. MME and WASAPI in shared mode play and record through the Windows mixer: Windows may convert the bit depth and the sample rate, and the latency is higher (MME the highest). WASAPI in shared mode only accepts the sample rate set in the Windows sound settings. With WASAPI, 1 channel only works when the device itself has 1 channel (PortAudio can't convert it the way the items play and record); otherwise the init item gives an error: choose 2 channels, with sound files of 2 channels, or MME. The host API choice also works on Linux and macOS.
- WASAPI exclusive mode (SoundDevice): the device is used by the experiment alone, without the Windows mixer, so the sample rate and the buffer reach the sound card; the device must support the sample rate, or it can't be opened. When the device doesn't support the bit depth, PortAudio converts it to one that the device does support; a lower one (e.g. 16 instead of 24 bit) gives a warning in the debug window. Other programs can't play sound on that device during the experiment. It can only be switched on with host API "Windows WASAPI"; with another host API it is not used. In exclusive mode the sound card plays its buffer again as long as no new data comes in (between sounds the items write nothing), which sounds as ringing after a sound that doesn't end in silence: the play items therefore write one buffer of silence after each sound and when they pause, so they end about one buffer (e.g. 43 ms) later, when the sound has been played. A recording in exclusive mode is read in packets of the sound card (e.g. 14 ms), so its duration is rounded to those instead of to whole periods. Such a recording can miss a part when Windows wakes the experiment too late: the buffer of the sound card is small there, also when you choose more periods (measured with opensesame-plugin-audio_direct, which reads the same way, Realtek, 48 kHz: 21 ms with 4 periods of 1024 frames, 43 ms with 8). It happened once in 10 recordings of 1.5 s (8 ms missing). These moments are counted as overruns (see audio_low_latency_record_overruns_[item_name] above) and give a warning. With 12 or more periods of 1024 frames a part was missing at every read, so use at most 8. For a recording that must be complete, use shared mode or MME, which have a larger buffer; the latency is then longer.
- ASIO: the plugin makes SoundDevice load its PortAudio library with ASIO (it sets the environment variable SD_ENABLE_ASIO before SoundDevice is imported), so ASIO devices are listed. This doesn't work when SoundDevice was imported before the plugin (e.g. by an inline script) or uses another PortAudio library (e.g. from conda). PortAudio loads every installed ASIO driver when SoundDevice is imported, also when an ASIO device isn't used. The ASIO buffer size is set in the driver's control panel; PortAudio doesn't report the buffer it uses, so the actual sizes are "unknown".
- DirectSound and WDM-KS devices are not listed: the items play and record with blocking reads and writes, which PortAudio does not support for them (with DirectSound nothing was played or recorded, without an error; WDM-KS devices could not be opened). An experiment with such a device gives an error.



## Moving to audio_direct

opensesame-plugin-audio_direct does the same with fewer items. It doesn't convert an experiment: replace the items yourself, and use only one of the two plugins in an experiment (an "hw:" device can be opened only once).

| audio_low_latency | audio_direct |
|---|---|
| audio_low_latency_play_init | audio_direct_play_init, with the same settings |
| audio_low_latency_play_fg | audio_direct_play |
| audio_low_latency_play_bg_start | audio_direct_play with *Run in the background* |
| audio_low_latency_play_bg_wait, _bg_stop, _bg_pause, _bg_resume | audio_direct_play_control with the action wait, stop, pause or resume |
| *Delay* of a play item, *Start delay* of a record item | no such setting: the time comes from the item before it, e.g. the duration of a sketchpad (see its README) |
| time_stimulus_onset_[item_name] | time_[item_name] |
| time_stimulus_offset_[item_name] | time_end_[item_name] |

The record items change in the same way (audio_direct_record_init, audio_direct_record, audio_direct_record_control). The other variables in the log file start with audio_direct_ instead of audio_low_latency_; see the README of audio_direct for their names.

Measure the timing of the new experiment with your own equipment before you use it.


## Installation

Install the plugin with pip, in the Python environment of OpenSesame:

    pip install opensesame-plugin-audio_low_latency


## License

This plugin is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version (GPL-3.0-or-later).

The full license text is in the file `COPYING`, and is also available at <https://www.gnu.org/licenses/gpl-3.0.html>.

This plugin contains works of others. Icons are derivatives of the Faience icon theme, Faenza icon theme and Papirus icon theme.


## Documentation

Installation instructions and documentation on OpenSesame are available on the documentation website:

- <https://osdoc.cogsci.nl/>
