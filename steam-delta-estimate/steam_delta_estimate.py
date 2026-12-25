# SPDX-License-Identifier: MIT
"""Estimate how much a player would download when a build is updated on Steam.

Steam cuts files into chunks of about 1 MB and skips chunks the player already has.
This script compares two local build folders and prints two estimates:

  sliding chunks  Index the old build in 1 MB chunks, then slide byte by byte over the new
                  files looking for them (the idea published with rsync). Finds data that moved.
  fixed chunks    Compare chunks at whole 1 MB offsets only. Misses data that moved, but can
                  match the short last chunk of a file. Either number can be the smaller one.

Neither has been compared with the size Steam actually reports.
"zlib" is the new data compressed in 1 MB pieces with zlib, for reference only.

  python steam_delta_estimate.py OLD_BUILD NEW_BUILD [--top 20] [--no-compress]
  python steam_delta_estimate.py --single BUILD      size on disk and zlib size of one build
"""
import argparse
import hashlib
import mmap
import os
import sys
import zlib

import numpy as np

W = 1024 * 1024
SEGMENT = 16 * W
MB = W
MULT = np.int64(2654435761)


def list_files(root):
    found = {}
    for folder, _, files in os.walk(root):
        for f in files:
            p = os.path.join(folder, f)
            found[os.path.relpath(p, root).replace('\\', '/')] = p
    return found


def open_map(p):
    n = os.path.getsize(p)
    if n == 0:
        return None, b'', 0
    f = open(p, 'rb')
    m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    f.close()
    return m, m, n


def weak_hash(x):
    # x: one 1 MB chunk (uint8 array). Same key as the sliding version in find_chunks.
    v = x.astype(np.int64)
    a = v.sum()
    s = (v * np.arange(len(v), dtype=np.int64)).sum()
    return np.int64(s) * MULT + np.int64(a)


def index_old(old_files):
    weak = {}         # weak key -> {sha1}
    fixed = set()     # sha1 of every chunk at a whole 1 MB offset (including the short last one)
    whole = set()     # sha1 of whole files
    by_name = {}      # relative path -> (size, sha1)
    for rel, p in old_files.items():
        m, buf, n = open_map(p)
        full = hashlib.sha1()
        arr = np.frombuffer(buf, dtype=np.uint8) if n else None
        for off in range(0, n, W):
            chunk = buf[off:off + W]
            full.update(chunk)
            h = hashlib.sha1(chunk).digest()
            fixed.add(h)
            if len(chunk) == W:
                with np.errstate(over='ignore'):
                    k = int(weak_hash(arr[off:off + W]))
                weak.setdefault(k, set()).add(h)
        d = full.digest()
        whole.add(d)
        by_name[rel] = (n, d)
        if m is not None:
            del arr
            m.close()
    return weak, fixed, whole, by_name


def find_chunks(arr, n, weak, keys):
    """Ranges [(start, end)] of the new file that exist in the old build (greedy, no overlap)."""
    used = []
    last_end = 0
    last_start = n - W
    with np.errstate(over='ignore'):
        for s0 in range(0, last_start + 1, SEGMENT):
            s1 = min(s0 + SEGMENT, last_start + 1)    # start positions handled in this pass: [s0, s1)
            x = arr[s0:s1 - 1 + W].astype(np.int64)
            A = np.empty(len(x) + 1, dtype=np.int64); A[0] = 0; np.cumsum(x, out=A[1:])
            x *= np.arange(len(x), dtype=np.int64)
            B = np.empty(len(x) + 1, dtype=np.int64); B[0] = 0; np.cumsum(x, out=B[1:])
            del x
            cnt = s1 - s0
            a = A[W:W + cnt] - A[:cnt]
            s = B[W:W + cnt] - B[:cnt]
            del A, B
            s -= np.arange(cnt, dtype=np.int64) * a
            k = s * MULT + a
            del s, a
            idx = np.searchsorted(keys, k)
            idx[idx >= len(keys)] = 0
            for c in np.nonzero(keys[idx] == k)[0]:
                pos = s0 + int(c)
                if pos < last_end:
                    continue
                if hashlib.sha1(arr[pos:pos + W]).digest() in weak.get(int(k[c]), ()):
                    used.append((pos, pos + W))
                    last_end = pos + W
    return used


