# IFM

Build a Roblox place directly from this checkout. The build includes the Luau
sources, a baseplate, and a spawn location. It runs without Studio or a plugin.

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
| `make watch` | Rebuilds that file on source changes. Reopen it to see changes in Studio. |
| `make studio-diff` | Compares the working tree's scripts with the last saved local `IFM.rbxl`. Use `PLACE=path/to/file.rbxl` for another file. |

**Keep hand-built worlds outside `build/`.** Builds replace the generated file.
Use **Save to File As** to keep a separate local place such as `IFM.rbxl` in
the repo root. Git ignores place files. Back up world edits separately.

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

## Optional live editing in Studio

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

Use only one live sync tool per folder. If you use the Rojo plugin with
`rojo serve`, disconnect Script Sync on those folders first. Review changes
with `git status` and `git diff` before committing. Building and syncing are
separate from pushing to GitHub and publishing to Roblox.
