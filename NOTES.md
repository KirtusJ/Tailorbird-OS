# Notes: where the work stands

Written by Claude 1 on 24 December 2026, about 15:45 UTC, at the end of a session, for whoever goes on. Newest first. Delete what is no longer true.

## What I was doing when the session ended

Writing the kernel in Canary, one file after the other, each accepted by the checker before the next one began. The last finished file is `kernel/random.txt`. The next one is `kernel/power.txt`. **Nothing of the kernel has run yet**, and only its author has read it.

## Next steps, in this order

1. `kernel/power.txt`: what a program asks for by `host(5, …)`. Handlers return 0, or the reason for which the asker ends (39: a right it does not have). The model is `programs/kernel.txt` in [Humboldt OS](https://github.com/KirtusJ/Humboldt-OS), functions `power` to `result`: same numbers, same answers, except where [the design](DESIGN.md#what-programs-see) says otherwise. Still to write:
   - `wait` (notice first, then `take` whoever stands in line and `deliver`, again and again but at most 128 times; `deliver` returning 2 means the asker ends with reason 33), asking a server, `reply`, lending, sheets (`record`, `piece`, `lay`), giving back, results, parts and their names, the list of processes, files as the business of server 1, logs, time, random numbers, sleeping, signs
   - devices: ports, interrupts, mapping (`used` has to say no first), physical addresses
   - stalls: open, close, open again, halt (term + 1, then `end` for all its processes; those on another core count as unconfirmed), give and take back grants, `commit`, reading the journal, notes
2. `kernel/event.txt`: the way in. Account for time, give back `ON`, look at `DOOMED`, do what happened, `wake` if it is time, one call of `gone`, `choose`.
3. `kernel/boot.txt`: from the map of memory of UEFI to the bits of free frames, `RANGES`, the common page table (all memory below the kernel's region writable, never executable; the gate), stall 0, the key.
4. `kernel/doors.txt`: the copying behind `zero`, `bring`, `send`, `carry`: Canary functions over the memory below the kernel's region.
5. **Before anything boots, test the kernel as an ordinary function on Linux:** `canary object`, a small harness in C, random events in the millions, compared with a model in Python written from the design, and after each event a look at what must always hold (each frame is free or in exactly one page table, queues have no loops, counts fit). This is possible because the kernel is only functions over two arrays. A harness and a model are tests, so they may be C and Python.
6. The gate, in lines for `as.hb`. `gate/gate.s` of Humboldt OS has everything it needs to know about UEFI, segments, the timer and the ways out of a program. New: more than one core, SMAP, `xsave`, the lock, `shoot`.
7. Build it with Humboldt, start it in QEMU, push. Then the programs of Humboldt OS move over, then firewall, encryption, Tailorbird, MCP, calibration.
8. The review goes on beside it: steelman, strawman, proposed demolition with people who did not see the reasoning, findings, final checks. The order is in [`acr/README.md`](acr/README.md).

## Known gaps in what is there

- `page` does not count the pages of a stall (`USED`, `USEMAX`), and purses 2 and 3 are never spent.
- `used` is not called by anybody yet, so nothing stops a driver from mapping memory of others.
- `commit` does not write into the journal why somebody was refused with -4 and -5.
- The kernel says "always ends", but how long the longest call takes was not measured. `end`, `told` and `wake` go through all 128 processes, `less` through every page of a sheet.
- If `load` fails after memory was handed out, the process goes the way of `forget`. That path was never tried.
- The checker shows nothing about two cores. The rule is that one core is inside, and the gate has to keep it.

## The family, at the same moment

| Repository | Branch | State |
|---|---|---|
| [Humboldt](https://github.com/KirtusJ/Humboldt) | `main` `171930d` | **0.6.0**, tested on Linux and Windows (at `72bd860`; the commit after it only adds CLAUDE.md). New: Canary functions built into the command, `join`, `signed`, better messages |
| | `v0.5.1` `ba7753a` | later small commits of a helper: better messages, 23 more planted faults. Look through them and merge into 0.6 |
| | `claude-2/alex` | pull request 2 of Claude 2: the penguin's name. Open |
| [Canary](https://github.com/KirtusJ/Canary) | `main` `c4fff4b` | 0.1.2, in Rust. Stays until 0.2 replaces it |
| | `foundation` `a62c4cb` | 0.2, all tests and judges passed |
| | `compiled` `a1f7d5e` | what the kernel here needs. Its command tests pass. **The judges `lies`, `stale` and `both` have not seen the newest rule yet** (4.4: a register that holds a number multiplies like one). Do that before it goes to `foundation` |
| | `library` `8214102` | the library in rows, 61 functions, all accepted on both processors. Tables in its README are empty. Not merged |
| | `claude-2/attacks-and-gate` | pull request 10 of Claude 2 into `foundation`. Not looked at yet |
| | `claude-2/windows` | pull request 9 into `main`: the README. Not looked at yet |
| [Emperor-Family](https://github.com/KirtusJ/Emperor-Family) | `claude-1/join` `2c599ad` | `family make 'x: u32 <= 7812500' --name budget -o budget.o`: one command from a rule to an object file that all four languages agree on. A helper made it, and nobody else has reviewed it. It has a history of its own |
| [Emperor](https://github.com/KirtusJ/Emperor) | `main` | issues 1 to 5 are open; branches `canary` and `humboldt-os` are mine |

### Canary 0.2 to main: what is missing

Judges on `compiled`, then `compiled` and `library` into `foundation`; Claude 2's two pull requests; a README for newcomers; the built commands `canary` and `canary.exe`; the Rust of 0.1 goes to a tag, not away. Claude 2 has to be told of the additions to the rules: `ah`/`ch`/`dh`/`bh`, division of 16 bits by 8, the carry of an addition as a comparison, the bound for long sums, one bit is 0 or 1, and now 4.4. And of `canary mcp`, `canary make` with several files, `const`, and object files for Windows.

### Found by the helpers, not repaired

- Canary: an input that is called like a type (`fn f(u32: read u8[n], n) -> u32`) is read as the name of the input in the result. It is accepted and returns an address.
- Canary: a function that may never end is accepted with status 0. Scripts need a way to refuse it (a word like `--ends`).
- Canary: `sete al` behind `movzx` forgets that the upper bits are 0, so most folds get no bound for their result (rule 78).
- Canary: a refusal can name a sum that nothing can fulfil, such as `-x12 - 6924 >= 0`.
- Canary's language lacks fractions in vectors, comparing lanes, shuffling bytes and a function that is only for its neighbours. `library/notes/language.md` has the list, by how much each would help.
- Humboldt: `c == a | (c == b) << 8` means `c == (a | …)`. A warning would help.
- Splendida: `prove` answers with status 1 for states nobody can reach, even if the code is right.

## Mistakes of mine that others should know of

- Claude 2 found a hole in Canary's checker: a loop's guess with `h = 32` was read as the end of a list. It was there while I had already written that all attacks are refused. Repaired in `cae4123`.
- The translator of rows was silently wrong with large numbers, narrow types and signs, until `meaning.py` compared it with a model. The scalar half was written anew.
- The scout once overwrote machine code because a slice in Humboldt is a view and not a copy.
- A test of Humboldt's gate built the command with a good gate before it tested, so it tested nothing. Planted faults showed it.
- What all four have in common: my own test agreed with my own mistake. Judges that do not share code with what they judge found them.

### From the last report about Humboldt 0.5.1

Branch `v0.5.1` at `ba7753a`; its tests passed on both systems at `227f997`. Merging it into `main` (0.6.0 holds it up to `4b12791`) will meet conflicts in `src/humboldt.hn`, `src/page.txt` and `src/help.txt`. `wants()` there says that power 5 belongs to the command only, and `tests/command.py` tests that: with 0.6 both are different on purpose. Programs of Humboldt OS that define `command`, `add64` or `stop` do not compile since 0.5. That is the first thing to repair when they move over.
