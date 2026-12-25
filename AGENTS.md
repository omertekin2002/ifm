# Working on IFM

Edit Luau in `src/`. Use `make build` for a headless build and `ifm-studio`
for live work on the configured Linux laptop. On other machines, follow
[README.md](README.md) for Rojo 7.8.1 setup and manual connection.

## Start or join a Studio session on the laptop

1. Check `git status -sb`, `free -h`, and `systemctl --user is-active ifm-studio`.
   The laptop has limited RAM. Start heavy jobs through `tools/heavy.sh`
   (`make collision` does): it runs one at a time and waits for memory.
   Agents share one virtual desktop, Studio session, and working place.
   Coordinate before editing, playtesting, or using the pointer.
2. Call `list_roblox_studios` on T3's **roblox-studio** MCP server. Reuse an
   existing IFM session. If Studio is closed, run `ifm-studio` once. The
   launcher starts a user service and returns before the editor is ready.
   Retry discovery after startup if it reports unavailable or an empty list.
3. Match `file` to `IFM.rbxl` and check `persistedToCloud: false`. Pass the
   returned `id` as `studio_id` on subsequent calls. Check `get_studio_state`
   for Edit mode. Rediscover the ID after reopening or switching places.
   Leave another agent's place or playtest alone.
4. For Roblox development, call `list_roblox_skills`, load relevant guides with
   `get_roblox_skill`, and consult `get_best_practices` before choosing APIs.

`ifm-studio --headless` is reserved for Headless Studio, a per-account early-access
feature that hasn't been enabled for this account yet. Without it the flag is
ignored and Studio opens normally.

The launcher always serves **`~/Desktop/Grind/ifm`**, even when invoked from
another worktree. Check `git rev-parse --show-toplevel` before expecting live
edits. GitHub changes sync only after they reach that checkout.

## Edit and verify

| Source | Studio location |
| --- | --- |
| `src/Server/` | `game.ServerScriptService.Server` |
| `src/Client/` | `game.ReplicatedStorage.Client` |
| `src/Shared/` | `game.ReplicatedStorage.Shared` |

- Use `*.server.luau` and `*.client.luau` for entry points and `*.luau` for
  modules. Keep private logic on the server. This repo is public.
- Rojo sends saved files **from disk to Studio** using
  [live.project.json](live.project.json). Studio and MCP script edits do
  not flow back to Git. Keep native Script Sync off for these folders.
  Check for stale instances after offline renames or deletions because the
  live project preserves unknown instances and leaves Workspace alone.
- Verify a changed script with `script_read` using `datamodel_type: "Edit"`
  and its `target_file`, for example `game.ServerScriptService.Server.Main`.
- Start a playtest with `start_stop_play` and `is_start: true`. Check
  `get_console_output` for errors and the starter messages `[IFM] Server ready`
  and `[IFM] Client ready`. Test the changed behavior, then stop with
  `is_start: false` and confirm Edit mode. Restart the test to pick up edits.

## Save and finish

- **Working world** — `studio/IFM.rbxl` is local and Git-ignored. The root
  `IFM.rbxl` symlink points to it. Use `save_place` on the verified local
  instance for intended world changes. Back up the world separately.
  `make studio-diff` compares scripts against the last save. Review its
  output even on exit code zero. It cannot see unsaved edits.
- **Generated place** — `make build` uses [default.project.json](default.project.json)
  and replaces `build/IFM.rbxl`. Keep hand-built worlds out of `build/`.
  `make watch` rebuilds that file without refreshing the open editor.
- **Publishing** — Local saves and Git pushes do not publish IFM. MCP has
  broad permissions. Only publish, spend Robux, change permissions, or
  modify live data when the user authorizes that action.
- **Roblox copy and uploads** — The world also exists as a private Roblox
  experience, "Istanbul Finance Center" (place 119720428050732, universe
  10791416398, Team Create off). MCP permissions and upload folders belong
  to that experience. The local `IFM.rbxl` opens unlinked (`game.GameId` 0)
  and has none. To upload assets with `open_cloud_invoke`, `close_place` and
  `open_place` with `place_id` 119720428050732. It was first published (still
  private, owner-only) on 2026-12-20. To update the playable version, open that
  place, accept the Rojo sync, run the campus builder there (Rojo syncs scripts,
  not the world), playtest, then use **File → Publish**. If a dialog appears,
  overwrite the existing place; never use "Add as a new place". Without a
  dialog the upload runs silently for about a minute with Publish greyed out.
  Confirm with `GET /assets/v1/assets/119720428050732/versions`: the newest
  version must be from now and say `"published": true`. Pass file paths as
  `Z:\home\omertekin2002\Desktop\Grind\ifm\studio\uploads\<file>`, the
  approved folder exactly as Studio lists it. Uploads are permanent. Rojo asks
  before connecting to that place: choose **Connect**, check the preview, then
  **Accept**. `save_place` there creates a Roblox version. The local file
  remains the working world, so switch back with `open_place` on
  `Z:/home/omertekin2002/Desktop/Grind/ifm/studio/IFM.rbxl` to insert the
  uploaded IDs and save.
- **Shutdown** — Stop tests you started. If you launched Studio and nobody
  else is using it, handle any saves, then use the Wayland desktop tools to
  verify Studio has focus and press Alt+F4. Check for save prompts.
  `close_place` alone returns to the start page. Quitting releases Rojo and
  the private VPN once Wine exits. Expect `systemctl --user is-active ifm-studio`
  to report inactive and Vinegar to disappear from `flatpak ps`.
  Check `git status --short` before handing off.

## Use less memory and compute

- **Heavy jobs** — `tools/heavy.sh --need MB COMMAND` holds a lock that all
  agents share. Exit code 75 means nothing was run: free memory or try later,
  don't loop around it.
- **Studio** — Save the place, then start `tools/studio-guard.sh` (see its
  first lines) before a playtest. It closes Studio before the kernel starts
  killing programs, and unsaved changes are lost when it does. Restart Studio
  between a world rebuild and a playtest.
- **World builds** — Rebuild only what changed:
  `build({ only = { Piaz = true } })` takes about 10 s, the whole world over
  100 s. Start full builds with `task.spawn` and wait for a printed line in the
  Studio log, because `execute_luau` is cut off after 280 s.
- **Subagents** — At most four with a browser open, and at most three that
  model. Ten browser agents at once had to be stopped on 2026-12-22.
- **Scratch files** — Use `~/.cache`, not `/tmp`, which is kept in RAM.

## Troubleshooting on the laptop

- **Launch failed** — Check `journalctl --user -u ifm-studio -n 50 --no-pager`.
  Wait for the previous Vinegar session to exit. With Studio closed, use
  `roblox-studio --check` to test VPN connectivity. Leave host networking alone.
- **No sync** — The launcher runs Rojo and Vinegar in the same private Proton
  network. A host-side `make serve` is unreachable there. The generic
  `roblox-studio` command starts Studio without IFM's Rojo server. In Edit
  mode, check **Plugins → Rojo → Connect** at `localhost:34872` for project
  **IFM**. Auto-connect needs the laptop's customized plugin and the boolean
  `IFMLiveSync` attribute on `ServerStorage`. Stock plugin installation
  replaces that customization.
- **No MCP** — Start a fresh T3 agent if the server is missing. Tools can be
  listed while Studio is closed. Check **Assistant Settings → MCP Servers**
  and retry discovery. If a call disconnected, inspect the outcome before
  repeating it. See `~/.local/share/roblox-proton/README.md` on the laptop
  for launcher, bridge, and plugin recovery details.
