# indie-gamedev-tools

Five small command line tools from making games on Windows. Each folder works on its own: copy the one you need.

[中文说明](README.zh-CN.md)

| Tool | What it does | Needs |
|---|---|---|
| [unity-ref-check](unity-ref-check/) | Finds broken references in a Unity project or git branch, without opening the editor | Python, git |
| [steam-delta-estimate](steam-delta-estimate/) | Estimates how much players download when you update a build on Steam | Python, numpy |
| [blender-queue](blender-queue/) | One render queue per machine, starts jobs when there is enough free memory | Windows, PowerShell 7, Blender |
| [mute-only](mute-only/) | Mutes only the programs you name, not the whole system | Windows |
| [remote-mem-queue](remote-mem-queue/) | Runs a command over ssh once the other machine has enough free memory | Windows on both ends, Python, ssh |

Every folder has its own README with the shortest command and the known limits.

This code was written by Claude (an AI model). It has not been compared with code published online.

License: [MIT](LICENSE)
