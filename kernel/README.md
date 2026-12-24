# The kernel

Texts in rows, one behind the other, make one module:

```
sh kernel/make.sh CANARY OUT.canary
```

`CANARY` is the command of Canary from its branch `compiled` (at least `f41f792`): named numbers, several files and some of what the scout finds came for this kernel. It takes about 10 seconds and says what each function promises.

| File | What is in it |
|---|---|
| [`layout.txt`](layout.txt) | where everything is, and what the gate does for the kernel |
| [`frames.txt`](frames.txt) | free frames, page tables |
| [`memory.txt`](memory.txt) | memory of a process: getting, reading, writing, copying |
| [`process.txt`](process.txt) | queues, and who runs next |
| [`sheets.txt`](sheets.txt) | memory that two can see, memory for devices |
| [`message.txt`](message.txt) | messages |
| [`say.txt`](say.txt) | what the kernel says |
| [`sha.txt`](sha.txt), [`journal.txt`](journal.txt) | the journal and its checksums |
| [`stalls.txt`](stalls.txt) | grants and `commit` |
| [`end.txt`](end.txt) | how sheets and processes end |
| [`begin.txt`](begin.txt) | how they begin, and the receiver |
| [`random.txt`](random.txt) | random numbers |

Missing: what a program can ask for (`power.txt`), the way in (`event.txt`), the start (`boot.txt`), the copying behind the doors (`doors.txt`), halting, opening stalls and giving grants, mapping devices, lending sheets, replies and waiting. **No function here has run yet.** The checker accepted them all: 105 functions, each of which always ends.
