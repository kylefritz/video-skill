# Upgrading OpenFilm

`scripts/openfilm` is the only pin. `openfilm update` and `npx openfilm` bypass it.

1. Read the [release notes](https://github.com/openfilm/openfilm/releases) for every version between.
2. `npm view openfilm@<new> scripts`: a `preinstall`, `install` or `postinstall` entry deserves a
   look. 0.5.8 has none.
3. Try the new version on a **copy** of a film with both of these set to scratch folders:

   ```sh
   export OPENFILM_HOME=<scratch>/home OPENFILM_LIBRARY=<scratch>/library
   mkdir -p "$OPENFILM_HOME" "$OPENFILM_LIBRARY"
   realpath "$OPENFILM_LIBRARY"      # must print a path inside the scratch folder; stop if it doesn't
   ```

   `OPENFILM_HOME` alone is not isolation. Studio starts for `look` and `render` too, opens every
   project in the library, may rewrite each one's id, and cleans their caches.
4. Compare `look`, `render`, `look --full` and `footage.py check` between versions, then change
   `OPENFILM_VERSION` and run `setup.sh`.
5. Stop the Studio you started for the trial. It is two processes
   (`pgrep -fl studio/server/main.mjs`), and there is no stop command. Someone else's may be
   running: match yours by the version in its path.
6. `ls ~/Library/Caches/ms-playwright` before and after. An early release deleted browsers that had no
   link marker. `npx playwright install chromium` in the project that lost one restores it.

## What changed from 0.4.1 to 0.5.8

- `look`, `render` and `get` became `film look`, `film render` and `media get` (0.5.4). The wrapper
  accepts the short names.
- A project's `.film/` folder is now `.openfilm/`, moved the first time 0.5 meets the project. Don't
  go back to 0.4 on the same project: it makes a new `.film/`, and the next 0.5 run lets that one win.
- Studio deletes cached frames and renders unused for 14 days, and keeps all caches under 20 GB. A
  render you want to keep needs `--out`.
- On two films, renders matched 0.4.1's (SSIM 0.998 and 0.9996) and were about 20% faster on a busy
  M4. A `film.html` from 0.4.1 needed no changes.
- Node >= 22.2, as before.
