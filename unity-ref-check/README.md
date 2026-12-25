# unity-ref-check

Finds broken asset references in a Unity project without opening the editor. It only reads.

[中文说明](README.zh-CN.md)

**Needs:** Python 3.8 or newer. `branch` also needs git. The project must use text serialization (Unity: Asset Serialization = Force Text).

## Shortest command

Check what a git branch changed. No checkout needed:

```
python unity_ref_check.py branch path/to/repo main my-branch
```

It looks at every prefab the branch adds or changes, and reports each reference to an object that no longer exists inside that prefab. If your assets are not in `Assets` at the root of the repository, add `--assets path/inside/repo`.

## Other commands

Check the whole project on disk (missing guids, duplicate guids, missing or leftover .meta files):

```
python unity_ref_check.py scan --packages path/to/project/Library/PackageCache --packages path/to/editor/Data/Resources/PackageManager/BuiltInPackages path/to/project
```

Without `--packages`, every reference into a package is reported as missing. The console shows at most the first 80 problems, and assets without a .meta are only counted there; add `--out report.txt` to get everything.

List everything an asset needs, and which of those files another project already has:

```
python unity_ref_check.py deps path/to/project path/to/other-project Assets/Some.prefab
```

## Known limits

- **Nested prefabs give false alarms in `branch`.** A prefab that contains other prefabs does not list their inner objects, so a reference to one of those looks broken. These lines say `MAYBE (nested prefab)` and are counted separately. A real break in such a prefab also gets this label, so check them in the editor.
- `branch` only looks at prefabs that were added or changed. It does not report a prefab that the branch deleted; `scan` does.
- `branch` searches .prefab, .asset, .unity, .mat and .controller files, and only finds references whose fileID and guid are on the same line.
- `scan` only knows guids, not objects inside a file. It also looks inside folders Unity ignores (such as `Samples~`).
- Binary assets are not read.
- The exit code is 0 even when something is broken. Read the output.
- Speed on large projects: not measured.