def zlib_size(buf, ranges):
    total = 0
    for a, b in ranges:
        for off in range(a, b, W):
            total += len(zlib.compress(bytes(buf[off:min(off + W, b)]), 6))
    return total


def estimate(old_root, new_root, top, compress):
    old = list_files(old_root)
    new = list_files(new_root)
    print(f'old build {old_root}: {len(old)} files; new build {new_root}: {len(new)} files', flush=True)
    weak, fixed, whole, by_name = index_old(old)
    keys = np.array(sorted(weak.keys()), dtype=np.int64)
    rows = []
    total = dict(size=0, sliding=0, fixed=0, chunks=0, zlib=0)
    for rel, p in sorted(new.items()):
        m, buf, n = open_map(p)
        full = hashlib.sha1()
        fixed_new = 0
        for off in range(0, n, W):
            chunk = buf[off:off + W]
            full.update(chunk)
            if hashlib.sha1(chunk).digest() not in fixed:
                fixed_new += len(chunk)
        d = full.digest()
        if d in whole:
            ranges = []
            fixed_new = 0
        elif n >= W and weak:
            arr = np.frombuffer(buf, dtype=np.uint8)
            used = find_chunks(arr, n, weak, keys)
            del arr
            ranges, prev = [], 0
            for a, b in used:
                if a > prev: ranges.append((prev, a))
                prev = b
            if prev < n: ranges.append((prev, n))
        else:
            ranges = [(0, n)]
        sliding_new = sum(b - a for a, b in ranges)
        chunks = sum(-(-(b - a) // W) for a, b in ranges)
        packed = zlib_size(buf, ranges) if compress and ranges else 0
        if m is not None:
            m.close()
        state = 'new' if rel not in by_name else ('same' if sliding_new == 0 and by_name[rel][1] == d else 'changed')
        rows.append((sliding_new, fixed_new, packed, n, state, rel))
        total['size'] += n; total['sliding'] += sliding_new; total['fixed'] += fixed_new; total['chunks'] += chunks; total['zlib'] += packed
    gone = [r for r in by_name if r not in new]
    changed = [r for r in rows if r[0] > 0]
    print(f'new build size {total["size"] / MB:.1f} MB; files with new data: {len(changed)}; files removed: {len(gone)}')
    print(f'sliding chunks: {total["sliding"] / MB:.1f} MB to download in about {total["chunks"]} chunks; zlib: '
          + (f'{total["zlib"] / MB:.1f} MB' if compress else 'not computed'))
    print(f'fixed chunks:   {total["fixed"] / MB:.1f} MB to download')
    print(f'\ntop {top} files\n   sliding MB   fixed MB       zlib MB    file MB  state    file')
    for sliding, fix, packed, n, state, rel in sorted(changed, reverse=True)[:top]:
        z = f'{packed / MB:.2f}' if compress else 'not computed'
        print(f'  {sliding / MB:11.2f} {fix / MB:10.2f} {z:>13} {n / MB:10.2f}  {state:<7}  {rel}')


def single(root):
    files = list_files(root)
    size = packed = 0
    for p in files.values():
        m, buf, n = open_map(p)
        size += n
        packed += zlib_size(buf, [(0, n)]) if n else 0
        if m is not None:
            m.close()
    print(f'{root}: {len(files)} files, {size / MB:.1f} MB on disk, {packed / MB:.1f} MB with zlib in 1 MB pieces')


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('builds', nargs='+', help='OLD_BUILD NEW_BUILD, or one BUILD with --single')
    ap.add_argument('--single', action='store_true')
    ap.add_argument('--top', type=int, default=20)
    ap.add_argument('--no-compress', action='store_true')
    a = ap.parse_args()
    if len(a.builds) != (1 if a.single else 2):
        ap.error('give OLD_BUILD NEW_BUILD, or --single BUILD')
    for b in a.builds:
        if not os.path.isdir(b):
            ap.error(f'not a folder: {b}')
    if a.single:
        single(a.builds[0])
    else:
        estimate(a.builds[0], a.builds[1], a.top, not a.no_compress)


if __name__ == '__main__':
    main()
