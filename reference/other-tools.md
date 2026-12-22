# Choosing a tool

## OpenFilm vs Remotion vs ffmpeg

OpenFilm is the default. A film here is HTML plus `look` sheets.

| Job | Tool |
| --- | --- |
| Editorial film: montage, recap, walkthrough, narrated doc, one-off launch or demo, HTML scenes, contact-sheet checks | OpenFilm |
| Many variants from data or props, a reusable motion system, in-app preview, batch rendering | Remotion |
| Transcode, loudness, ducking, joins | ffmpeg |

[Remotion](https://www.remotion.dev/docs/) (4.x, React components, `useCurrentFrame`) covers that
second row: `@remotion/player` previews inside a React app, Lambda renders a batch,
`@remotion/captions` handles captions. The player is not a substitute for a `<video>` you publish.
The license is free for individuals and for-profit organizations of up to 3 employees; a larger
organization needs a Company License
([LICENSE](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md),
[pricing](https://www.remotion.dev/docs/license/pricing)). Install its agent skills only inside
a Remotion project (`npx remotion skills add`, or `npx skills add remotion-dev/skills`). Beside
this skill, they compete with it.

ffmpeg stays the I/O layer, including everything `footage.py` does.

## Other tools

Other authoring tools, as of late 2026:

| Tool | Authoring | Notes |
| --- | --- | --- |
| [HyperFrames](https://github.com/heygen-com/hyperframes) (HeyGen, Apache-2.0) | HTML/CSS + GSAP, rendered by headless Chrome | the closest analogue; `check --json` lint/layout/contrast gate, snapshots, a Claude Code plugin |
| [Manim](https://www.manim.community) (MIT) | Python scenes | math and diagram explainers |
| MoviePy (MIT) | Python | simple cuts and overlays |
