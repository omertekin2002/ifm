# IFM

A Roblox recreation of the Istanbul Finance Center (İstanbul Finans Merkezi)
campus as built. Build a Roblox place directly from this checkout. The
headless build includes the Luau sources, a baseplate, and a spawn location.
It runs without Studio or a plugin. The campus world itself lives in a saved
place file and is generated with the [campus builder](#campus-builder).

## Setup on the development laptop

The maintainer's Linux laptop has no monitor attached and is reached remotely.
Roblox Studio runs there under Wine (Vinegar) on a virtual desktop, and agents
drive it through Roblox's Studio MCP server. [AGENTS.md](AGENTS.md) has the
step-by-step workflow. The parts that matter for this repo:

| Piece | Where and how |
| --- | --- |
| Studio session | `ifm-studio` starts Studio with the working place and Rojo in one private network, then returns before Studio is ready. Check it with `systemctl --user is-active ifm-studio`. |
| Working place | `studio/IFM.rbxl`, linked from `IFM.rbxl` in the repo root. Git ignores it. Back it up by copying it to `studio/IFM-backup-<date>-<note>.rbxl`. |
| Script sync | Rojo serves [live.project.json](live.project.json) on port 34872 inside that network. The local plugin auto-connects when `ServerStorage` has the boolean attribute `IFMLiveSync`. A `make serve` on the host can't reach this Studio. |
| Agent control | T3's `roblox-studio` MCP server provides `list_roblox_studios`, `execute_luau`, `screen_capture`, `start_stop_play` and `save_place`. Studio IDs change when the place is reopened. |
| Tower meshes | `assets/blender/<Id>.py` builds each hero tower in Blender. Blender isn't installed on the laptop, so they run headless on a Colab CPU runtime through the `colab` CLI. The output GLBs land in `studio/uploads/`, which Git ignores. |
| Importing meshes | In Studio, use **Home → Import** (Import 3D). This uploads Mesh assets to the place owner's account. Studio's file dialog under Wine drops typed characters and turns `\` into `*`, so double-click your way to `studio/uploads` and open one file at a time. The asset IDs are recorded in `studio/uploads/roblox-assets.json`. |

Mesh uploads can also run headless through MCP (`open_cloud_invoke`). MCP
permissions belong to a published experience, so the world was saved to
Roblox as the private experience "Istanbul Finance Center" (place
119720428050732). `studio/uploads` is approved under that experience's
**Assistant Settings → MCP Permissions → Local file access**. Uploads work
only while that Roblox place is open in Studio, because the local `IFM.rbxl`
opens unlinked. [AGENTS.md](AGENTS.md) describes the switch.

A system "Authentication Required … inhibit system sleep" prompt sometimes
appears while Studio runs. Cancel it; don't type while it may be open.

## Live sync with Rojo

1. Install Rojo 7.8.1 as described below. Run `rojo plugin install` once on
   each development machine. Reopen the place if the plugin doesn't appear.
2. Run `make serve` from the repo root if the server isn't already running.
   Leave it running while you edit. Press Ctrl+C to stop a foreground server.
3. Open your working place in Studio. Choose **Plugins → Rojo → Connect**
   at `localhost:34872`. Check that the project is **IFM** and review any
   proposed changes. The **Disconnect** button indicates an active connection.
4. Save a Luau file under `src/` and check the corresponding script in Explorer.
   Reconnect when you reopen a local place, and restart the server after logout.

`make serve` uses `live.project.json` to sync the three script folders below.
It leaves Workspace and unrelated instances alone. Edit scripts in the checkout.
Studio edits don't flow back to Git automatically. Use **Save to File** in
Studio to keep a local copy of your world and the latest synced scripts.
Keep native Script Sync off for the folders Rojo manages.

## Build

Install [Rojo](https://rojo.space/) 7.8.1 with `rokit install` using the
included version pin, or use `brew install rojo` on macOS. From the repo root
run `make build`. With just the Rojo CLI, the equivalent is

```sh
mkdir -p build
rojo build default.project.json -o build/IFM.rbxl
```

Open `build/IFM.rbxl` in Studio and press Play. The starter scripts print
`[IFM] Server ready` and `[IFM] Client ready` in Output during Studio tests.

| Command | What it does |
| --- | --- |
| `make build` | Regenerates `build/IFM.rbxl` from the checkout. |
| `make serve` | Sends script changes to the connected Studio plugin on port 34872. |
| `make watch` | Rebuilds that file on source changes. Reopen it to see changes in Studio. |
| `make studio-diff` | Compares the working tree's scripts with the last saved local `IFM.rbxl`. Use `PLACE=path/to/file.rbxl` for another file. |

**Keep hand-built worlds outside `build/`.** Builds replace the generated file.
Use **Save to File As** to keep a separate local place. On the laptop that's
`studio/IFM.rbxl` (see above). Git ignores place files. Back up world edits
separately.

The comparison runs Rojo syncback in a temporary copy. Lines marked `-` come
from the checkout and `+` from the saved place. It skips Rojo metadata and
leaves both copies untouched. Unsaved Studio changes are invisible to the CLI.

## Script layout

| Folder in Explorer | Directory | Purpose |
| --- | --- | --- |
| `ServerScriptService > Server` | `src/Server` | Server-only logic |
| `ReplicatedStorage > Client` | `src/Client` | Client entry point and modules |
| `ReplicatedStorage > Shared` | `src/Shared` | Modules used by both sides |

Use `*.server.luau` and `*.client.luau` for scripts with the corresponding
run context and plain `*.luau` for modules. Clients can read ReplicatedStorage.
This repository is public, so keep credentials out of all scripts.

## Campus builder

`src/Server/WorldBuild` holds an edit-time builder for the Istanbul Finance
Center campus. It runs in Studio's Edit mode, not at game runtime.

The frame is in metres: X runs south-east along the central spine, Z runs
south-west toward the motorway, and Y = 0 is the plaza deck (+83.90 m above sea
level). The ring road is 6.9 m lower, at +77.00 m. One stud is 0.28 m.

| Module | Contents |
| --- | --- |
| `Campus.luau` | Entry point. Runs the sections and creates the tower meshes |
| `Ground.luau` | Terrain, roads, surrounding buildings, raised deck, paving |
| `Blocks.luau` | Office blocks A–N, Kuveyt Türk, Halk and Vakıf podiums |
| `Street.luau` | Pavilions, skylights, trees, lamps, benches |
| `Kit.luau` | Shared shapes and the material palette |
| `SiteData`, `SurroundData`, `TerrainData`, `CampusData` | Generated; don't edit by hand |

Run it from the command bar or MCP `execute_luau`:

```lua
local wb = game.ServerScriptService.Server.WorldBuild:Clone()
print(require(wb.Campus).build())
```

Cloning the folder bypasses the `require` cache after Rojo syncs new source.
The builder replaces everything under `Workspace.IFC` and rewrites Terrain.
Pass `{ only = { Street = true } }` to rebuild single sections: `Terrain`,
`Roads`, `City`, `Deck`, `Blocks`, `Towers`, `Street`.

The towers and the mosque are meshes. `assets/tower-manifest.json` lists each
object's Roblox mesh ID, bounds and material, and the builder creates them from
that, so there is nothing to import by hand. To change one:

1. Edit its script in `assets/blender/` and run `blender -b -P <Id>.py`. The GLB
   and a JSON sidecar go to `studio/uploads/`, which Git ignores.
2. Upload the GLB as a Model through Open Cloud (see AGENTS.md). Uploads are
   permanent.
3. Load the model once in Studio to read its mesh IDs, then update the manifest
   and run `gen_luau.py`. Roblox stores the meshes turned 180° about the vertical
   axis; the builder turns them back.

The generated modules come from `tools/campus/`: `digitize.py` traces the
architects' plan, `terrain.py` grades the ground and roads, `gen_site.py` writes
the Luau, and `gen_luau.py assets/tower-manifest.json
src/Server/WorldBuild/CampusData.luau` writes mesh IDs, bounds and colours. The first two need
reference files that aren't in this repo.

Ground data: Copernicus DEM GLO-30, © DLR e.V. 2010–2014 and © Airbus Defence
and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and
ESA; all rights reserved. Roads and building outlines: © OpenStreetMap
contributors, ODbL.

## Alternative two-way workflow

[Script Sync](https://create.roblox.com/docs/scripting/sync) links a local
place to your checkout in both directions. Connect once for each local place.

1. Open the saved working place. Create any missing folders from the table.
2. In Explorer, select the three folders together, right-click, and choose
   **Script Sync → Sync Selected Instances to…**. Choose the checkout's `src`
   directory. For individual folders, use **Sync with Directory…** and select
   the matching directory in the table.
3. Review any conflicts. For a new empty place, choose **Keep Disk** to import
   the checked-out scripts. Back up existing Studio edits before replacing them.
4. Check **Script Sync → Reveal in Finder** (or **Reveal in Explorer**) for
   each folder. Make a small edit and confirm it appears in both copies.

Disconnect Rojo before enabling Script Sync for the same folders. Review changes
with `git status` and `git diff` before committing. Building and syncing are
separate from pushing to GitHub and publishing to Roblox.
