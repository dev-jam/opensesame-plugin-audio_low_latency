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

Key presses for the background items, except under Windows (win_keyboard.py).

get_key() of the OpenSesame keyboard isn't made for a second thread. With
the legacy backend it takes every key press from the event queue of pygame,
and throws away those that aren't in its key list: a thread took the
responses of a keyboard_response that ran at the same time, and the
keyboard_response took the stop key of the thread. With each backend it
also pauses the experiment at Escape, which only the main thread can do.

Here a background item only gets to see its own keys, and the experiment
itself gets all keys that it would get without the background item: a stop
key too (as under Windows), and Escape.
"""

__author__ = "Bob Rosbag"
__license__ = "GPL-3.0-or-later"

import collections
import threading

LEGACY_KEYBOARD_MODULE = 'openexp._keyboard.legacy'
PSYCHO_KEYBOARD_MODULE = 'openexp._keyboard.psycho'
# Attribute of the key events that all readers have seen
SEEN = 'audio_low_latency_seen'

# Shared by the threads of a playback and a recording
_lock = threading.RLock()
_readers = []
# pygame.event.get() before _shared_get() replaced it, and whether it did
_original_get = None
_installed = False


def _pass_on(events):
    """Gives the new key presses in events to the background items."""
    import pygame
    for event in events:
        if event.type == pygame.KEYDOWN and not hasattr(event, SEEN):
            setattr(event, SEEN, True)
            for reader in _readers:
                reader.add(event)


def _shared_get(*args, **kwargs):
    """Replaces pygame.event.get() while a background item checks keys."""
    with _lock:
        events = _original_get(*args, **kwargs)
        _pass_on(events)
    return events


class LegacyKeyboard:
    """Reads keys from the event queue of pygame (backends legacy and
    xpyriment), and leaves them in the queue.

    pygame can't look at events without taking them from the queue. The
    thread puts them back at once; the lock keeps the main thread from
    seeing the queue without them (e.g. a flush would miss them). What the
    main thread takes itself also goes to the thread.
    """

    def __init__(self, clock, keys, kb):
        self.clock = clock
        self.keys = keys
        # Only for key_name()
        self.kb = kb
        self._pressed = collections.deque()

    def start(self):
        global _original_get, _installed
        import pygame
        with _lock:
            self._pressed.clear()
            if not _installed:
                _original_get = pygame.event.get
                pygame.event.get = _shared_get
                _installed = True
            if self not in _readers:
                _readers.append(self)

    def stop(self):
        global _installed
        import pygame
        with _lock:
            if self in _readers:
                _readers.remove(self)
            # When something else replaced it meanwhile (an inline script,
            # the same in another plugin), that may still call _shared_get():
            # leave both, without readers it does nothing
            if not _readers and pygame.event.get is _shared_get:
                pygame.event.get = _original_get
                _installed = False

    def add(self, event):
        from openexp._keyboard.legacy import invalid_unicode
        # As get_key() of the legacy keyboard
        key = getattr(event, 'unicode', '')
        if key in invalid_unicode:
            key = self.kb.key_name(event.key)
        if key in self.keys:
            self._pressed.append((key, self.clock.time()))

    def get_key(self):
        """Returns (key, time) of the next key press, or (None, time)."""
        import pygame
        # When the main thread is reading the queue it passes on the keys
        if _lock.acquire(blocking=False):
            try:
                events = _original_get(pygame.KEYDOWN)
                _pass_on(events)
                for event in events:
                    pygame.event.post(event)
            finally:
                _lock.release()
        if self._pressed:
            return self._pressed.popleft()
        return None, self.clock.time()


class PsychoKeyboard:
    """Reads keys from the key buffer of PsychoPy, which keeps the keys that
    are not asked for. A key that the main thread asks for at the same time
    (e.g. a keyboard_response without allowed responses) goes to one of them.
    """

    def __init__(self, clock, keys):
        self.clock = clock
        self.keys = keys
        self._pressed = collections.deque()

    def start(self):
        self._pressed.clear()

    def stop(self):
        pass

    def get_key(self):
        """Returns (key, time) of the next key press, or (None, time)."""
        from psychopy import event
        time = self.clock.time()
        self._pressed.extend((key, time) for key in event.getKeys(self.keys))
        if self._pressed:
            return self._pressed.popleft()
        return None, time


def background_keyboard(clock, keys, kb):
    """Returns the key reader for the backend of kb, None for an unknown
    backend.
    """
    module = type(kb).__module__
    if module == LEGACY_KEYBOARD_MODULE:
        return LegacyKeyboard(clock, keys, kb)
    if module == PSYCHO_KEYBOARD_MODULE:
        return PsychoKeyboard(clock, keys)
    return None
