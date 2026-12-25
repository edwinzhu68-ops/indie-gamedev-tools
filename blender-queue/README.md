# blender-queue

One Blender render queue for the whole machine, for when several projects or scripts want to render at the same time. A job starts when a slot is open and there is enough free memory. Submitting writes a small file; only one hidden process does the waiting.

[中文说明](README.zh-CN.md)

**Needs:** Windows, PowerShell 7 (`pwsh`), Blender.

## Setup

Copy `config.example.json` to `config.json` in the same folder and edit it:

| Setting | Meaning |
|---|---|
| `BlenderExe` | full path of blender.exe |
| `QueueDir` | folder for tickets and output. Everybody who uses the same folder shares one queue |
| `MaxParallel` | how many jobs may run at once |
| `ReserveGB` | memory to leave free. A job starts when free memory is at least this plus its own `-GB` |
| `SettleSeconds` | how long to wait after starting a job before looking at the next one, so it can take its memory first |
| `CyclesDevice` | `OPTIX`, `CUDA`, `HIP`, `ONEAPI` or `CPU` to force Cycles onto that device; empty leaves it to your script |

The numbers in the example are only a starting point.

If PowerShell refuses to run the script because it was downloaded, run `Unblock-File blender_queue.ps1` once.

## Shortest command

```
pwsh -File blender_queue.ps1 -P render.py -GB 1.5
```

`render.py` is a normal Blender Python script; `-GB` is roughly how much memory it needs. The command waits, shows the last 40 lines of the output and returns the exit code of Blender.

Add `-Blend scene.blend` to open a file first, and `-Rest "--frame 12"` to pass arguments to your script (after `--`).

Submit now and wait later:

```
pwsh -File blender_queue.ps1 -P render.py -GB 1.5 -NoWait
pwsh -File blender_queue.ps1 -Wait TICKET,TICKET
```

`TICKET` is the ticket number that the first command prints. The output is in `<ticket>.log` and `<ticket>.err`; `<ticket>.done` appears at the end and holds the exit code. To cancel a job that has not started, delete `<ticket>.ticket`.

## Known limits

- This version was only tested with a stand-in program, not with a real Blender.
- It looks at free system memory only, not at video memory or how busy the processor is.
- `-GB` is your own estimate. Nothing stops a job that uses more.
- If small jobs keep coming, a big one can wait for a long time.
- Jobs start with `--factory-startup`, so your add-ons and preferences are not loaded.
- `CyclesDevice` uses an internal Blender function that may change between versions.
- The runner leaves after about a minute without work. A `-NoWait` job submitted in the last few seconds before that stays in the queue until the next command starts a runner.
- If the runner is killed, its jobs are marked `interrupted, submit again` by the next runner, but Blender processes that were already running keep running.
- `-Wait` with a wrong ticket number waits forever.
- Files of this queue older than two days are deleted, including tickets that never started. Give the queue a new, empty folder.
