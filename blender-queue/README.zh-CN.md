# blender-queue

整台机器共用一条 Blender 渲染队，适合几个项目或脚本同时要渲染的情况。有空位、空闲内存也够时才开下一件。投活只写一个小文件，全机只有一个隐藏进程在等。

[English](README.md)

**要装：** Windows、PowerShell 7（`pwsh`）、Blender。

## 先设好

把 `config.example.json` 拷成同目录的 `config.json`，改这几项：

| 设置 | 意思 |
|---|---|
| `BlenderExe` | blender.exe 的完整路径 |
| `QueueDir` | 放单子和输出的目录。用同一个目录的就排同一条队 |
| `MaxParallel` | 最多同时跑几件 |
| `ReserveGB` | 要留出的内存。空闲内存不少于“这个数加这件活的 `-GB`”才开 |
| `SettleSeconds` | 开了一件后等多少秒再看下一件，让它先把内存占上 |
| `CyclesDevice` | 写 `OPTIX`、`CUDA`、`HIP`、`ONEAPI` 或 `CPU`，强制 Cycles 用这种设备；留空就由你的脚本决定 |

示例里的数字只是个起点。

PowerShell 因为脚本是下载来的而不让跑时，先执行一次 `Unblock-File blender_queue.ps1`。

## 最短的命令

```
pwsh -File blender_queue.ps1 -P render.py -GB 1.5
```

`render.py` 是普通的 Blender Python 脚本，`-GB` 是它大约要多少内存。命令会等到渲完，显示输出的最后 40 行，退出码和 Blender 的一样。

加 `-Blend scene.blend` 先打开一个文件，加 `-Rest "--frame 12"` 给脚本传参数（放在 `--` 后面）。

先投、以后再等：

```
pwsh -File blender_queue.ps1 -P render.py -GB 1.5 -NoWait
pwsh -File blender_queue.ps1 -Wait TICKET,TICKET
```

`TICKET` 是第一条命令打印出来的单号。输出在 `<单号>.log` 和 `<单号>.err`；跑完会出现 `<单号>.done`，里面是退出码。还没开始的活想取消，删掉 `<单号>.ticket`。

## 已知做不到的

- 这一版只用替身程序试过，没开过真 Blender。
- 只看系统空闲内存，不看显存，也不看处理器忙不忙。
- `-GB` 是你自己估的，超了也没人拦。
- 小活一直来的话，大活可能等很久。
- 用 `--factory-startup` 启动，不会加载你的插件和偏好设置。
- `CyclesDevice` 用的是 Blender 内部函数，换版本可能会变。
- 没活约一分钟后，隐藏进程会退出。恰好在退出前几秒用 `-NoWait` 投的活会留在队里，等下一条命令把进程拉起来才跑。
- 隐藏进程被杀掉时，它手上的活会被下一个进程标成 `interrupted, submit again`，但已经开着的 Blender 会继续跑。
- `-Wait` 写错单号会一直等下去。
- 这条队两天前的文件会被删掉，一直没轮到的单子也一样。队目录最好用新的空目录。
