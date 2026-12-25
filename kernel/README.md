# The kernel

Texts in rows, one behind the other, make one module:

```
sh kernel/make.sh CANARY OUT.canary
```

`CANARY` is the command of Canary from its branch `compiled` (at least `023aed6`): named numbers, several files and some of what the scout finds came for this kernel. It takes about 10 seconds and says what each function promises.

| File | What is in it |
|---|---|
| [`layout.txt`](layout.txt) | where everything is, and what the gate does for the kernel |
| [`frames.txt`](frames.txt), [`own.txt`](own.txt) | free frames, page tables, and who may use which memory |
| [`memory.txt`](memory.txt) | memory of a process: getting, reading, writing, copying |
| [`process.txt`](process.txt) | queues, and who runs next |
| [`sheets.txt`](sheets.txt), [`lend.txt`](lend.txt) | memory that two can see |
| [`message.txt`](message.txt) | messages |
| [`say.txt`](say.txt) | what the kernel says |
| [`sha.txt`](sha.txt), [`journal.txt`](journal.txt) | the journal and its checksums |
| [`stalls.txt`](stalls.txt), [`rooms.txt`](rooms.txt) | grants and `commit`; opening, halting and closing stalls |
| [`begin.txt`](begin.txt), [`end.txt`](end.txt) | how processes begin, with the receiver, and how they end |
| [`random.txt`](random.txt) | random numbers |
| [`devices.txt`](devices.txt) | ports, interrupts and memory of devices |
| [`power.txt`](power.txt) | what a program can ask for |
| [`event.txt`](event.txt), [`boot.txt`](boot.txt) | the way in, and the start |
| [`doors.txt`](doors.txt) | the copying that the gate calls |

208 functions. The checker accepted each, and each always ends; `make.sh` refuses a module where that is not so. That says that none reaches memory it was not given and that all return. The tables that keep programs apart are part of the memory the kernel was given, so that they are right rests on the decisions and on the tests, and not on the checker. That the doors of the gate come back is a promise of the gate (`layout.txt` says for which two it does not hold). **It does not say that a decision is right.** For that there are [tests](../tests/README.md).
