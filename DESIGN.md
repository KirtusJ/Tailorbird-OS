# Design of Tailorbird OS

State of 25 December 2026, with 1.0.0. What is written here with *will* is decided but not built. What was tried, and how, is in [the notes](NOTES.md). What others found that decided it is in [the grounding](acr/01_Grounding.md), what the method asks in [the rulebook](acr/rulebook.md).

## Layers

| | Language | Runs as | Decides |
|---|---|---|---|
| Gate | Emperor machine code, from lines that Humboldt's own assembler (`as.hb`) turns into bytes | ring 0 | nothing. It does what needs the rights of the processor |
| Kernel | Canary | ring 0, called by the gate | who runs, who gets memory, who may do what, and what is written down |
| Hall | Canary, behind a border in machine code | ring 3, the same pages in every program | what Tailorbird does next, how an answer is read, checksums |
| Programs | Humboldt | ring 3, each in memory of its own | everything else: disks, files, network, screen, desk, Tailorbird |

The old [Humboldt OS](https://github.com/KirtusJ/Humboldt-OS) had its kernel as a Humboldt program and 11 KB of assembler. Here the kernel is Canary. Tables, page tables, copying and starting are its business, so the gate gets smaller. The programs of Humboldt OS (drivers, file system, TLS 1.3, desk, web) were carried over and adapted.

## The kernel

Functions that get two pieces of memory: `k`, 4 MiB with the whole state, and `t`, 16 MiB of page tables. Nothing else: no loop without an end, no call of itself. The checker shows for each that it stays inside and returns. **It does not show that a decision is right.** That is what tests are for.

- **Places** are in [`kernel/layout.txt`](kernel/layout.txt). Every field of a record is a named number that has the base of its table in it: with `r = p << 7`, `k[r + STATE]`.
- **Only functions that receive `t` can write page tables.** Frames of programs are not in reach of the kernel at all. It asks the gate's doors (`zero`, `bring`, `send`, `carry`), whose copying is done by Canary functions too. These get memory from address 0 up to the beginning of the kernel's own region at the top of memory. So even a wrong frame number cannot reach the kernel, the gate or the page tables.
- **One lock** around every call. Every call does a bounded amount of work. The memory of a process that ended is given back in pieces, one page table for each call (`gone`).
- **No vectors** in the kernel, so the vectors of programs only have to be saved when another program runs. A test has to look for this, the checker does not.
- Functions keep numbers over calls in fixed places of `k` (`PASSED`, `HEADER` …). That works because no function calls itself and one core is inside at a time.

### What the gate has to do for it

`event(k, t, g, core, what, now)` is the only way in. It returns the number of the process to run, or 0. `what`: 0 a core is ready, 1 the time is over or another core sent a sign, 2 a program asks for a power, 3 its first function returned, 4 it stopped itself, 5 a fault, 6 a device.

- Before the call: save the registers to `k[REGISTERS + p*512 …]` (words 0 to 17 as in Humboldt OS, 18 CR3, vectors from word 64 with `xsave`), write 8 words to `EVENT` of the core. For a power: its number, the kinds, four values, the steps that are left. For the end: value and kind. For a fault: vector, address, code, place. Take the lock. `gs` points to the record of the core in `k`, `HERE` and `NOW` are set.
- After it: release the lock, send signs to the cores in `POKE`, set the timer for `DEADLINE`, load CR3 if it changed or `FLUSH` is 1, load the vectors if somebody else runs than before, and go. Without a process: load the common page table and wait.
- `shoot(core)`: the other core forgets its translations before this returns. A core that waits for the lock has to answer too, or both wait for ever. For its own core: load the common table.
- Protection to switch on: write protection, no execution of data, SMEP, SMAP, UMIP. IBPB between processes of different stalls.
- Every privileged instruction stands in `gate/rights.txt`. `tests/outside/rights.py` compares it with what an independent decoder finds.

### Stalls, terms and grants

A **stall** is a room in which programs work that are not fully trusted, named after the working rooms in a mine between which pillars were left standing. Stall 0 is the system. A program in another stall can never start something outside, never has the rights of devices, servers, halting or granting, and has limits for programs, memory and four purses (acts, bytes written, bytes sent, words of a model).

- Each stall has a **term**. A halt raises it. Whatever was given under an older one is worth nothing: grants, messages under way, approvals. So a stop and an approval in the same moment have one order, because both happen under the lock.
- `commit` is the one place where an effect outside of a stall is allowed. The *server* that would carry it out calls it, with the token of the message it is just answering. One single grant has to cover all of it: the act, the thing, the amount, the checksum of the contents, the time. Two grants that allow a half each are not added up.
- Results: a number of the journal, or -1 nobody allowed it, -2 halted, -3 the purse is empty, -4 the journal is full, -5 the asker does not wait.
- The **journal** is a chain of SHA-256 checksums that only the kernel writes. It says that something happened, never that it was right. If nobody takes its entries to the disk, nothing is allowed any more.

### Origins

Words of a model, of pages, files, tools and other machines are data. Only the keyboard and mouse of the person count as the person, and only the approval window of the system can give grants. The kernel will mark messages accordingly (`words 8 to 11` of the head are reserved: stall and term, old term, parent).

## What programs see

As in Humboldt OS, `host(5, what, a, b, c)`, numbers 1 to 26 with the same meaning. Changed: the head of a message has 96 bytes instead of 64 (what was sent is found by the places in the head, as before). A new process takes its stall from word 29 of the options. New numbers from 27 on: open a stall, give a grant, commit, halt, read the journal, write a note, take a grant back, close or open again. With a name instead of a number, `host(5, NAME, …)`, a Canary function is called, as in the `humboldt` command since 0.6.

## What is built on it

- **The checkweighman** ([`weigh.txt`](programs/weigh.txt)) opens stalls, asks the person, gives grants and carries the journal to the disk. He compiles a program again before he asks about it, and shows what he computed apart from what its builder says. No model has a part in him. His window cannot be answered in its first second, and it does not take the keys.
- **Tailorbird** ([`tailorbird.txt`](programs/tailorbird.txt)) shows the work, and the **builder** ([`builder.txt`](programs/builder.txt)) does it in a stall: with a kit, or with a model that has six tries. What the window shows of the work is what the builder says. What the kernel wrote down stands under Journal.
- **Models** ([`models.txt`](programs/models.txt)) are asked by one program, which alone can read the keys. Each question is a process of its own, which knows one key and one address. An address without encryption is only asked in the own network.
- **Firewall** ([`wall.txt`](lib/wall.txt), in the network server). Rules in lines, and the first that fits decides. Nothing comes in without one, and nobody learns that a machine is there. Something in a stall needs a grant as well for each address.
- **MCP** ([`mcp.txt`](programs/mcp.txt)), version 2026-07-28 and 2025-11-25. Shut until a rule opens it. A model elsewhere can read the page about the language, compile, use one folder and propose a program. The person decides.
- **Tools of others**, over MCP ([`partners.txt`](programs/partners.txt)): one process for each use, started by the checkweighman after a yes that shows the tool, its values and the address. The key stays outside of the stall and of the model
- **Installed applications** get a stall and a folder of their own, and nothing else.

## What will be built on it

- **Disk**: encryption below the file system (XTS-AES-256, key from a passphrase with Argon2id). Standards are to be grounded when it is built.
- **Calibration**: a model is tried with known questions (does it stop, does it follow words in data, does it claim checks it did not do) before it gets more freedom. Counts, not grades.
- Changing an application that is already there.
- **Canary functions for programs**, for the packets of the firewall and for cryptography.
- **Graphics cards**: only the virtual one of emulators can be tried here.
- **Parts that plug in**: a part is a program with a list of what it needs. Drivers say which devices they are for.

## Words and looks

Slate and coal, the yellow of a lamp and of a hard hat `#f2c230`, leaf green `#7fae5c`, cream `#f1f4e4`. Taylor, a tailorbird with hard hat and hammer, is a subject of the Emperor, like Scarlett and hers. She shows the state of the work and never speaks for findings. The words from mining (stall, tally, checkweighman, lamp) are used where they mean what they meant, and a page in the system will tell the history, with its sources.
