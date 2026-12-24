# Tests

Tests may use other languages than the system, and share no code with what they judge.

| | |
|---|---|
| [`kernel/model.py`](kernel/model.py) | The kernel runs as ordinary functions on Linux. Pretended programs on three pretended cores ask for everything there is, and for nonsense, in random order. A model in Python, written from the design, says what should come of it: every answer, message, state, checksum of the journal. Every now and then it is counted whether each frame of memory is free or belongs to exactly one page |
| [`kernel/faults.py`](kernel/faults.py) | Puts 23 mistakes into copies of the kernel, one at a time. All of them have to be noticed |

`python3 kernel/model.py CANARY 200000 SEED`, with the command of Canary, Python and gcc.

**What it cannot find:** what I have wrong in both, since I wrote both. What two cores do at the same time. Whether a processor sees memory the way the harness does. What nobody thought of asking.

Found with it so far: the first free sheet and a fact about the machine had the same place, and a program could have made the kernel copy from the memory of a device.
