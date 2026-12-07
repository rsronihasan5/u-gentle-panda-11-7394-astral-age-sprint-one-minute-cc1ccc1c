#!/usr/bin/env python3
"""Build video.mp4 for "Astral Age Sprint: One Minute of Star Magic".

Assembles the 8 stills (beats 1-8, in order) into a 40-second vertical
video: each still plays ~5.4 s with a slow Ken Burns zoom/pan, joined by
0.5 s crossfades, so every sampled still is a frame of a shot that plays.
The Ken Burns motion alternates per shot — odd shots slow zoom-OUT,
even shots slow zoom-IN — with the gentle pan alternating left / right,
so the 8 shots feel dynamic instead of uniform. The video opens with a
0.8 s fade from black and closes with a 0.8 s fade to black, for a
cleaner, more postable opening and ending.
Original ambient audio is synthesised by synth_audio.py (stdlib only)
and muxed in as AAC.

Pipeline (all ffmpeg, /usr/bin/ffmpeg):
  1. PNG stills -> quality-90 JPEGs in assets/ (the repo ships the JPEGs).
  2. Each still -> one 163-frame (5.4333 s) 1080x1920 30 fps segment
     via zoompan (slow zoom in/out, gentle pan, alternating per shot).
  3. The 8 segments are joined with 7 xfade crossfades of 0.5 s:
     total = 8 * 5.4333 - 7 * 0.5 = 39.97 s.
  4. Synth audio (same length) is encoded to AAC and muxed with -shortest.
  5. ffprobe verification: 30-90 s, H.264 1080x1920, audio present, <100 MiB.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
FFMPEG = "/usr/bin/ffmpeg"
FFPROBE = "/usr/bin/ffprobe"

FPS = 30
FRAMES_PER_SHOT = 163            # 163 / 30 = 5.4333 s per shot
SHOT_DUR = FRAMES_PER_SHOT / FPS
XFADE = 0.5
TOTAL_DUR = 8 * SHOT_DUR - 7 * XFADE   # 39.9667 s

# (source PNG in assets/, Ken Burns variant) in beat order 1..8.
# Motion alternates per shot so the 8 shots feel dynamic, not uniform:
# odd shots (1, 3, 5, 7) slow zoom-OUT, even shots (2, 4, 6, 8) slow
# zoom-IN, with the gentle pan alternating left / right each shot.
SHOTS = [
    ("media-generation-shot-01-opening-0-62bfcabc-abdb-4dbf-ba5e-9f397edb789f.png", "zout-pan-l"),
    ("media-generation-shot-02-0-be36c4a9-8a8c-4f4e-ba9d-d7fd22fdede8.png", "zin-pan-r"),
    ("media-generation-shot-03-sigil-palm-0-755a7d0e-dbaa-40c3-a831-488e2ce85977.png", "zout-pan-r"),
    ("media-generation-shot-04-0-38c8df77-db31-49ee-96a1-8f0062f6ab76.png", "zin-pan-l"),
    ("media-generation-shot-05-energy-spiral-0-99055f58-fb10-4feb-bcae-2e63d8657b10.png", "zout-pan-l"),
    ("media-generation-shot-06-0-bc41efc2-01d4-428c-89ba-33b25fce2792.png", "zin-pan-r"),
    ("media-generation-shot-07-dawn-cliff-0-3c347c7e-b556-4d71-bbbc-71183767e424.png", "zout-pan-r"),
    ("media-generation-shot-08-0-09f29c37-9344-4835-bde4-c210d73063da.png", "zin-pan-l"),
]


def zoompan_filter(variant):
    """zoompan expression for one variant. 'on' is the output frame (0..162)."""
    center_x = "iw/2-(iw/zoom/2)"
    center_y = "ih/2-(ih/zoom/2)"
    if variant.startswith("zin"):
        rate = "0.0004" if variant.endswith("slow") else "0.0005"
        z = "min(1+%s*on,1.08)" % rate
    else:
        z = "max(1.08-0.0005*on,1.0)"
    if variant.endswith("pan-r"):
        x, y = "(iw-iw/zoom)*on/162", center_y
    elif variant.endswith("pan-l"):
        x, y = "(iw-iw/zoom)*(1-on/162)", center_y
    elif variant.endswith("pan-down"):
        x, y = center_x, "(ih-ih/zoom)*on/162"
    elif variant.endswith("pan-up"):
        x, y = center_x, "(ih-ih/zoom)*(1-on/162)"
    else:
        x, y = center_x, center_y
    return (
        "zoompan=z='%s':x='%s':y='%s':d=%d:s=1080x1920:fps=%d"
        % (z, x, y, FRAMES_PER_SHOT, FPS)
    )


def run(cmd, what):
    print("+", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        raise SystemExit("FAILED: %s (exit %d)" % (what, r.returncode))
    return r


def main():
    # 1. PNG stills -> quality-90 JPEGs (q:v 2) for the repo assets.
    jpgs = []
    for i, (png, _variant) in enumerate(SHOTS, start=1):
        jpg = os.path.join(ASSETS, "shot-%02d.jpg" % i)
        run([FFMPEG, "-v", "error", "-y", "-i", os.path.join(ASSETS, png),
             "-q:v", "2", jpg], "jpeg convert shot %d" % i)
        jpgs.append(jpg)

    # 2. Original synth audio, same length as the video.
    sys.path.insert(0, HERE)
    import synth_audio

    wav = os.path.join(HERE, "audio.wav")
    synth_audio.write_wav(wav, TOTAL_DUR)
    audio_m4a = os.path.join(HERE, "audio.m4a")
    run([FFMPEG, "-v", "error", "-y", "-i", wav,
         "-c:a", "aac", "-b:a", "128k", audio_m4a], "aac encode")

    # 3. Video: zoompan segments + xfade chain, one ffmpeg call.
    # Each shot gets its own zoompan variant from SHOTS: odd shots zoom
    # out, even shots zoom in, pan alternating left/right, so no two
    # neighbouring shots move the same way; fades bookend the result.
    cmd = [FFMPEG, "-v", "error", "-y"]
    for jpg in jpgs:
        cmd += ["-i", jpg]
    filters = []
    for i, (_png, variant) in enumerate(SHOTS):
        filters.append("[%d:v]%s[v%d]" % (i, zoompan_filter(variant), i))
    prev = "v0"
    for i in range(1, 8):
        offset = i * (SHOT_DUR - XFADE)
        filters.append("[%s][v%d]xfade=transition=fade:duration=%.3f:offset=%.4f[x%d]"
                       % (prev, i, XFADE, offset, i))
        prev = "x%d" % i
    filters.append("[%s]fade=t=in:st=0:d=0.8,fade=t=out:st=%.4f:d=0.8,format=yuv420p[out]"
                   % (prev, TOTAL_DUR - 0.8))
    video_nosound = os.path.join(HERE, "video_nosound.mp4")
    run(cmd + ["-filter_complex", ";".join(filters),
               "-map", "[out]", "-c:v", "libx264", "-crf", "20",
               "-preset", "medium", "-r", str(FPS),
               "-movflags", "+faststart", video_nosound], "video build")

    # 4. Mux audio + video.
    video = os.path.join(HERE, "video.mp4")
    run([FFMPEG, "-v", "error", "-y", "-i", video_nosound, "-i", audio_m4a,
         "-c:v", "copy", "-c:a", "copy", "-shortest",
         "-movflags", "+faststart", video], "mux")

    # 5. Verify with ffprobe.
    probe = subprocess.run(
        [FFPROBE, "-v", "error", "-show_streams", "-show_format",
         "-of", "json", video],
        capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)
    fmt = info["format"]
    duration = float(fmt["duration"])
    size = int(fmt["size"])
    vstream = next(s for s in info["streams"] if s["codec_type"] == "video")
    astream = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    print("duration=%.3f s  size=%d bytes (%.2f MiB)"
          % (duration, size, size / 1048576.0))
    print("video: %s %sx%s" % (vstream["codec_name"], vstream["width"], vstream["height"]))
    print("audio: %s" % (astream["codec_name"] if astream else "MISSING"))
    assert 30.0 <= duration <= 90.0, "duration out of 30-90 s range"
    assert vstream["codec_name"] == "h264", "video codec is not H.264"
    assert int(vstream["width"]) == 1080 and int(vstream["height"]) == 1920, "not 1080x1920"
    assert astream is not None, "no audio stream"
    assert size < 100 * 1024 * 1024, "video over 100 MiB"
    print("OK:", video)


if __name__ == "__main__":
    main()
