---
name: video-skill
description: Make, edit, check and understand videos from a terminal, for an agent that can't watch them. Use when someone wants a video made, edited, checked or rendered - a launch or demo video, explainer, title card, motion graphics, slideshow of photos, trip or event montage, GIF, social clip, or a cut of existing footage and sound - or wants to know what's in a video ("what happens in this clip", "find the moment when", "transcribe this"), or has phone footage that looks washed out, sideways or out of sync. Also for OpenFilm, its Studio editor, film.html or pages with window.film, and for loudness, H.264 compatibility, HDR to SDR, GIF and WebP export, and for choosing OpenFilm, Remotion or ffmpeg.
---

# video-skill

Scripts live in `scripts/` next to this file; write it as `$S` below, but spell the absolute path
out in each command, because shell variables don't carry between Bash calls.

You can't watch video, so every step turns it into something you can read: **frames you look at
and numbers you check.** Making a film is write → render frames → read the contact sheet → fix.
Understanding footage is probe → proxy → timestamped sheets + transcript → judge. Delivering is a
script that checks codec, frame rate, faststart and loudness, so "it plays everywhere" is a fact.

## First time on a Mac

Run `sh $S/setup.sh` yourself. It checks mise and ffmpeg (installing ffmpeg with Homebrew when it
can), installs the pinned OpenFilm on first use and runs `openfilm doctor`. Fix each `TODO` it
prints, or explain it plainly to the person. Safe to re-run.

## Making a film: OpenFilm

