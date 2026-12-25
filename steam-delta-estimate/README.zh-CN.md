# steam-delta-estimate

比较硬盘上的两个版本目录，估算 Steam 从旧版更新到新版时玩家要下载多少。不连 Steam，不需要账号。

[English](README.md)

**要装：** Python 3.8 或更新，加 numpy（`pip install numpy`）。

## 最短的命令

```
python steam_delta_estimate.py path/to/old-build path/to/new-build
```

只看首次安装的大小：

```
python steam_delta_estimate.py --single path/to/build
```

`--top 50` 多列一些文件。`--no-compress` 不算 zlib 压缩后的大小，会快一些。

## 数字是什么意思

Steam 把文件切成约 1MB 的块，玩家已经有的块不用再下。

- **sliding chunks（整块滑动估算）：** 旧版按 1MB 切块，再在新文件里逐字节滑动去找这些块。思路来自 rsync 公开的滑动找块。数据挪了位置也认得出。
- **fixed chunks（固定对齐估算）：** 只比较 1MB 整数位置上的块。挪了位置的认不出，但能认出文件末尾不满 1MB 的那一块。它不是上限，有时反而更小。
- **zlib：** 新数据按 1MB 一段用 zlib 压缩后的大小，作参考。

## 已知做不到的

- **两个数都没有和 Steam 显示的实际下载量对过。** 适合用来比较不同版本、找出是哪些文件让更新变大，不要当成对玩家的承诺。
- 不满 1MB 的文件只要有改动就整个算新的。例外：固定对齐估算可能把它和别的文件的末尾块对上。
- 没有还原 Steam 自己的压缩方式。
- 大版本上的内存占用和速度：没量过。
