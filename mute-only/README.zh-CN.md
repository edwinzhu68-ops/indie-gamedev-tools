# mute-only

只静你指定的程序，等于在 Windows 音量合成器里点掉那一个程序的喇叭。系统音量和别的程序都不动。适合一边后台跑游戏测试、一边听别的。

[English](README.md)

**要装：** 只要 Windows。用系统自带的 .NET Framework 4 编译器就能编。

## 编译

在这个目录里开 PowerShell：

```
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo MuteOnly.cs
```

不想要控制台窗口就加 `/target:winexe`。

## 最短的命令

```
.\MuteOnly.exe -Dir "path\to\test-builds"
```

凡是 .exe 在这个目录里的程序都会被静音，后来才开的也算，按 Ctrl+C 停。

| 参数 | 意思 |
|---|---|
| `-Only 1234` | 按进程号只静一个进程，代替 `-Dir` |
| `-Parent 1234` | 那个进程退出时跟着停 |
| `-Seconds 60` | 到时间就停 |
| `-Log mute.txt` | 记下静了哪些 |

## 已知做不到的

- **不会自动恢复声音。** Windows 按程序记住这个设置，静过的程序下次打开可能还是没声。要恢复，先停掉 MuteOnly（不然又会被静掉），再趁程序开着，到音量合成器里点回来。
- 大约每 0.4 秒看一次，刚出声的那一下可能听得到。
- 要和那些程序在同一个桌面会话里跑，不能当服务跑。
- 用别的用户或更高权限运行的程序认不认得出：没试过。
- 别的程序录音时还有没有声音：没试过。
