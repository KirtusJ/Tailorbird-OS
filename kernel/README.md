# The kernel

Texts in rows, one behind the other, make one module:

```
sh kernel/make.sh "$PWD/canary.made" "$PWD/kernel.canary"
```

Use the Canary revision pinned in the [check workflow](../.github/workflows/check.yml). The script accepts absolute paths for the compiler and output module. It prints the report for every function.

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

Canary accepted all 209 functions and reported termination under its model. The [shell check](check.sh) requires a complete report. The checker reasons about access to the memory each function is given. Choices within that memory, such as the contents of process isolation tables, still need [tests](../tests/README.md). The gate must honor the return contracts in [layout.txt](layout.txt).

The [builder](../build.txt) checks the complete module against its reviewed SHA-256 digest before copying code into the gate. The [review procedure](../acr/2.0/Primary/G5/README.md) also checks for vector instructions and verifies the assembled hall. Rebuild the inputs and review the proposed digests together whenever either module changes.
