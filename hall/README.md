# The hall: functions in Canary that all programs share

A program in Humboldt says `host(5, "crc32", table, bytes, before)` and gets the answer of a function that is written in Canary. The kernel has nothing to do with it: the functions lie in the memory of every program, the same pages for all, which can be run and read and never changed. A call takes a tenth of the time of a question to the kernel.

| | |
|---|---|
| `*.txt` | the functions, in rows. The checker of Canary has to show of each that it stays inside the memory it is given, and that it ends |
| [`hall.s`](hall.s) | the border. It keeps what the checker took as given: a number fits its kind, bytes are whole elements at a multiple of their size, there are as many as the function is told, and what it changes lies in no other value. Whoever calls wrongly ends, with the reason the language has for it |
| [`make.sh`](make.sh) | puts all of them into one module, and into a humboldt command, `hall.humboldt`. The image takes them out of that (`build.txt`), and the tests run in it without the system |

A function can take up to three values: numbers, and bytes together with how many there are. It must need nothing else of them. Those that do not fit are for the others in the hall only; `make.sh` says which.

How it gets there: the kernel finds the part called `hall` when it starts, and shows its pages at one place in every process (`hall_ready` in `kernel/boot.txt`). The way out of a program looks whether the first value is a name (`EXITS` in `gate/gate.s`).

**Tried by** `tests/hall.sh`: 1,400 results against the versions in Humboldt that were there before, 2,000 calls in the middle of other work, and 22 wrong calls. The model of the kernel knows the shared pages, and notices if they could be changed or went away with a process.

**What is not shown:** that a function computes the right thing. The checker says nothing about that. Each has its own test against something that was not made here.
