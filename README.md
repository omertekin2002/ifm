# IFM

A Roblox recreation of the Istanbul Finance Center (İstanbul Finans Merkezi)
campus as built. Build a Roblox place directly from this checkout. The
headless build includes the Luau sources, a baseplate, and a spawn location.
It runs without Studio or a plugin. The campus world itself lives in a saved
place file and is generated with the [campus builder](#campus-builder).

**[Look around the model in your browser](https://omertekin2002.github.io/ifm/)**, without Roblox. See [Web page](#web-page).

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
| Meshes | `assets/models/<Name>.py` writes each model as a GLB in plain Python (numpy, shapely), without Blender. The files land in `studio/uploads/models/`, which Git ignores. |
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
| `Campus.luau` | Entry point: terrain, models, floor, spawn, lighting |
| `Models.luau` | Creates meshes, lettering, trees and the invisible floors and walls |
| `Ground.luau` | Writes the smooth terrain |
| `Trees.luau` | Clones the tree meshes |
| `Kit.luau` | Scale and small helpers |
| `ModelData/`, `TerrainData`, `CoverData`, `FloorData/`, `WallData/`, `TreeMeshes` | Generated; don't edit by hand |

Run it from the command bar or MCP `execute_luau` (about two minutes):

```lua
local wb = game.ServerScriptService.Server.WorldBuild:Clone()
print(require(wb.Campus).build())
```

Cloning the folder bypasses the `require` cache after Rojo syncs new source.
The builder replaces everything under `Workspace.IFC` and rewrites Terrain. Pass
`{ only = { BlockA = true } }` to rebuild single models by name, `Terrain`, or
`Floor`.

### Changing a model

1. Edit `assets/models/<Name>.py` and run it with a Python that has numpy,
   scipy, shapely and mapbox_earcut (on the laptop
   `~/.cache/ifm-dem/venv/bin/python`). `kit.py` is the toolkit. `view.py`
   renders the models from the camera of a reference photo.
2. Upload the GLB as a Model through Open Cloud (see AGENTS.md). Uploads are
   permanent. "Unknown Error" is usually temporary: upload the same file again.
3. Load the model once in Studio and print its mesh IDs in the format described
   in `tools/campus/read_mesh_ids.py`. Run that script on the Studio log, then
   `python3 -I tools/campus/gen_models.py`. `--status` lists models whose export
   no longer matches the upload.
4. Rebuild the model in Studio. Roblox stores the meshes turned 180° about the
   vertical axis; the builder turns them back.

Changes to lettering or trees need no upload, only steps 1 and 4 with
`gen_models.py` in between. Colours matched in Studio are in
`assets/looks.json`, which the web page uses too.

The restaurant Piaz in block K is the one building with an interior: `Piaz.py` (room, storefront,
terrace), `piaz_furniture.py` and the traced logo `piaz_logo.json`. `BlocksKL.py` leaves its two bays
open. A model can also carry lamps (`m.light`) and invisible boxes (`m.solid`, for ceilings and the shell
of a room); both exist only in Roblox and need no upload.

Trees are twelve uploaded meshes listed in `assets/tree-manifest.json`. To change
them, run `assets/blender/trees.py`, then `tools/campus/leaf_backs.py` (back faces)
and `tools/campus/leaf_textures.py` (leaf images), upload the results, update the
manifest and run `gen_trees.py assets/tree-manifest.json
src/Server/WorldBuild/TreeMeshes.luau`. The builder bakes each leaf texture once and
clones it. If it stops with a texture error, Roblox's upload limit was reached:
wait a minute and rebuild.

### Terrain and floor

These steps need reference files that aren't in this repo:

1. `terrain.py` grades the ground, and `assets/models/Roads.py --cap FILE`
   lowers it under the roads. The models stand on the result, `terrain.json`.
2. `terrain_cap.py` buries the terrain under all paving (`terrain-built.json`).
   Roblox draws distant terrain with coarse blocks that would stick out.
3. `landcover.py` finds grass, soil, paving, houses and trees of the wider city.
4. `gen_site.py` writes `TerrainData.luau` and `CoverData.luau`.
5. `make web-model` packs the model for the browser, and `make collision` works
   out from it what players stand on and bump into: `FloorData/` and
   `WallData/`, about 140,000 invisible boxes. It refuses to start while
   Studio is open: both together can use up a laptop's memory.

Roblox simplifies the collision shape of long meshes so much that players would
float or sink, so the drawn meshes don't collide. `collision.mjs` walks a
visitor over the drawn triangles instead, keeps the floors that can be reached
and puts thin walls where something drawn is in the way. It is exact on the
campus and coarser with distance (`ZONES`). The hollow space under the plaza is
closed. `collision.test.mjs` compares the result with the drawn model, too low
and too high, passed through and stopped by nothing. It also walks thousands of
kilometres over the generated boxes alone and counts how often somebody drops
through a drawn floor. It runs without Studio.

Repeat steps 2, 4 and 5 after changing a model people can walk up to.

### Moving around and cars

`src/Client` holds running and flying (`Movement`), the car menu (`Menu`), driving (`Driving`,
`CarSounds`) and all keys (`Controls`). `src/Shared/CarPhysics.luau` moves a car on four springs; the
driver's computer runs it. `src/Server/Vehicles.server.luau` hands out the cars. Names and handling are
in `src/Shared/Cars.luau`, and a car appears in the menu once its model is in the game.

Car models come from `assets/vehicles/*.py`, which write a body and one wheel to
`studio/uploads/vehicles`. Upload them like the other models, read their mesh IDs and run
`gen_models.py`; `build({ only = { Vehicles = true } })` puts them into `ReplicatedStorage`.

The 420i is changed from [2021 BMW 430i xDrive Coupé](https://sketchfab.com/3d-models/2021-bmw-430i-xdrive-coupe-4-series-3d507e8432494480b31bdc0dcdcf51d5)
by [Ddiaz Design](https://sketchfab.com/ddiaz-design), [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/):
repainted, simplified, badges removed. The same licence applies to the changed model, so it can't be used
commercially.

### Judging the look

Studio picks its graphics level by itself and can sit at 1 of 21 on the laptop,
which breaks thin window lines into dashes. For screenshots set
`settings().Rendering.EditQualityLevel = Enum.QualityLevel.Level21`, and
`Automatic` again afterwards.

### Data sources

- Terrain: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and ©
  Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the
  European Union and ESA; all rights reserved. The organisations in charge of
  the Copernicus programme by law or by delegation do not incur any liability
  for any use of the Copernicus WorldDEM-30.
- Roads and building outlines: © OpenStreetMap contributors, ODbL.
- Outlines of ordinary houses: Microsoft Global ML Building Footprints, ODbL.
- Tree heights: Meta and World Resources Institute, Global Canopy Height Maps,
  CC BY 4.0.

## Web page

`web/` shows the same model with [three.js](https://threejs.org/) on GitHub
Pages. It isn't a second model: `web/build/convert.py` reads the exports in
`studio/uploads/models`, the colours in `assets/looks.json`, the trees and the
terrain, and `web/build/pack.mjs` compresses them for the browser.

| Command | What it does |
| --- | --- |
| `make web` | Converts, packs and builds the page into `web/dist`. Steps whose files haven't changed are skipped; `FORCE=1` runs all |
| `make web-deploy` | The same, then publishes it by replacing the `gh-pages` branch |
| `cd web && npm test` | Runs all the tests below. `npm test walk drive` runs some of them. Complete output stays in `web/.test-logs`, so read that instead of running a test again |
| `cd web && node build/shoot.mjs OUT_DIR` | Opens the built page in Chromium, photographs every view and measures speed. `--phone` emulates a phone |
| `cd web && node build/test.mjs` | Checks the overview: controls, loading errors and phone gestures in the built page |
| `cd web && node build/walk.test.mjs` | Sends a few hundred people walking and flying through the model, without a browser |
| `cd web && node build/car.test.mjs` | Tests how the cars drive, crash and park, without a browser |
| `cd web && node build/explore.test.mjs` | Checks walking, flying and driving in the built page. `ONLY=desktop`, `phone`, `extra` or `drive` runs one part |

Run `make web-deploy` after changing a model. It needs the exports and terrain
files on the laptop, so GitHub can't build the page itself. Set `CHROMIUM` to a
browser binary if Playwright's own isn't installed. Views, starting spots for
walking and building names are in `web/src/places.js`.

People on foot collide with the drawn triangles themselves (`web/src/body.js`).
Loose plants and barrier
arms let them pass: see `SOFT` and `arms` in `web/build/convert.py`.

Cars on the page: `web/src/cars.js` lists them (`draft: true` keeps one back), `car.js` moves them,
`drive.js` draws them and `engine.js` makes the sound from a recorded loop (`build/engine_loop.py`). `pack.mjs` takes the models from
`studio/uploads/vehicles`. A car is only downloaded once somebody picks it.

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
