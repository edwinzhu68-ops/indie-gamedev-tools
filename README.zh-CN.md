# indie-gamedev-tools

在 Windows 上做游戏时用的五个命令行小工具。每个目录都能单独用，需要哪个拷哪个。

[English](README.md)

| 工具 | 做什么 | 要装什么 |
|---|---|---|
| [unity-ref-check](unity-ref-check/README.zh-CN.md) | 不开编辑器，查 Unity 工程或 git 分支里的断引用 | Python、git |
| [steam-delta-estimate](steam-delta-estimate/README.zh-CN.md) | 估算在 Steam 更新版本时玩家要下载多少 | Python、numpy |
| [blender-queue](blender-queue/README.zh-CN.md) | 一台机器共用一条渲染队，空闲内存够了才开 | Windows、PowerShell 7、Blender |
| [mute-only](mute-only/README.zh-CN.md) | 只静你指定的程序，不动系统音量 | Windows |
| [remote-mem-queue](remote-mem-queue/README.zh-CN.md) | 等另一台机器空闲内存够了，再用 ssh 在上面跑命令 | 两边都是 Windows，Python、ssh |

每个目录里有自己的说明，写了最短的命令和已知做不到的事。

代码由 Claude（人工智能模型）编写，没有和网上的代码比对过。

许可：[MIT](LICENSE)
