# steam-delta-estimate

Compares two build folders on your disk and estimates how much a player would download when Steam updates from one to the other. It does not connect to Steam and needs no account.

[中文说明](README.zh-CN.md)

**Needs:** Python 3.8 or newer and numpy (`pip install numpy`).

## Shortest command

```
python steam_delta_estimate.py path/to/old-build path/to/new-build
```

For the size of a first install:

```
python steam_delta_estimate.py --single path/to/build
```

`--top 50` lists more files. `--no-compress` skips the zlib size and is faster.

## What the numbers mean

Steam cuts files into chunks of about 1 MB and skips chunks the player already has.

- **sliding chunks:** cuts the old build into 1 MB chunks and slides over the new files byte by byte to find them. This is the publicly described idea behind rsync. It recognizes data that moved to another place.
- **fixed chunks:** compares chunks at whole 1 MB positions only. It misses data that moved, but it can match the short last chunk of a file. It is not an upper limit; sometimes it is the smaller number.
- **zlib:** the new data compressed with zlib in 1 MB pieces, for reference.

## Known limits

- **Neither number has been compared with the download size Steam reports.** Use them to compare builds and to find which files cause a large update, not as a promise to players.
- Files smaller than 1 MB count as new when anything in them changed. Exception: fixed chunks can match them against the last piece of another file.
- Steam's own compression is not reproduced.
- Memory use and speed on large builds: not measured.
