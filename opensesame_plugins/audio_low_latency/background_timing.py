"""
This file is part of opensesame-plugin-audio_low_latency.

Copyright (C) 2026 Bob Rosbag <mail@bobrosbag.nl>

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

Timing protection for background threads, shared with other plugins
(opensesame-plugin-audio_low_latency 14.2.0 and later and
opensesame-plugin-radboudbox 7.1.2 and later have a copy of this module;
the garbage collection part since 14.2.1 and 7.1.3).

A thread in the experiment process needs the GIL to start, to read or
write its device and to take a timestamp. The main thread keeps the GIL
for up to the switch interval (5 ms by default) while it runs Python code,
and on the legacy backend clock.sleep() (pygame.time.delay()) keeps it for
the whole sleep below 24 ms and for its last 2-13 ms above it. While a
background thread runs, start_background_timing() lowers the switch
interval and replaces the legacy clock.sleep() by legacy_sleep(), which
does the same but busy-waits in Python; end_background_timing() undoes it.
OpenSesame also collects garbage at the end of each sequence run when
garbage collection is disabled (the default): a full gc.collect() holds
the GIL for about 20 ms (measured 22 ms median, 37 ms max, OpenSesame
4.1.24). While a background thread runs it collects only the youngest
generation (at most about 1 ms); the next sequence after the last holder
ends collects fully again.

Several plugins can have a background thread at the same time (e.g. a
background playback and a button collection), so the protection is
shared: each plugin is a holder with its own name, and only the last
holder that ends restores the switch interval and the clock. The protocol
is in the shared state on the experiment, which every plugin that uses it
must keep the same (each such plugin has a copy of this module, the same
below the licence header: change them together):

- background_timing_holders: set of holder names (str) that need the
  protection now.
- background_timing_saved_switch_interval: the switch interval from before
  the first holder started (float), None when no holder is active.
- background_timing_sleep: the function that was set as the legacy
  clock's sleep (an instance attribute), None when nothing was set (other
  backend, or something else had replaced sleep).
- background_timing_gc: the YoungGenerationGC that is set as the gc
  module of libopensesame.sequence (it collects generation 0 only), None
  when none is set. It is recognized by its class name, so that any copy
  of this module restores one that another copy set.

All functions are called from the main thread.
"""

__author__ = "Bob Rosbag"
__license__ = "GPL-3.0-or-later"

import gc
import sys

# Switch interval (s) while a background thread runs
BACKGROUND_SWITCH_INTERVAL = 0.0001
# pygame's WORST_CLOCK_ACCURACY (ms, src_c/time.c), see legacy_sleep()
WORST_CLOCK_ACCURACY = 12
LEGACY_CLOCK_MODULE = 'openexp._clock.legacy'
# OpenSesame's sequence, which calls gc.collect() at the end of its run
SEQUENCE_MODULE = 'libopensesame.sequence'


def _is_gc(module):
    """True for the gc module and for a YoungGenerationGC of any copy of
    this module (not for something else that replaced it).
    """
    return module is gc or type(module).__name__ == 'YoungGenerationGC'


class YoungGenerationGC:
    """Stands in for the gc module of libopensesame.sequence while a
    background thread runs: collect() collects generation 0 only.
    """

    def __getattr__(self, name):
        return getattr(gc, name)

    def collect(self, generation=2):
        return gc.collect(0)


def legacy_sleep(ms):
    """clock.sleep() of the legacy backend while a background thread runs.
    The same as pygame.time.delay() (pygame 2.6.1 accurate_delay()):
    SDL_Delay() for most of a sleep of 24 ms or more (pygame.time.wait(),
    which releases the GIL), then a busy wait until the end. But the busy
    wait is in Python, so that a background thread can take the GIL after
    the switch interval.
    """
    import pygame
    ticks = int(ms)
    if ticks <= 0:
        return
    if not pygame.get_init():
        # get_ticks() is 0 without SDL's timer
        pygame.time.delay(ticks)
        return
    get_ticks = pygame.time.get_ticks
    start = get_ticks()
    if ticks >= WORST_CLOCK_ACCURACY:
        delay = (ticks - 2) - (ticks % WORST_CLOCK_ACCURACY)
        if delay >= WORST_CLOCK_ACCURACY:
            pygame.time.wait(delay)
    while get_ticks() - start < ticks:
        pass


def start_background_timing(experiment, holder):
    """Starts the protection for holder (e.g. 'audio_low_latency_play');
    starting it again for an active holder changes nothing.
    """
    holders = getattr(experiment, 'background_timing_holders', None)
    if holders is None:
        holders = experiment.background_timing_holders = set()
    if not holders:
        experiment.background_timing_saved_switch_interval = \
            sys.getswitchinterval()
        experiment.background_timing_sleep = None
        clock = experiment._clock
        # Only the legacy clock itself, not a sleep() that something else set
        if type(clock).__module__ == LEGACY_CLOCK_MODULE and \
                'sleep' not in vars(clock):
            clock.sleep = legacy_sleep
            experiment.background_timing_sleep = legacy_sleep
    holders.add(holder)
    sys.setswitchinterval(BACKGROUND_SWITCH_INTERVAL)
    # Also when another holder came first: radboudbox 7.1.2 doesn't set it
    sequence = sys.modules.get(SEQUENCE_MODULE)
    if sequence is not None and _is_gc(getattr(sequence, 'gc', None)):
        if not isinstance(sequence.gc, YoungGenerationGC):
            sequence.gc = YoungGenerationGC()
        experiment.background_timing_gc = sequence.gc


def end_background_timing(experiment, holder):
    """Ends the protection for holder; the last holder restores the switch
    interval, the clock and the garbage collection. Ending an inactive
    holder while no holder is active restores only what is still set
    (e.g. the garbage collection after radboudbox 7.1.2 ended last).
    """
    holders = getattr(experiment, 'background_timing_holders', None)
    if holders:
        holders.discard(holder)
        if holders:
            return
    sleep = getattr(experiment, 'background_timing_sleep', None)
    clock = experiment._clock
    if sleep is not None and vars(clock).get('sleep') is sleep:
        del clock.sleep
    experiment.background_timing_sleep = None
    sequence = sys.modules.get(SEQUENCE_MODULE)
    if sequence is not None and \
            type(getattr(sequence, 'gc', None)).__name__ == 'YoungGenerationGC':
        sequence.gc = gc
    experiment.background_timing_gc = None
    saved = getattr(experiment, 'background_timing_saved_switch_interval',
                    None)
    if saved is not None:
        sys.setswitchinterval(saved)
    experiment.background_timing_saved_switch_interval = None
