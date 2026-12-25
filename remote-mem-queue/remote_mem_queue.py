# SPDX-License-Identifier: MIT
"""Run a command on another Windows machine over ssh, once that machine has enough free memory.

First come, first served. When the first in line does not fit, smaller jobs behind it may go
ahead, until the first one has waited --patience minutes; after that nobody passes it.

  python remote_mem_queue.py --queue-dir DIR --reserve-gb N HOST NEED_GB COMMAND [ARGS ...]

HOST        ssh host name or alias; key login must already work (no password prompt)
NEED_GB     roughly how much memory the command needs
--reserve-gb  memory to leave free on HOST; the command starts when free >= NEED_GB + this
--queue-dir   folder on this machine for the waiting tickets; use the same one for every job
Output is passed through and the exit code is the exit code of the command.
"""
import argparse, os, re, subprocess, sys, time

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--queue-dir', required=True)
ap.add_argument('--reserve-gb', type=float, required=True)
ap.add_argument('--patience', type=float, default=20, help='minutes (default 20)')
ap.add_argument('host')
ap.add_argument('need_gb', type=float)
ap.add_argument('command', nargs=argparse.REMAINDER)
args = ap.parse_args()
if not args.command: ap.error('no command given')
host, need, reserve = args.host, args.need_gb, args.reserve_gb
queue = os.path.join(args.queue_dir, re.sub(r'[^\w.-]', '_', host))
os.makedirs(queue, exist_ok=True)
name = f'{time.time_ns():020d}_{os.getpid()}_{need:g}'
ticket = open(os.path.join(queue, name), 'w')  # stays open: Windows refuses to delete an open file, so a ticket that can be deleted is dead

def ahead():
    alive = []
    for f in sorted(os.listdir(queue)):
        if f >= name: break
        if not re.fullmatch(r'\d{20}_\d+_[\d.e+-]+', f): continue  # not one of our tickets
        try: os.remove(os.path.join(queue, f))
        except FileNotFoundError: pass
        except PermissionError: alive.append(f)
    return alive

def may_pass(front):  # the first in line writes "since when, how many GB are free" into its ticket; pass only if nobody ahead fits and we do
    try: since, free = map(float, open(os.path.join(queue, front[0])).read().split())
    except (OSError, ValueError): return False
    return time.time() - since < args.patience * 60 and free >= need + reserve and all(free < float(f.split('_')[2]) + reserve for f in front)

def free_gb():
    r = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', host, 'powershell -NoProfile -Command (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory'],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace')
    return int(r.stdout) / 1048576 if r.stdout.strip().isdigit() else None

first_since = None
try:
    while True:
        if not (front := ahead()) or may_pass(front):
            free = free_gb()
            if not front and free is not None:
                first_since = first_since or time.time()
                ticket.seek(0); ticket.write(f'{first_since:.0f} {free:6.1f}'); ticket.flush()
            if free is not None and free >= need + reserve: break
            print(f'{host}: ' + ('cannot connect' if free is None else f'{free:.1f} GB free, need {need:g}+{reserve:g} GB') + ', waiting...', file=sys.stderr, flush=True)
        time.sleep(5)
    job = subprocess.Popen(['ssh', '-o', 'BatchMode=yes', '-o', 'ServerAliveInterval=30', host, *args.command], stdin=subprocess.DEVNULL)
    try: job.wait(3)  # let it take its memory before the next one is allowed to look
    except subprocess.TimeoutExpired: pass
finally:
    ticket.close()
    try: os.remove(ticket.name)
    except OSError: pass
sys.exit(job.wait())
