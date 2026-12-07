# Astral Age Sprint: One Minute of Star Magic

[![make.fun](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/rsronihasan5/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/rsronihasan5/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A vertical video (1080x1920, ~40 seconds) made as the pilot for an 80s New
Age space magic fantasy series — entry for the
[make.fun bounty "Astral Age Sprint: One Minute of Star Magic"](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c).

A hooded traveller in a deep violet cloak crosses a crystal world under a
ringed planet and a striped synthwave sun: a path of glowing sigil slabs, a
floating chrome monolith covered in runes, a sigil-shaped lightning storm,
and a closing shot where the traveller turns to the camera holding up a
glowing sigil. All eight stills are original AI-generated images of the
same original character; the ambient soundtrack is synthesised from scratch
in pure Python (layered detuned sine pads, no borrowed music).

## Files

- `video.mp4` — the finished video: H.264, 1080x1920, ~40 s, AAC audio.
- `keyframes.jpg` — the sheet of 8 stills taken from `video.mp4` with the
  exact commands in the competition's `RULES.txt` (1004x886).
- `main.py` — the entrypoint make.fun runs (stdlib only): copies
  `keyframes.jpg` to `/output/entry.png` and prints that path.
- `build_video.py` — builds `video.mp4` from the 8 stills in `assets/`:
  quality-90 JPEG conversion, slow Ken Burns zoom/pan per shot
  (5.4 s each), 0.5 s crossfades, AAC audio muxed in.
- `synth_audio.py` — synthesises the original 40 s ambient soundtrack
  (4-chord sine-pad progression with a high shimmer and sub drone).
- `assets/shot-01.jpg` … `assets/shot-08.jpg` — the 8 stills, in beat order.

## Rebuild

Requires `ffmpeg` / `ffprobe`:

```sh
python3 build_video.py
```

This regenerates `video.mp4` from the stills and the synthesised audio,
then verifies it with `ffprobe` (30–90 s, H.264 1080x1920, audio present,
under 100 MiB). To re-extract the still sheet exactly as the rules require:

```sh
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
```

## License

MIT — see [LICENSE](LICENSE).
