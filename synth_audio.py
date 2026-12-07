#!/usr/bin/env python3
"""Original ambient synth audio for the Astral Age Sprint video.

Pure Python standard library (wave / math / struct). No borrowed music,
no samples: layered detuned sine pads over a slow 4-chord progression,
a quiet high shimmer and a soft sub drone, with slow attack/release
envelopes and an overall fade in/out.

Chords (10 s each, 40 s total):
  Am  -  F  -  C  -  G
"""

import math
import struct
import wave

SAMPLE_RATE = 44100

# Each chord: five sine voices (root, fifth, octave, third, fifth-octave).
CHORDS = [
    [110.00, 164.81, 220.00, 261.63, 329.63],  # Am
    [87.31, 130.81, 174.61, 220.00, 261.63],   # F
    [130.81, 196.00, 261.63, 329.63, 392.00],  # C
    [98.00, 146.83, 196.00, 246.94, 293.66],   # G
]

CHORD_LEN = 10.0
SHIMMER_FREQ = 1567.98   # G6, quiet high shimmer
SHIMMER_FREQ_2 = 2093.00  # C7
SUB_FREQ = 55.00         # A1 sub drone


def _smoothstep(x):
    """0..1 smooth ramp for x in [0, 1]."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    return x * x * (3.0 - 2.0 * x)


def _chord_envelope(local_t):
    """Slow attack (2.5 s) and release (last 2.5 s) within one chord."""
    attack = _smoothstep(local_t / 2.5)
    release = 1.0 - _smoothstep((local_t - (CHORD_LEN - 2.5)) / 2.5)
    return attack * release


def generate_samples(duration):
    """Return a list of float samples in [-1, 1], mono."""
    total = int(round(duration * SAMPLE_RATE))
    out = [0.0] * total
    two_pi = 2.0 * math.pi
    for n in range(total):
        t = n / SAMPLE_RATE
        chord_idx = min(int(t // CHORD_LEN), len(CHORDS) - 1)
        local_t = t - chord_idx * CHORD_LEN
        env = _chord_envelope(local_t)
        # Overall fade in (2 s) / fade out (last 3 s).
        env *= _smoothstep(t / 2.0)
        env *= 1.0 - _smoothstep((t - (duration - 3.0)) / 3.0)

        s = 0.0
        for freq in CHORDS[chord_idx]:
            # Detuned pair as a beating single voice:
            # sin(w1 t) + sin(w2 t) = 2 sin(w_avg t) cos(dw t / 2).
            w_avg = two_pi * freq * 1.0006
            w_beat = two_pi * freq * 0.0006
            s += 0.11 * math.sin(w_avg * t) * math.cos(w_beat * t)
            # Soft second harmonic, quieter.
            s += 0.03 * math.sin(two_pi * freq * 2.0 * t)
        # Quiet high shimmer with a slow tremolo.
        trem = 0.5 + 0.5 * math.sin(two_pi * 0.07 * t)
        s += 0.018 * trem * math.sin(two_pi * SHIMMER_FREQ * t)
        s += 0.012 * trem * math.sin(two_pi * SHIMMER_FREQ_2 * t + 1.3)
        # Soft sub drone.
        s += 0.05 * math.sin(two_pi * SUB_FREQ * t)
        out[n] = max(-0.95, min(0.95, 0.42 * env * s + 0.02 * s))
    return out


def write_wav(path, duration=40.0):
    samples = generate_samples(duration)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for v in samples:
            pcm = int(round(v * 32767.0))
            frames += struct.pack("<hh", pcm, pcm)
        wf.writeframes(bytes(frames))
    return path


if __name__ == "__main__":
    import os
    import sys

    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "audio.wav"
    )
    dur = float(sys.argv[2]) if len(sys.argv) > 2 else 40.0
    write_wav(out, dur)
    print(out)
