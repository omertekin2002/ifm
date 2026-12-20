# IFM

Roblox Studio project using built-in [Script Sync](https://create.roblox.com/docs/scripting/sync).
Git tracks the Luau files under `src/`. Save the world, terrain, models, and UI
separately in Studio. Local place files and Studio lock files are ignored.

| Folder in Studio Explorer | Directory in this checkout | Purpose |
| --- | --- | --- |
| `ServerScriptService > Server` | `src/Server` | Server-only logic |
| `ReplicatedStorage > Client` | `src/Client` | Client entry point and modules |
| `ReplicatedStorage > Shared` | `src/Shared` | Modules used by both sides |

## Connect a checkout

1. Open your local `IFM.rbxl` in Studio. For a fresh clone, start with a Baseplate,
   save it locally, and create the three **Folder** instances shown above.
2. In Explorer, select all three folders together. Right-click the selection,
   open **Script Sync**, and choose **Sync Selected Instances to…**. Select
   the checkout's `src` directory as their common parent.
3. If Studio asks about conflicts, review the changes. For an empty place,
   choose **Keep Disk** to load the checked-out scripts. Back up any existing
   Studio edits before replacing them.
4. Start a playtest. The starter scripts print `[IFM] Server ready` and
   `[IFM] Client ready` in **Output**. These messages only appear in Studio.

## Working on the game

Edit in Studio or on disk. Script Sync maps `*.server.luau` and `*.client.luau`
to scripts with the corresponding run context. Use plain `*.luau` for modules.
Keep server-only code in `Server` because clients can read ReplicatedStorage.

Check `git status` and `git diff` before committing. Syncing files doesn't
commit, push, or publish the place. This repository is public, so keep
credentials and private data out of all scripts.
