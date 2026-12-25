# unity-ref-check

不开编辑器，查 Unity 工程里断掉的资源引用。只读不写。

[English](README.md)

**要装：** Python 3.8 或更新；`branch` 还要 git。工程要用文本格式保存资源（Asset Serialization = Force Text）。

## 最短的命令

查一条 git 分支改动的部分，不用切过去：

```
python unity_ref_check.py branch path/to/repo main my-branch
```

它看这条分支新增或改过的每个预制体，报出还指着“预制体里已经没有的物体”的引用。资源不在仓库根目录的 `Assets` 里时，加 `--assets 仓库内路径`。

## 另外两个命令

查硬盘上的整个工程（断掉的 guid、重复的 guid、缺少或多余的 .meta）：

```
python unity_ref_check.py scan --packages path/to/project/Library/PackageCache --packages path/to/editor/Data/Resources/PackageManager/BuiltInPackages path/to/project
```

不写 `--packages`，指向包的引用都会报成断的。屏幕上最多显示前 80 个问题，没有 .meta 的只给个数；加 `--out report.txt` 可以拿到全部。

列出一份资源要用到的所有文件，并标出另一个工程里已经有的：

```
python unity_ref_check.py deps path/to/project path/to/other-project Assets/Some.prefab
```

## 已知做不到的

- **`branch` 遇到嵌套预制体会误报。** 预制体里套着别的预制体时，里面那些物体不会列在文件里，指向它们的引用看起来就像断了。这种行会标 `MAYBE (nested prefab)`，单独计数。这类预制体里真断的也会标成这样，要到编辑器里核一下。
- `branch` 只看新增和改过的预制体，分支里整个删掉的预制体不报，用 `scan` 查。
- `branch` 只在 .prefab、.asset、.unity、.mat、.controller 里找，而且 fileID 和 guid 要在同一行才认得出。
- `scan` 只认 guid，不看文件内部的物体。Unity 会忽略的目录（如 `Samples~`）它也会查。
- 二进制资源不读。
- 查出断引用时退出码也是 0，要看输出。
- 大工程上的速度：没量过。
