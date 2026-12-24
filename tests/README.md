# Tests

Tests may use other languages than the system, and share no code with what they judge.

| | |
|---|---|
| [`kernel/model.py`](kernel/model.py) | The kernel runs as ordinary functions on Linux. Pretended programs on three pretended cores ask for everything there is, and for nonsense, in random order. A model in Python, written from the design, says what should come of it: every answer, message, state, checksum of the journal. Every now and then it is counted whether each frame of memory is free or belongs to exactly one page |
| [`kernel/faults.py`](kernel/faults.py) | Puts mistakes into copies of the kernel, one at a time. All of them have to be noticed |

`python3 kernel/model.py CANARY 200000 SEED`, with the command of Canary, Python and gcc.

**What it cannot find:** what I have wrong in both, since I wrote both. What two cores do at the same time. Whether a processor sees memory the way the harness does. What nobody thought of asking.

Found with it so far: the first free sheet and a fact about the machine had the same place, and a program could have made the kernel copy from the memory of a device.

## The whole system

These need QEMU, OVMF and Python with Pillow. `HUMBOLDT` is the command, `KERNEL` the finished `kernel.canary`.

| | |
|---|---|
| [`vm.py`](vm.py) | an emulated computer that is used from outside: keys, mouse, pictures |
| `hostile.sh HUMBOLDT KERNEL` | 66 ways out of a stall, and 15 to more than an ordinary program may ([`intruder.txt`](programs/intruder.txt)). It counts whether all of them were tried, and whether a part of the system stopped |
| `image_with.sh HUMBOLDT KERNEL tests/programs/mcp_door.txt OUT`, then `mcp_.py OUT` | the MCP server, asked from outside: 61 questions, among them damaged ones, wrong tokens and names of files elsewhere |
| `network_wall.py IMAGE` | a knock at a closed port gets no answer |
| [`model_server.py`](model_server.py) | a stand-in for a model. It answers from files, breaks off, or never ends |

## Parts of it, without an emulator

| | |
|---|---|
| `wall.py [ROUNDS] [SEED]` | the rules of the firewall against a second reading of them |
| `shelf/run.sh HUMBOLDT [ROUNDS] [SEED]` | the file system, with a disk that the test plays: writes that were not made safe get lost, arrive in part or in another order, and some disks refuse. Needs Rust |
| `json_.py [RUNS] [SEED]` | the reader for JSON against the one of Python. It takes a few damaged numbers that Python refuses, such as 01 |

`desk.py`, `fat.py`, `lossy.py`, `pages.py`, `sources.py` and the folders `tls` and `web` come from Humboldt OS. **They were not adapted yet and have not run here.**
