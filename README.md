# srtq

Inspect, shift, and convert SubRip (`.srt`) subtitle files from the command
line. Pure Python standard library — no dependencies.

## Usage

```sh
python3 srtq.py stats movie.srt     # cue count, runtime, reading-speed stats
python3 srtq.py shift movie.srt +1.5 # delay every cue by 1.5 seconds
python3 srtq.py shift movie.srt -0.75 > fixed.srt
python3 srtq.py text movie.srt      # plain transcript, tags stripped
python3 srtq.py vtt movie.srt > movie.vtt
```

`stats` reports total dialogue time, average cue length, characters-per-second
reading speed, cues faster than 20 chars/sec (hard to read), overlapping cues,
and word count — handy for checking subtitle quality before publishing.

`shift` drops cues pushed entirely before zero and clamps partial cues to
start at 0, so re-timing a file that starts immediately never produces
negative timestamps.

## Tests

```sh
python3 -m unittest discover -s tests
```
