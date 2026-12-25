# remote-mem-queue

Runs a command on another Windows machine over ssh, but waits in line until that machine has enough free memory. Useful when several scripts share one test machine.

[中文说明](README.zh-CN.md)

**Needs:** on your machine Windows, Python 3.8 or newer and `ssh`. The other machine must be Windows with an ssh server, and `ssh HOST` must log in with a key, without asking for a password.

## Shortest command

```
python remote_mem_queue.py --queue-dir queue --reserve-gb 2 my-test-pc 1.5 C:/path/to/tests.exe --all
```

This runs `C:/path/to/tests.exe --all` on `my-test-pc` as soon as it has 3.5 GB free: 1.5 GB for the job and 2 GB to spare. The output is passed through and the exit code is the one of your command.

- Use the same `--queue-dir` for every job, or they will not see each other. Give the queue a new, empty folder.
- Put the options before the host name. Everything after the memory size belongs to your command.
- First come, first served. When the first in line does not fit, a smaller one that fits may go ahead, until the first one has waited 20 minutes. Change that with `--patience`.

## Known limits

- This version was only tested with a stand-in for ssh, not with a real remote machine.
- It looks at free memory only, not at how busy the processor or graphics card is.
- The memory size is your own estimate. Nothing stops a job that uses more.
- After starting a job it waits 3 seconds before the next one may look. A job that takes its memory more slowly than that can let too many start.
- All jobs must be submitted from the same Windows machine. The queue depends on Windows refusing to delete an open file, so it does not work on Linux or macOS.
- `ssh` joins the command with spaces. Arguments with spaces need extra quotes for the shell on the other side, and that shell also interprets characters such as `&`.
- If the connection cannot be made, it keeps trying until you stop it.