[OpenFilm](https://github.com/openfilm/openfilm) (MIT) is the authoring format: a film is a folder
with a `film.html` that cuts HTML pages, footage, pictures and sound together, each page drawing
any moment `t` it's asked for. Studio is its local browser editor.

1. **Read the manual for this release.** `$S/openfilm` with no arguments prints a short page that
   points at `openfilm skill film`, `openfilm skill media` and `openfilm skill canvas`. Read the
   one that matches the work (`$S/openfilm skill film` for a film). It changes between releases;
   follow it, with this file taking precedence where they differ.
2. `$S/openfilm` is the only way to run OpenFilm here: it pins the version, installs it through
   mise on first use, and keeps Studio from popping a browser window. Don't use `openfilm update`
   or `npx openfilm` (both bypass the pin) or `npx skills add openfilm/openfilm` (an upstream
   skill that competes with this one). The manual says `film look`, `film render` and `media get`;
   the wrapper takes those and the short `look`, `render`, `get`.
3. `FILM` is always an absolute path, `$HOME/Movies/OpenFilm/Projects/<film-name>`. A relative
   name lands in the current folder, such as somebody's git repo. Films never go in a repo.

| Step | Command |
| --- | --- |
| Create or open | `$S/openfilm open FILM` |
| Check the whole film | `$S/openfilm -C FILM look` |
| Check moments, stretches, a file | `… look 4.5`, `look 3-6`, several times or ranges in one call, `look assets/bed.wav` |
| Check a fast entrance | `… look 0-2 --count 24` |
| Mix against the publish target | `… look --loudness=-14` (`--apply` sets the clip volumes to fix it) |
| Publish the MP4 | `$S/openfilm -C FILM render --out FILM/<name>.mp4` (the wrapper brings it to -14 LUFS) |
| Scan that render | `… look FILM/<name>.mp4 --full` (white flash, jump, still, black) |
| Render a stretch | `… render 3-6` (`--4k`, `--alpha`, `--loudness=<n>`, `--loudness=off` for the mix as it is) |
| Find free music or an effect | `$S/openfilm get music-search --prompt "warm piano"`, `get sfx-search --prompt "camera shutter"` |
| What media services are connected | `$S/openfilm get` |
| Diagnose the install | `$S/openfilm doctor` (walks the Projects library) |

`look` and `render` run without Studio open. `look` writes under `FILM/.openfilm/cache/look/` (the
whole film is one sheet, named for its range). `render` writes under `FILM/.openfilm/cache/render/`
unless `--out` is set. Studio's address contains an access key: give it only to the person you're
working with (it's `127.0.0.1`, Chrome or Edge, not from a phone).

`look --loudness=-14` on the project prints the mix against that target. On an MP4, `look` does
not print LUFS. `look --full` with no file means the render in the cache; after `--out`, name the
MP4 or it says nothing has been rendered. Studio cleans its caches by itself, in every
project in the library: frames and renders unused for 14 days go, and so do the oldest past 20 GB in
all. Use `--out` for anything you want to keep.

**Read every `look` sheet before you show anything**, and fix what you see. Its checks (same `t`
draws the same picture, fonts loaded, text clipped) say nothing about taste or layout. A
`!` about text cut off during an entrance is fine; cut off at rest is a bug. Then look at a few
moments at full size (`look 12.5`): a 300 px tile hides small things, people included.

How a film is built, learned from making one:

- One page per shot; what pages share (a Ken Burns move, fonts, colors) goes in a module they
  import. Every value is a function of `t` only: no timers, no animation loop, no state.
- Pages fade themselves (opacity from `t`); a fade through black between shots on one track is the
  simplest transition. A cross-dissolve needs the incoming shot on a track *above* the outgoing one.
- Text over photos needs a shade behind it (a bottom gradient), or it disappears into busy scenes.
- Fonts go in `FILM/fonts/` with `@font-face`, awaited through `window.film.ready`
  (`document.fonts.ready`). For photos, `ready: img.decode()`.
- Trim with `#t=in,out`, never by cutting new files. To play to the end write `#t=in` alone: an out
  point past the file's length is refused. A sound longer than the film extends the film.
- Place a clip with `left`, `top`, `width`, `height` and `rotate`. `transform` on a clip is refused, and
  so is a fixed `scale`; an *animated* `scale`, `translate` or `rotate` in `@keyframes` works.

## Sound

`$S/openfilm get` shows what's connected; generated voice, music and effects need the person's own
keys (Studio: OpenFilm logo → Settings → Services). Some `get` text still says Providers. A custom
provider is `providers/<id>/provider.mjs`. Free without keys: `get music-search` and `get
sfx-search` (OpenFilm's own library) and `speech.py` for voice. Otherwise make sound with ffmpeg,
save it under `FILM/assets/`, keep the command in `FILM/sound-notes.txt` so it can be rebuilt, and
say which service would do it better. You can't hear it, so judge by numbers:

- **Publish at -14 LUFS integrated**, true peak at or under **-1 dBTP**. Studio exports at -14.
  OpenFilm's CLI does not normalize on its own; `$S/openfilm render` adds `--loudness=-14` unless
  you give another. A bed under a voice sits ~-22. A podcast-style mix can still aim at -16 (`check --target -16`).
- Measure a file: `ffmpeg -i X -af ebur128=peak=true -f null -`. `look --loudness=-14` on the
  project prints the mix against that target. `look` on an MP4 does not print LUFS.
  `footage.py check` fails a render that misses its target (default -14, ±1.5 LU).
- Audio you build with ffmpeg: run `loudnorm` twice (measure, then feed the `measured_*` values
  back) so the gain is linear. `loudnorm=I=-14:TP=-1.5:LRA=7` for a master, `I=-22` for a bed
  under voice.

**Music in a film.** Use the `music-skill` skill
([github.com/kylefritz/music-skill](https://github.com/kylefritz/music-skill); if it isn't
installed, offer to clone it into `~/.claude/skills/music-skill`). It makes a house or techno bed
at the film's exact length and loudness (`banger.py --seconds <film length> --lufs -22 --mute
lead`), and its `listen.py look` and `check` read any music you were handed or a model made
(tempo, key, where the drop is, clipping, true peak) before it goes under the picture; `listen.py
level` cuts, fades and brings it to a loudness. Save the
bed under `FILM/assets/` with its `score.txt`, whose last line is the command that made it.

## Voice and captions

Local voice is a first-class path: free, offline, no keys (Apple silicon).

```bash
uv run --script $S/speech.py say FILM/vo/1.txt FILM/vo/1.wav        # one line of text per caption line
uv run --script $S/speech.py captions FILM/captions/en.vtt FILM/vo/1.vtt@0 FILM/vo/2.vtt@14.5
```

- `say` writes the WAV and a word-timed `.vtt` beside it in the script's own spelling, then listens
  back and prints `CHECK` for each word heard differently. Read those: a wrong number or name is a
  retake (spell it out: "nineteen eighty-four"); "14" for "fourteen" is only spelling.
- One voice per film. `speech.py voices` lists them; `--voice kokoro:af_heart` is a second engine.
- `captions` puts every take on the film's clock (`@` is the second it starts) and prints the
  `<track>` section to add to `film.html`. A `.vtt` beside a sound is only its transcript: nothing
  shows until a caption track is in the film. Run it again when a sound moves.
- Never draw subtitles inside a page. `get tts` (a paid service) writes its own VTT.

## Footage you were handed: intake

Phone video is rarely what it looks like. Run this on anything before you look at it or cut it:

```bash
uv run --script $S/footage.py probe CLIP.mov ...
uv run --script $S/footage.py proxy CLIP.mov <scratch>/clip.mp4
```

`probe` warns about each of these, and `proxy` fixes all of them in one pass (SDR BT.709, rotation
baked in, constant 30 fps, even size, H.264 yuv420p, AAC 48 kHz, faststart):

- **HDR** (iPhones record HLG by default: `color_transfer=arib-std-b67`, BT.2020). Read as SDR, it
  looks washed out and shifts colors: vermilion turns orange. `proxy` tone-maps with macOS's
  built-in `avconvert`, else ffmpeg `zscale` (missing from many Homebrew builds), else warns.
- **Rotation**: phones store portrait video sideways with a rotation flag; some tools ignore it.
- **Variable frame rate**: nominal 24, average 23.997. Frame times drift and audio slides out of
  sync after cuts. `probe` flags any difference over 0.001 fps.
- **Odd dimensions**: H.264 yuv420p needs even width and height.

Look at the proxy. OpenFilm tone-maps HDR itself, so a film can cut the original for full quality;
other tools should get the proxy.

## Understanding footage

```bash
uv run --script $S/footage.py frames <scratch>/clip.mp4 <scratch>/sheets --every 4
```

That takes a frame at every scene change (`--scene 0.3`) and at least one every `--every` seconds,
capped at `--max 60`, onto sheets of 5×6 tiles labeled `0007 · 1:23.4`, with `manifest.json`
mapping each id to its time. Read the sheets and answer with ids and times. Practice, not doctrine:

- Authored films: uniform sampling at the shot length. Found footage: scene changes plus a floor of
  one frame every 2-5 s. Fast action: a short stretch at `--every 0.5`.
- Keep a sheet under ~2,500 px on its long side and read a handful at a time; for long footage,
  fan out to subagents over sheets, each writing one JSONL verdict per tile id, then
  `python3 -I $S/check_verdicts.py manifest.json out/*.jsonl` (missing, duplicate or invented ids
  fail; a sheet where every tile got the same answer was probably skimmed).
- **Most of a talking video is in its audio.** Transcribe on-device with word times:
  `uv run --script $S/speech.py words CLIP.mp4 <scratch>/clip` writes `.txt`, `.json` and `.vtt`
  (`--lang` for one of its 14 languages; use `uvx parakeet-mlx` for a European one it lacks). Join words to frames by time. Proper nouns come
  out wrong ("torii" → "Torrey"), so check names against what you see before quoting it.

## Delivering

```bash
uv run --script $S/footage.py check FILM/<name>.mp4 --duration 30 --target -14
uv run --script $S/footage.py share FILM/<name>.mp4 <scratch>/<name>-share.mp4
uv run --script $S/footage.py gif FILM/<name>.mp4 <scratch>/loop.webp --start 2.5 --duration 6 --width 480
```

- `check` must pass before you hand over a file: H.264, yuv420p, even size, constant frame rate,
  `moov` before `mdat` (faststart: plays while downloading), duration, loudness ±1.5 LU, true peak.
  A published film is -14 LUFS (`--target -14`, the default).
- Render when the person asks for the file or can't be at this Mac. Run `look` on the MP4 for the picture, then `check`: `look` on an MP4
  does not print LUFS. `share` makes a small copy (1280 wide, CRF 28: a 30 s 1080p render went from
  34 MB to 3.8 MB) for a web page or chat; the film's own MP4 stays untouched.
- Loops: **animated WebP over GIF.** A 5.6 s photo loop with a slow zoom was 6.7 MB as GIF and
  1.6 MB as WebP: GIF can't reuse pixels when every pixel moves. GIF only when the target can't
  show WebP; then `footage.py gif X.gif` uses a generated palette (`palettegen`/`paletteuse`).
- Strip what shouldn't travel: iPhone video carries GPS, the phone model and the time in its
  metadata. `proxy` and `share` drop all of it (`-map_metadata -1`). The original file, or a copy
  made by AirDrop or a Photos export, keeps it. Check with `exiftool -GPSCoordinates FILE`.

## Photos in a film

Use the `photo-skill` skill ([github.com/kylefritz/photo-skill](https://github.com/kylefritz/photo-skill);
if it isn't installed, offer to clone it into `~/.claude/skills/photo-skill`) to find them (search
the library by description, then judge contact sheets) and to download full-resolution originals:
previews are too small for 1080p. Copy what the
film uses into `FILM/assets/`, re-saved without EXIF. Before a film with someone's photos goes
anywhere, look at each shot at full size: face detection misses crowds, and a 300 px tile hides
people that a 1080p frame shows.

## Read these when the job needs them

- `reference/other-tools.md`: OpenFilm is the default and ffmpeg does the plumbing. Read it when the
  job is many variants from data, an in-app preview or batch rendering (Remotion), or math (Manim).
- `reference/upgrading.md`: before changing the OpenFilm version, or when a Playwright browser vanished.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| `openfilm update` or `npx openfilm …` | `$S/openfilm …`. Both bypass the pin: see `reference/upgrading.md` |
| Running a test Studio with only `OPENFILM_HOME` set | Set `OPENFILM_LIBRARY` to a scratch folder too and check it with `realpath` first, or it opens every real project, replaces ids and cleans caches |
| Subtitles drawn into a page, or a `.vtt` beside the sound and no captions on screen | `speech.py captions`, then its `<track>` line in `film.html` |
| Reading LUFS off `look` of an MP4 | It does not print them. `footage.py check` does |
| `look` or `render` in the wrong folder | `$S/openfilm -C FILM …` |
| Trusting `look`'s checks without opening its PNG | Read the sheet; a passing check says nothing about layout |
| Looking at iPhone footage directly | `probe`, then `proxy`: HDR, rotation and VFR all bite |
| Sending the master MP4 to a chat | `share` it, then `check` the copy |
| A GIF for a README or a page | WebP, ~4× smaller |
