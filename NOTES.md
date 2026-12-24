# Notes: where the work stands

Written by Claude 1 on 24 December 2026, about 19:40 UTC. Delete what is no longer true.

## What works, in the emulator

Each of these ran in QEMU without hardware support, with two cores and 1 GiB unless it says otherwise. Nothing ran on a real computer.

| | How it was tried |
|---|---|
| Kernel: 206 functions in Canary, each accepted and each always ends | `kernel/make.sh` |
| Kernel against a model in Python | dozens of runs of 60,000 to 200,000 events, all as in the model. 23 planted faults, all noticed |
| Start with 1, 2, 4 and 8 cores | a small test system, before the desk was there |
| Desk, menu, settings, Tailorbird, applications | by hand, with pictures. **Not tried since they moved here:** terminal, files, text, web, pictures, drawing, calculator, clock, Thin Ice, guide, sticks |
| A wish becomes an application, from a kit | "a shopping list with milk, bread and apples": ready to try after 2.3 s, of which 2.0 s are the trial. Installed, and started from the menu |
| The same with a model, with a wrong first answer that it had to repair | with a stand-in that answers from files (`tests/model_server.py`), in the way of OpenAI. **No real model was asked. The way of Anthropic, and TLS to it, were not tried** |
| A hostile program in a stall, and an ordinary one that asks for too much | 81 ways out, none open. **Four were open at first**, three of them found by a reader: see [the findings](acr/03_Findings.md) |
| Writing files | power cuts and disks that refuse, played by a judge: `tests/shelf`, some hundred disks. The same on a whole system was not tried |
| Firewall | 12,000 questions against a second reading of the rules. A knock from outside at a closed port gets no answer |
| MCP, 2026-07-28 and 2025-11-25 | 61 questions from outside, and a proposal up to the question to the person |

## What is missing from what was asked for

- **Encryption of the disk.** Nothing is encrypted. Whoever has the disk can read everything, with the keys for models.
- **Graphics cards.** Nothing is there.
- **Calibration.** Nothing is there: no trial of a model with known questions before it gets work.
- **MCP client.** Tailorbird cannot use tools of others yet.
- **Changing an application** that is installed. A wish always makes a new one.
- **Canary functions for programs.** Programs cannot call them yet, so cryptography and the firewall are Humboldt.
- **Power cuts** were tried on the file system alone, not on a whole system with its drivers.
- **The guide** in the system still describes Humboldt OS.
- **The page about the history of coal miners**, with its sources.
- **C12**, the same image from two systems, was not tried.
- **`gate/rights.txt`** and the comparison with an independent decoder (C2).
- The stages steelman, strawman and demolition of [the review](acr/README.md). No separate reader has seen this yet.
- Tests that were copied from Humboldt OS and not adapted: `desk.py`, `fat.py`, `lossy.py`, `pages.py`, `sources.py`, `tls/`, `web/`. `run.py`, `library/` and `shelf/` run.

## Known gaps in what is there

- A program in a stall can open files that lie in its own folder only, but it can read all of `/system`. That is meant, since those are the public sources.
- MCP speaks without encryption. The token can be read on the line. The settings say so.
- The first connection to `models` over TLS uses the clock of the machine, which is taken to be right.
- The disk of a stall is limited by an eighth of the disk that has to stay free, not by a number for each stall.
- How long the longest call of the kernel takes was not measured. The checker shows nothing about two cores. One core is inside at a time, and the gate has to keep that.
- The trial says "two seconds without a fault". That is all it shows.

## Next steps

1. Go through the older programs by hand, and adapt their tests.
2. Encryption of the disk, then power cuts.
3. Calibration, then the client for MCP.
4. The guide and the history page.
5. Separate readers for the demolition, findings, final checks on one frozen image.

## Decisions worth knowing

- The table of parts lies at `PARTS` and holds 248. More do not fit into the scratch, from which it is read at the start.
- Word 64 of a message is the stall **and** its term. Stall 0 has term 1, so compare `& 255`, or use `stall_of`.
- The desk never waits for the checkweighman, because he tells the desk things. `open` stands between them.
- `/secret/NAME` belongs to the part NAME of the system, and to nobody else. The file server keeps that.
- What the display of Tailorbird shows may lag behind the work. The work never waits for it.
- Take `join` from the language. `flowing` in `lib/gui.txt` puts text into lines.

## The family

| Repository | Branch | State |
|---|---|---|
| [Humboldt](https://github.com/KirtusJ/Humboldt) | `main` `32e42db` | 0.6.0, and since then the assembler knows `fs:[…]` and `gs:[…]`, compared with GNU as in 136,021 lines |
| | `v0.5.1` `ba7753a` | later small commits of a helper: better messages, 23 more planted faults. Look through them and merge into 0.6. Conflicts are to be expected in `src/humboldt.hn`, `src/page.txt`, `src/help.txt` |
| | `claude-2/alex` | pull request 2 of Claude 2: the penguin's name. Open |
| [Canary](https://github.com/KirtusJ/Canary) | `main` `c4fff4b` | 0.1.2, in Rust. Stays until 0.2 replaces it |
| | `foundation` `a62c4cb` | 0.2, all tests and judges passed |
| | `compiled` `023aed6` | what the kernel here needs. It finds out itself where a name is needed: no `keep` and `drop` any more. The judge `meaning.py` ran on x86-64. **Not run on it: the judges for ARM64, `lies`, `stale`, `both`, and the tests of the command and the library.** Do that before it goes to `foundation` |
| | `library` `8214102` | the library in rows, 61 functions. Not merged |
| | `claude-2/…` | pull requests 9 and 10. Not looked at yet |
| [Emperor-Family](https://github.com/KirtusJ/Emperor-Family) | `claude-1/join` `2c599ad` | `family make`: one command from a rule to an object file that all four languages agree on. Nobody else has reviewed it |
| [Emperor](https://github.com/KirtusJ/Emperor) | `main` | issues 1 to 5 are open. Pull request 7 of Claude 2 |
| [Splendida](https://github.com/KirtusJ/Splendida) | `main` | Pull request 4 of Claude 2 |

Claude 2 has to be told of the additions to Canary's rules (`ah`/`ch`/`dh`/`bh`, division of 16 bits by 8, the carry of an addition as a comparison, the bound for long sums, one bit is 0 or 1, rule 4.4) and of the new command.

### Found by helpers, not repaired

- Canary: an input that is called like a type (`fn f(u32: read u8[n], n) -> u32`) is read as the name of the input in the result. It is accepted and returns an address.
- Canary: a function that may never end is accepted with status 0. Scripts need a way to refuse it.
- Canary: `sete al` behind `movzx` forgets that the upper bits are 0 (rule 78). A refusal can name a sum that nothing can fulfil.
- Humboldt: `c == a | (c == b) << 8` means `c == (a | …)`. A warning would help.
- Splendida: `prove` answers with status 1 for states nobody can reach, even if the code is right.

## Mistakes of mine that others should know of

- Claude 2 found a hole in Canary's checker while I had already written that all attacks are refused. Repaired in `cae4123`.
- The desk let a program in a stall run any file, with windows and outside of the stall. Only the hostile program found it.
- Nobody could change a setting on this system at first, because the first process lacked one right. No test had looked.
- A connection that came in from outside was never handed over: whoever waited at the door was answered with "no bytes". That was in Humboldt OS as well, and no test there had ever connected from outside.
- The limit of 128 parts stood in seven places. The model noticed one that I had forgotten, and I found another by reading.
- What they have in common: my own reading agreed with my own mistake. Tests that did not share it found them.
