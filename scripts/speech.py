#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["mlx-audio==0.6.13", "soundfile", "numpy"]
# ///
"""Narration and transcripts on this Mac: no account, no key, no cost. Apple Silicon only.

usage: uv run --script speech.py say SCRIPT.txt OUT.wav [--voice Harper] [--gap 0.35]
       uv run --script speech.py words FILE OUT_BASE [--verbatim] [--lang en]
       uv run --script speech.py captions OUT.vtt vo/1.vtt@0 vo/2.vtt@14.5
       uv run --script speech.py voices

  say     voices a text file, one breath per line (a blank line is a longer pause). Writes OUT.wav and
          OUT.vtt beside it: caption-sized cues with a time on every word, in the script's own spelling,
          which is the caption file OpenFilm reads. Then it listens back and prints each place where
          the voice said something other than the script. Fix those by respelling the line.
  words   transcribes any audio or video. Writes OUT_BASE.txt, .json ([{"word","start","end"}]) and .vtt.
          Fillers are dropped unless you pass --verbatim.
  captions  joins narration captions into one caption track on the film's clock: @ is the second each
          sound starts in the film. Run it again whenever a sound moves.
  voices  lists the English voices. `--voice kokoro:af_heart` uses Kokoro instead of Phonon.

Models (downloaded on first use): Phonon 31M speaks, Kokoro 82M is the other voice, Cohere Transcribe 2
Nano listens. All three, and Phonon's voices, are Apache 2.0.
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill_events import Run

LOG = Run("vid")
SPEAK, LISTEN, KOKORO = "gradium/phonon-31m-en", "CohereLabs/cohere-transcribe-2.0-nano", "mlx-community/Kokoro-82M-bf16"
# Kokoro's text frontend, without the extras of misaki[en]: those pull in a torch that no longer loads.
KOKORO_DEPS = ["misaki==0.9.4", "num2words", "spacy>=3.8,<3.9", "phonemizer-fork", "espeakng-loader",
               "en-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/"
               "en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"]
CUE = 42  # characters in a caption line
SHORT = re.compile(r"(?:(?:Mr|Mrs|Ms|Dr|St|Jr|Sr|Prof|vs|etc|No)|(?:\w\.)*\w)\.")  # a full stop that ends no sentence


def stop(kind, message):
    LOG.fail(kind)
    sys.exit(message)


def voices():
    from huggingface_hub import list_repo_files
    out = {}
    for f in list_repo_files("gradium/phonon-voices"):
        m = re.fullmatch(r"samples/en/([\w-]+)/([\w-]+)/\d+_(.+)_([\w-]{16})\.ogg", f)
        if m:
            out[m[3].lower().replace("_", "-")] = (m[4], f"{m[1]} {m[2]}")
    return out


def speaker(voice):
    """A function from a line of text to (samples, rate)."""
    import numpy as np
    from mlx_audio.tts.utils import load_model
    if voice.startswith("kokoro:"):
        try:
            import misaki  # noqa: F401
        except ImportError:
            extra = [a for d in KOKORO_DEPS for a in ("--with", d)]
            os.execvp("uv", ["uv", "run", *extra, "--script", os.path.abspath(__file__), *sys.argv[1:]])
        model, kw = load_model(KOKORO), {"voice": voice.split(":", 1)[1], "lang_code": "a"}
    else:
        known = voices()
        if voice.lower() not in known:
            stop("UnknownVoice", f"no voice named {voice}; one of: {', '.join(sorted(known))}")
        model = load_model(SPEAK)
        kw = {"voice": f"hf://gradium/phonon-voices/voices/{known[voice.lower()][0]}.safetensors"}

    def speak(text):
        parts = list(model.generate(text=text, **kw))
        return np.concatenate([np.array(p.audio, dtype=np.float32).reshape(-1) for p in parts]), parts[0].sample_rate
    return speak


def listen(path, lang="en", verbatim=False):
    """[(word, start, end)] for any file ffmpeg can read."""
    from mlx_audio.stt import load
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "a.wav")
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", wav],
                           capture_output=True, text=True)
        if r.returncode:
            stop("NoAudio", f"no sound to read in {path}: {r.stderr.strip()[-300:]}")
        got = load(LISTEN).generate(wav, language=lang, word_timestamps=True,
                                    transcript_mode="verbatim" if verbatim else "clean")
    return [(w["word"].strip(), float(w["start"]), float(w["end"])) for s in got.segments or [] for w in s.get("words") or []]


def plain(word):
    return re.sub(r"[^\w]", "", "".join(c for c in unicodedata.normalize("NFKD", word.lower()) if not unicodedata.combining(c)))


def align(script, heard):
    """The script's words on the times they were heard. Returns (timed words, differences)."""
    a, b = [plain(w) for w in script], [plain(w) for w, _, _ in heard]
    times, odd = [None] * len(script), []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = heard[j1 + k][1:]
            continue
        said = " ".join(w for w, _, _ in heard[j1:j2])
        if "".join(a[i1:i2]) != "".join(b[j1:j2]):  # "row houses" for "rowhouses" is the same speech
            odd.append((heard[min(j1, len(heard) - 1)][1] if heard else 0, " ".join(script[i1:i2]), said))
        # Share the stretch between the words that fell in it, by length.
        t0 = heard[j1][1] if j1 < j2 else (heard[j1 - 1][2] if j1 else 0.0)
        t1 = heard[j2 - 1][2] if j1 < j2 else (heard[j1][1] if j1 < len(heard) else t0)
        total, t = sum(len(w) for w in script[i1:i2]) or 1, t0
        for k in range(i1, i2):
            end = t + (t1 - t0) * len(script[k]) / total
            times[k], t = (t, end), end
    return [(w, *t) for w, t in zip(script, times)], odd


