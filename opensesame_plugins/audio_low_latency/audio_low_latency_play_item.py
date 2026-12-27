"""
This file is part of opensesame-plugin-audio_low_latency.

Copyright (C) 2017-2026 Bob Rosbag <mail@bobrosbag.nl> and contributors

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.

SPDX-License-Identifier: GPL-3.0-or-later
"""

__author__ = "Bob Rosbag"
__license__ = "GPL-3.0-or-later"

import time
import wave

from libopensesame.exceptions import OSException
from libopensesame.oslogging import oslogger

from .audio_low_latency_item import AudioLowLatencyStreamItem, PAUSE_POLL_TIME, PYALSAAUDIO, TIMESTAMP

# Fill the last period with silence, so every write is a whole period
PADDING = True


class AudioLowLatencyPlayItem(AudioLowLatencyStreamItem):
    """Base class of the play (foreground) and play start (background)
    items.
    """

    kind = 'play'

    def reset(self):
        self.var.filename = ''
        self.var.duration = 'sound'
        self.var.delay = 0
        self.var.pause_resume = ''
        self.var.stop = ''
        self.var.ram_cache = 'yes'

    def prepare(self):
        super().prepare()
        self._check_init()
        self._init_var()
        self.filename = self.experiment.pool[self.var.filename]
        self._check_ram_cache('Preload')
        self._init_keys()
        self.delay = self._check_delay('delay', 'Delay')
        self.delay_check = self.delay > 0

        # Also in dummy mode, so that a dummy test fails like the lab would
        self._load_file()
        if self.dummy_mode == 'yes':
            if self.ram_cache == 'no':
                # Nothing is played from it
                self.wav_file.close()
            self._show_message('Dummy mode enabled, prepare phase')

    def _load_file(self):
        try:
            self._show_message('\n')
            self._show_message(f"Loading sound file: {self.filename} ...")
            self.wav_file = wave.open(self.filename, 'rb')
            self._show_message('Successfully loaded sound file...')
        except Exception as e:
            raise OSException(f"Could not load audio file\n\nMessage: {e}")

        error_msg_list = []

        if self.wav_file.getsampwidth() * 8 != self.bitdepth:
            error_msg_list.append(f"- bitdepth incorrect, file is {self.wav_file.getsampwidth()*8}bit but experiment is set to {self.bitdepth}bit\n")
        if self.wav_file.getframerate() != self.samplerate:
            error_msg_list.append(f"- samplerate incorrect, file is {self.wav_file.getframerate()}Hz but experiment is set to {self.samplerate}Hz\n")
        if self.wav_file.getnchannels() != self.channels:
            error_msg_list.append(f"- number of channels incorrect, file has {self.wav_file.getnchannels()} channel(s) but experiment is set to {self.channels} channel(s)\n")
        if self.wav_file.getnframes() < self.period_size:
            error_msg_list.append(f"- Period size is larger than total number of frames in wave file, use a period size smaller than {self.wav_file.getnframes()} frames\n")
        if error_msg_list:
            raise OSException(f"Error with audio file {self.filename}\n{''.join(error_msg_list)}")

        wav_file_nframes = self.wav_file.getnframes()
        self.wav_duration = round(float(wav_file_nframes) / float(self.wav_file.getframerate()) * 1000, 1)
        n_periods = round(wav_file_nframes / self.period_size, 2)
        self.experiment.var.wav_duration = self.wav_duration
        self._show_message(f"Audio file duration: {self.wav_duration} ms")
        self._show_message(f"Wave file contains: {wav_file_nframes} frames")
        self._show_message(f"Period size: {self.period_size} frames")
        self._show_message(f"Period size: {self.data_size} bytes")
        self._show_message(f"Period time: {self.period_time} ms")
        self._show_message(f"Number of periods to be played: {n_periods} periods")
        if self.module == PYALSAAUDIO:
            n_buffers = round(n_periods / self.periods, 2)
            self._show_message(f"Buffer consists: {self.periods} periods")
            self._show_message(f"Number of buffers to be played: {n_buffers} buffers")
        self._show_message('')

        if self.var.duration == 'sound':
            self.duration_check = False
            self.duration = self.wav_duration
        elif isinstance(self.var.duration, int) and self.var.duration >= 1:
            self.duration_check = True
            self.duration = self.var.duration
            # Only whole periods are played within the duration
            if self.duration < self.period_time_exact:
                raise OSException('Duration should be larger than period duration')
        else:
            raise OSException(
                f'Duration should be sound or a positive integer (ms), not {self.var.duration}')

        if self.ram_cache == 'yes':
            self._show_message('Loading wave file into cache...')
            self.wav_file_data = self.wav_file.readframes(wav_file_nframes)
            self._show_message('Done! Closing wave file...')
            self.wav_file.close()
        else:
            self._show_message('Reading directly from wave file, no cache')

    def run(self):
        if self.background:
            self._check_stop_wait()
            # The pause and resume items check the keys of the start item
            # that ran last, not of the one that was prepared last
            self._set('pause_resume_key', self.pause_resume)
        self.set_item_onset()
        _start_time = self.clock.time()

        if self.dummy_mode == 'no':
            self._wait_until_unlocked()
            if self.delay_check:
                time_passed = self.clock.time() - _start_time
                delay = round(self.delay - time_passed, 1)
            else:
                delay = self.delay
            self._start_keys()
            self._show_message('Initializing audio playback')
            if self.ram_cache == 'no':
                args = (self.device, self.wav_file, self.period_size, delay)
            else:
                args = (self.device, self.wav_file, self.data_size, delay, self.wav_file_data)
            if self.background:
                self._start_thread('_play', args)
            else:
                self._play(*args)
        else:
            self._set_stimulus_onset()
            self._set_xruns('dummy mode')
            self._show_message('Dummy mode enabled, NOT playing audio')

    def _check_keys_until_end(self, stream, sound_end):
        """Checks the stop and pause/resume keys while ALSA plays the
        periods that are still queued after the last write (PyAlsaAudio): a
        stop key ends the wait (as during the sound), a pause key pauses the
        stream. Returns the
        end of the queued audio (ms after the start, pauses included) and
        the time paused (ms).
        """
        pause_duration = 0
        while True:
            end = min(sound_end, self.duration) if self.duration_check else sound_end
            if self.clock.time() - self.start_time >= end:
                break
            # get_key() with a timeout busy-waits (legacy backend)
            self._check_keys(timeout=0)
            if self._flag('continue') == 0:
                self._show_message('Stopped audio playback')
                break
            if self._paused():
                pause_time = self._wait_while_paused(stream, drop_on_duration=True)
                pause_duration += pause_time
                sound_end += pause_time
                if self.dropped:
                    break
            # The Windows key reader sleeps itself
            elif self._win_keyboard is None:
                time.sleep(PAUSE_POLL_TIME)
        return sound_end, pause_duration

    def _wait_until_played(self, sound_end):
        """Waits until the periods that PortAudio still has have been played,
        as ALSA's drain does: until sound_end (ms after the onset), or until
        a stop.
        """
        while self._flag('continue') == 1:
            rest = self.start_time + sound_end - self.clock.time()
            if rest <= 0:
                break
            time.sleep(min(rest / 1000, PAUSE_POLL_TIME))

    def _play(self, stream, wav_file, chunk, delay, wav_data=None):
        period = 0
        pause_duration = 0
        underruns = 0
        # When the audio written so far ends (ms after the start)
        sound_end = 0
        frame_bytes = self.samplewidth * self.channels

        self.duration_exceeded = False
        self.dropped = False

        if self.ram_cache == 'no':
            data = wav_file.readframes(chunk)
        else:
            start = 0
            data = wav_data[start:start+chunk]
            start += chunk
        data_length = len(data)
        # The first period fits in the duration (checked in the prepare
        # phase): it is written right after the onset
        chunk_end = data_length / frame_bytes / self.samplerate * 1000
        self._show_message(f"Chunk size: {data_length} bytes")
        if self.delay_check:
            if delay >= 1:
                self._show_message(f"Delaying audio playback for {delay} ms")
                self._set_started()
                if not self._wait_delay(delay):
                    self.experiment.var.wait_to_finish = 0
                    if self.ram_cache == 'no':
                        wav_file.close()
                    return
                self._show_message('Delay done')
        self.start_time = self._set_stimulus_onset()
        self._show_message('Starting audio playback')

        if TIMESTAMP == 1:
            timestamp_list = []
            timestamp_list.append(str(self.clock.time()))
        elif TIMESTAMP == 2:
            self._show_message(self.clock.time())

        while len(data) > 0:

            result = stream.write(data)
            if period == 0:
                self._set_started()
            sound_end = chunk_end
            # PyAlsaAudio returns -EPIPE after an underrun: this period was not played
            if self.module == PYALSAAUDIO and result < 0:
                underruns += 1
            period += 1

            if TIMESTAMP == 1:
                timestamp_list.append(str(self.clock.time()))
            elif TIMESTAMP == 2:
                self._show_message(self.clock.time())

            if self.ram_cache == 'no':
                data = wav_file.readframes(chunk)
                if len(data) == 0:
                    self._show_message('Finished processing audio data')
                    break
                data_length = len(data)
            else:
                if start >= len(wav_data):
                    self._show_message('Finished processing audio data')
                    break
                data = wav_data[start:start+chunk]
                data_length = len(data)
                start += chunk

            if PADDING and data_length < self.data_size:
                self._show_message('Padding last period with silence')
                padding = self.data_size - data_length
                # 8 bit wave data is unsigned: silence is 0x80
                data = data + (b'\x80' if self.samplewidth == 1 else b'\x00') * padding

            if self._keylist:
                self._check_keys()
            if self._paused():
                pause_time = self._wait_while_paused(stream, drop_on_duration=True)
                pause_duration += pause_time
                # ALSA keeps the queued audio during a pause, PortAudio plays it
                if self.module == PYALSAAUDIO:
                    sound_end += pause_time
            # Don't write a period that would end after the duration (pauses
            # included): the playback ends at most one period early
            chunk_end = max(sound_end, self.clock.time() - self.start_time) + \
                len(data) / frame_bytes / self.samplerate * 1000
            if self.duration_check and not self.duration_exceeded and chunk_end > self.duration:
                self._show_message('Stopping audio playback, duration exceeded')
                self.duration_exceeded = True
            if self._flag('continue') == 0 or self.duration_exceeded:
                self._show_message('Stopped audio playback')
                break

        if self.module == PYALSAAUDIO and self._keylist and not self.dropped and \
                self._flag('continue') == 1 and not self.duration_exceeded:
            # ALSA still plays the queued periods (up to a buffer)
            sound_end, pause_time = self._check_keys_until_end(stream, sound_end)
            pause_duration += pause_time

        duration_processing_audio = int(round(self.clock.time() - self.start_time - pause_duration))

        if self.module == PYALSAAUDIO and not self.dropped:
            if self.duration_check and sound_end > self.duration:
                # Resumed late: cut the queued audio at the duration
                self._sleep(self.start_time + self.duration - self.clock.time())
                stream.drop()
                self._show_message('Dropped the rest of the ALSA stream at the duration')
            else:
                stream.drain()
                self._show_message('Draining ALSA stream')
        elif self.module != PYALSAAUDIO:
            self._write_silence(stream)
            self._wait_until_played(sound_end)

        self._set_stimulus_offset()

        duration_total_exact = self.clock.time() - self.start_time
        duration_playing_audio_exact = duration_total_exact - pause_duration
        duration_total = int(round(duration_total_exact))
        duration_playing_audio = int(round(duration_playing_audio_exact))
        duration_pause = int(round(pause_duration))

        if self._flag('continue') == 0 or self.duration_exceeded:
            # Stopped by a key or at the duration: nothing to wait for
            self.experiment.var.wait_to_finish = 0
        elif self.duration_check:
            # The sound ended before the duration: wait until the duration,
            # pauses included, has passed
            self.experiment.var.wait_to_finish = int(round(self.duration - duration_total_exact))
        elif self.module != PYALSAAUDIO:
            # The sound has been played (_wait_until_played())
            self.experiment.var.wait_to_finish = 0
        else:
            # Until the end of the sound
            self.experiment.var.wait_to_finish = int(round(self.duration - duration_playing_audio))
        # The background item doesn't wait: the next items run meanwhile
        if not self.background and self.experiment.var.wait_to_finish > 0:
            self._show_message(f"Waiting {self.experiment.var.wait_to_finish} ms for audio to finish")
            self._sleep(self.experiment.var.wait_to_finish)

        if self.ram_cache == 'no':
            wav_file.close()
        if underruns:
            oslogger.warning(f'{underruns} buffer underrun(s) during audio playback: '
                             f'{underruns} period(s) of the sound were not played')
        self._set_xruns(underruns if self.module == PYALSAAUDIO else 'unknown')
        self._show_message('Finished audio playback')
        self._show_message(f"Audio file duration: {self.wav_duration} ms")
        self._show_message(f"Duration total: {duration_total} ms")
        self._show_message(f"Duration pauses: {duration_pause} ms")
        self._show_message(f"Duration processing audio: {duration_processing_audio} ms")
        self._show_message(f"Duration playing audio: {duration_playing_audio} ms")
        self._show_message('')

        if self.module == PYALSAAUDIO:
            mod_period = (period - 1) % self.periods + 1
            self._show_message(f"Number of periods played: {period}")
            self._show_message(f"Finished in period: {mod_period}")

        if TIMESTAMP == 1:
            self._show_message("\n".join(timestamp_list))
