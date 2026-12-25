# mute-only

Mutes only the programs you name, the same as clicking the speaker of one program in the Windows volume mixer. The system volume and all other programs stay as they are. Useful when game tests run in the background while you listen to something else.

[中文说明](README.zh-CN.md)

**Needs:** Windows. The compiler that comes with the .NET Framework 4 in Windows is enough.

## Build

In PowerShell, in this folder:

```
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo MuteOnly.cs
```

Add `/target:winexe` if you want no console window.

## Shortest command

```
.\MuteOnly.exe -Dir "path\to\test-builds"
```

This mutes every program whose .exe is inside that folder, including ones that start later, until you press Ctrl+C.

| Option | Meaning |
|---|---|
| `-Only 1234` | mute one process by its id, instead of `-Dir` |
| `-Parent 1234` | stop when that process exits |
| `-Seconds 60` | stop after this time |
| `-Log mute.txt` | write down what was muted |

## Known limits

- **It does not unmute.** Windows remembers the setting per program, so a program that was muted can still be silent the next time you start it. To turn it back on, stop MuteOnly first (otherwise it mutes the program again), then use the volume mixer while the program is running.
- It checks about every 0.4 seconds, so the first moment of sound can be heard.
- It must run in the same desktop session as the programs, not as a service.
- Programs running as another user or with more rights may not be recognized: not tested.
- Whether a recording made by another program still has the sound: not tested.
