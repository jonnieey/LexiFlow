# Manual test checklist — polling metadata + config CLI

## Sandbox setup

Never point manual testing at real data (`~/.config/lexiflow`,
`~/.config/legatoflow`, `~/.local/share/lexiflow`). The app resolves
*all* of its state from `$HOME` (platformdirs for lexiflow config/data,
`Path.home()` directly for legatoflow's config), so `scripts/sandbox-env.sh`
overrides `HOME`/`XDG_CONFIG_HOME`/`XDG_DATA_HOME` to `.sandbox-home/` for
just the app process — a completely fresh, disposable DB/config/job-dir
tree, zero contact with real data.

```sh
./scripts/sandbox-env.sh              # CLI, interactive cmdloop
./scripts/sandbox-env.sh -- <args>    # CLI, one-shot command (e.g. -- config show)
./scripts/sandbox-env.sh tui          # TUI
./scripts/sandbox-env.sh shell        # drop into a sandboxed shell (HOME still overridden)
./scripts/sandbox-env.sh reset        # wipe and start clean
```

First run creates a fresh `lexiflow.db`, `config.yaml`, and
`~/.config/legatoflow/config` under `.sandbox-home/` — add a client/job
there before working through the checklist below, since there's no real
data to test against. Set fake (or real, if you're deliberately testing
against a provider) API keys via `config set` — they're isolated from
your real `~/.config/legatoflow/config`.

## Schema / migration
- [ ] Fresh checkout, run app against an *existing* pre-migration DB — confirm no crash, columns backfilled (`transcription_last_polled_at`, `transcription_last_error` present, NULL on old rows).
- [ ] `show jobs` — confirm no stray blank columns for the new fields (still excluded from horizontal view).

## CLI: transcribe
- [ ] `transcribe submit -j <id> -P revai` on a job with a real/dummy audio file — succeeds, prints external id.
- [ ] `transcribe submit -j <id> -P <bad_provider>` — argparse rejects (choices enforced).
- [ ] `transcribe submit -j <id> -P revai` with an invalid/missing API key — command reports the error (doesn't crash), and re-running `transcribe status -j <id>` afterward shows the error was recorded (check via TUI or DB).
- [ ] `transcribe status -j <id>` on a job with no provider set — reports "no transcription in progress".
- [ ] `transcribe status -j <id>` on a submitted job — returns status, updates `transcription_last_polled_at`.
- [ ] `transcribe fetch -j <id>` on a completed job — writes `{job_number}_transcript.txt` into the job's existing directory (correct path, correct dir — not a new location).
- [ ] `transcribe fetch -j <id> -m metadata.json` — with a valid metadata file, and with a missing one (should report "not found", not crash).

## CLI: config
- [ ] `config show` with no config file yet — prints "No configuration found" + migrate hint.
- [ ] `config set OPENAI_API_KEY sk-...` — confirm printed value is masked (`sk-1****...last4`), confirm `~/.config/legatoflow/config` actually updated.
- [ ] `config show` after set — masked values only, no raw secrets on screen.
- [ ] `config set AI_MODEL gpt-4o-mini` — non-key value printed unmasked.
- [ ] `config migrate` with a `.env` present — migrates, reports saved path.
- [ ] `config migrate` with no `.env` — reports failure, doesn't crash.
- [ ] Confirm `jobs` command from LegatoFlow is genuinely absent (`jobs` unrecognized) and `show jobs` covers the same need.

## TUI: TranscriptionScreen
- [ ] Open a job with no provider yet — info panel shows "Not yet submitted for transcription."
- [ ] Submit via the modal (pick provider, click Submit) — info panel updates immediately (provider/external id/status), no error line shown.
- [ ] Force a submit failure (e.g. bad API key in config) — toast/notify shows the error; reopen the screen later and confirm "Last error" line now appears (post-poll or reload).
- [ ] Click "Poll Status" — info panel updates "Last polled" timestamp immediately after each click, even when status is unchanged.
- [ ] Click "Fetch Transcript" on a completed job — status flips to "transcribed", transcript file appears on disk in the right directory, no leftover error line.
- [ ] Dashboard and JobsTable — "Transcription" column reflects status after each action without needing app restart.
- [ ] `t` vim binding opens the same screen as the button/context-menu item.
- [ ] Close button dismisses cleanly, no dangling state affecting the next job opened.

## Regression sanity
- [ ] `show clients` / `show rates` / `invoice` — unaffected by schema/view changes.
- [ ] Existing (pre-merge) Transcriptor workflows (add job, add client, backup/restore) still work unchanged.