def stamp(x):
    ms = round(max(x, 0) * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def vtt(words, breaks=()):
    """Caption-sized cues, a new one at each sentence end and before each word numbered in `breaks`,
    a timestamp tag at each word after the first."""
    esc = lambda w: w.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    out, cue = ["WEBVTT", ""], []

    def flush():
        if cue:
            body = esc(cue[0][0]) + "".join(f" <{stamp(s)}>{esc(w)}" for w, s, _ in cue[1:])
            out.extend([f"{stamp(cue[0][1])} --> {stamp(max(cue[-1][2], cue[0][1] + 0.3))}", body, ""])
            cue.clear()
    for n, w in enumerate(words):
        if cue and (n in breaks or len(" ".join(x[0] for x in cue)) + 1 + len(w[0]) > CUE):
            flush()
        cue.append(w)
        if re.search(r"[.!?][\"'”’)]*$", w[0]) and not SHORT.fullmatch(w[0]):
            flush()
    flush()
    return "\n".join(out)


def cmd_say(a):
    import numpy as np
    import soundfile as sf
    lines = [l.strip() for l in Path(a.script).read_text().splitlines()]
    if not any(lines):
        stop("EmptyScript", f"{a.script} has no words in it")
    out = Path(a.out)
    if out.suffix != ".wav":
        stop("NotWav", "OUT must end in .wav")
    speak, parts, rate = speaker(a.voice), [], None
    spans, at = [], 0.0  # where each line's words are, in the script and in the sound
    for line in lines:
        if line:
            audio, rate = speak(line)
            parts.append(audio)
            spans.append((len(line.split()), at, at + len(audio) / rate))
            at += len(audio) / rate
        parts.append(a.gap)
        at += a.gap
    while isinstance(parts[-1], float):
        parts.pop()
    out.parent.mkdir(parents=True, exist_ok=True)
    whole = np.concatenate([np.zeros(round(p * rate), dtype=np.float32) if isinstance(p, float) else p for p in parts])
    sf.write(out, whole, rate)

    script = " ".join(lines).split()
    timed, odd = align(script, listen(out))
    breaks, n = [], 0
    for count, t0, t1 in spans:  # a word can't sound outside its own line
        breaks.append(n)
        for k in range(n, n + count):
            w, s, e = timed[k]
            timed[k] = (w, min(max(s, t0), t1), min(max(e, t0), t1))
        n += count
    out.with_suffix(".vtt").write_text(vtt(timed, breaks))
    seconds = len(whole) / rate
    LOG.count(seconds=round(seconds, 1), words=len(script), mismatches=len(odd))
    print(f"{out}  {seconds:.1f}s  {len(script)} words  voice {a.voice}")
    print(out.with_suffix(".vtt"))
    for t, want, got in odd:
        print(f"  CHECK {int(t // 60)}:{t % 60:04.1f}  script \"{want}\"  heard \"{got}\"")
    print("numbers and names often differ only in spelling; anything else, respell the line and run it again"
          if odd else "every word was heard as written")


def cmd_words(a):
    words = listen(a.file, a.lang, a.verbatim)
    base = Path(a.out)
    base.parent.mkdir(parents=True, exist_ok=True)
    at = lambda ext: base.with_name(base.name + ext)
    at(".json").write_text(json.dumps([{"word": w, "start": round(s, 3), "end": round(e, 3)} for w, s, e in words]))
    at(".vtt").write_text(vtt(words))
    at(".txt").write_text(" ".join(w for w, _, _ in words) + "\n")
    LOG.count(words=len(words), seconds=round(words[-1][2], 1) if words else 0)
    print(f"{len(words)} words -> {base}.txt .json .vtt" if words else "no speech found")


def cmd_captions(a):
    tag = re.compile(r"\d\d:\d\d:\d\d\.\d{3}")
    secs = lambda t: int(t[:2]) * 3600 + int(t[3:5]) * 60 + float(t[6:])
    cues = []
    for item in a.parts:
        path, _, at = item.rpartition("@")
        if not path or not re.fullmatch(r"\d+(\.\d+)?", at) or not os.path.isfile(path):
            stop("Usage", f"{item}: write each part as FILE.vtt@SECONDS, with a file that exists")
        for block in re.split(r"\n\s*\n", Path(path).read_text().strip()):
            if "-->" in block:
                moved = tag.sub(lambda m: stamp(secs(m[0]) + float(at)), block)
                cues.append((secs(tag.search(moved)[0]), moved))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("WEBVTT\n\n" + "\n\n".join(c for _, c in sorted(cues)) + "\n")
    LOG.count(cues=len(cues), files=len(a.parts))
    print(f"{out}  {len(cues)} cues\nin film.html, as the first section:  "
          f'<section><track kind="captions" srclang="en" src="captions/{out.name}"></section>')


def cmd_voices(a):
    for name, (_, kind) in sorted(voices().items(), key=lambda v: v[1][1]):
        print(f"{name:14} {kind}")
    print("kokoro:af_heart  en-us female, and Kokoro's other voices as kokoro:<name>")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("say")
    p.add_argument("script")
    p.add_argument("out")
    p.add_argument("--voice", default="Harper")
    p.add_argument("--gap", type=float, default=0.35, help="seconds of silence between lines")
    p.set_defaults(fn=cmd_say)
    p = sub.add_parser("words")
    p.add_argument("file")
    p.add_argument("out")
    p.add_argument("--verbatim", action="store_true", help="keep fillers and repeats")
    p.add_argument("--lang", default="en", help="en, fr, de, es, it, pt, nl, pl, el, ar, ja, ko, vi, zh")
    p.set_defaults(fn=cmd_words)
    p = sub.add_parser("captions")
    p.add_argument("out")
    p.add_argument("parts", nargs="+", metavar="FILE.vtt@SECONDS")
    p.set_defaults(fn=cmd_captions)
    sub.add_parser("voices").set_defaults(fn=cmd_voices)
    a = ap.parse_args()
    LOG.start(a.cmd)
    a.fn(a)


if __name__ == "__main__":
    main()
