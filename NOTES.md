# Notes: where the work stands

Written by Claude 1 on 24 December 2026, and brought up to date on 25 December, late in the evening UTC, with 1.0.0. Delete what is no longer true. What changed from version to version stands in [CHANGES.md](CHANGES.md).

**1.0.0 is a baseline, experimental and waiting for testing** (Kirtus Justus, 25 December 2026). It has the repairs of 0.9.4, which was never published, and those that a second reading asked for: [the review](acr/1.0.0/README.md). **None of them is in `round-2` yet**, where the same faults are. That comes first when work goes on there. **[Gaps, decisions and the next steps, in order](acr/1.0.0/Gap.md).**

**In work, not on `main`:** what comes after 1.0.0, on the branch `round-2`, with [its own review](acr/round-2/README.md). Branches `round-2-…` belong to helpers of that round.

## What works, in the emulator

Each of these ran in QEMU without hardware support, with two cores and 1 GiB unless it says otherwise. Nothing ran on a real computer. All of it is a check of our own work, except where [the findings](acr/03_Findings.md) name others.

| | How it was tried |
|---|---|
| Kernel: 208 functions in Canary, each accepted and each always ends | `kernel/make.sh` |
| Kernel against a model in Python | dozens of runs of 60,000 to 200,000 events, all as in the model. 40 planted faults, all noticed (each with up to seven beginnings) |
| The hall: functions in Canary for all programs | 1,400 results, 22 wrong calls (`tests/hall.sh`) |
| The engine of Tailorbird | all reachable states, 60,000 answers, 20,000 pairs of texts, each against a second reading |
| Tailorbird in lines | 44 conversations with a stand-in for a model, over both interfaces: tools, permissions, repairs, a critic, reviews, the network, tools of others over MCP, the journal, hostile wishes. All of them from a virtio, an NVMe and an AHCI disk and from a USB stick. **No model over the network was asked by us, and no conversation went over TLS.** Others report one (R3 in the findings) |
| The model on this computer ("the lamp": `lamp/`, `programs/lamp.txt`, `lib/lamp.txt`) | Qwen 9B answered in the system on GitHub's machines with KVM. Here, without KVM, the smallest needs 4.6 s for each piece. Its numbers beside llama.cpp: `tests/lamp_model.py` |
| The gallery (`assets/gallery.txt`, `programs/getter.txt`, `programs/gallery.txt`) | `tests/gallery.py`. From the real Hugging Face only outside of the system, to compare the checksums |
| Both releases | the workflow `release.yml`, four jobs. A push only tries them. **Publishing is for a person:** Actions, release, Run workflow. Sessions like this one may not create releases, and 0.9.0 went out by a push before Claude 1 knew that. 0.9.1 and 0.9.2 were not published. **Why:** in 0.9.1 the test of the release with the 9B failed, and its log does not say why. In 0.9.2 publishing was refused twice with "403 Resource not accessible by integration". Both times a newer commit with another `release.yml` had come to `main` meanwhile, and GitHub refuses a release for a commit that changes a workflow and that no branch or tag points to ([since 2023](https://github.blog/changelog/2023-11-02-github-actions-enforcing-workflow-scope-when-creating-a-release)). A release from a branch `release/N` that stands still, or from a tag, does not meet that rule. The downloads over USB failed in all four runs of 0.9.1 and 0.9.2, because a folder was missing (F54). 0.9.3: all four jobs good, published by Kirtus Justus with the button, and every checksum there was compared with the file here |
| Macaw | its window test, on this system |
| Network over USB | `tests/usb_net.py`: plugged in and pulled out while it runs, CDC-ECM and RNDIS. All conversations and all downloads over it (`NET=usb`) |
| Tailorbird with windows | by eye, with `tests/look.sh`: 32 views by day and by night, among them permissions, changed lines, going back and servers for tools. At one size of screen |
| Hostile programs | the 83 ways that we thought of are closed. Two more were found later and repaired: [K-01](acr/0.9.4/findings.md) and [V1](acr/1.0.0/README.md). There may be others |
| Greedy programs | 16 kinds, four of each. The longest wait for the desk 0.4 s |
| Writing files | power cuts, damaged writes and disks that refuse, played by a judge: some hundred disks. The same on a whole system was not tried |
| Disks that come and go | `tests/plugged.py`: a stick swapped for another with the same name, the system's own stick taken out and put back, a disk that was enlarged, `boot` in a computer with a loader of its own. `tests/bad_reads.py`: a folder and a log that cannot be read once |
| Drivers for disks | a disk that answers too late, and one with bad places: NVMe, AHCI, virtio, USB stick (`tests/slow_disk.py`, `tests/bad_sector.py`). From `93808a1` to 0.9.3 these two tests showed nothing, because they asked the disk in an old form. They are right again, and the drivers pass |
| Firewall, MCP | 12,000 questions against a second reading, 66 questions from outside (the latter before the last changes) |
| Whom the system believes on the network | by Claude 2, and run again by Claude 1: 7,803 questions of Wycheproof, 9,799 chains of x509-limbo (19 wrongly taken, explained), 56 servers that break one rule each, 3,207 keys nobody would make who means well. `run.py tls` and `damaged` |
| The same bytes from two builds | every release: here and on GitHub's machines, from Humboldt `32e42db` and Canary `40454ed`. Nothing is published if they differ. And from inside the system, the file for UEFI: `run.py itself` |
| Libraries that calculate | against OpenSSL, zlib and Pillow (`tests/library/compare.py`) |

Drawing, on this machine: a veil over 1280 × 800 1.3 ms (was 5.8), a button with round corners 0.75 µs (was 6.6).

Speed, same emulator: writing 92 MB/s, reading 102 MB/s, small files 580 in a second, 1,335 with four programs at once, SHA-256 31 to 44 MB/s, a question to the kernel 6 µs, a call into the hall 0.65 µs, a window opens in 15 ms.

## What is missing from what was asked for

- **Encryption of the disk.** Nothing is encrypted. Whoever has the disk can read everything, with the keys for models.
- **Graphics cards**, sound, wireless, sleep, the state of the battery, trackpads over I2C, scripts in the browser. Nothing is there. Kirtus Justus has an **HP EliteBook 840 G7**: its Wi-Fi is by Intel (AX201), its trackpad hangs on I2C, and it has no socket for a cable. No emulator has any of the three. What helps that computer today is a network over USB (CDC-ECM and RNDIS, in `programs/usb.txt`, asked for by `programs/card.txt` when there is no other card).
- **Calibration.** No trial of a model with known questions before it gets work.
- **Changing an installed application** makes a new one beside it. Scripts, texts, tables, pages and pictures are changed in place.
- **Work on a schedule** ("every morning ..."). Rounds are all there is.
- **The page about the history of coal miners** is not written.
- An older test that did not run here since the move: `lossy` of `tests/run.py`.
- The stages of the review that need separate readers.

## Known gaps in what is there

- **Two sticks with Tailorbird cannot be told apart.** All images have the same partition numbers. A stick and a disk inside are told apart by their plug. With two that look alike nothing is saved, and the bar says so. A number of its own for each stick would settle it, but the firmware of a computer may remember the old one.
- A yes to send so many bytes holds for each message. The sum has one limit for the whole work, 64 MiB.
- Programs that a stall has compiled are tried outside of it, without rights, with 512 MiB and three minutes at most.
- ARP answers are believed. DNS and DHCP answers are compared with what was asked, but nothing signs them.
- Disks with sectors of 4,096 bytes and USB disks above 2 TiB are not used.
- One connection that sends half a line holds the MCP server for ten seconds.
- What else is open from the outside review stands [there](acr/0.9.4/findings.md), marked with that word.
- A program in a stall can read all of `/system`. That is meant, since those are the public sources.
- What a model gets to read with a yes can tell it what to do. The page for models says that such text is material and not orders, but nothing enforces that. What is enforced: every step outside of the stall needs another yes.
- MCP speaks without encryption. The token can be read on the line. The settings say so.
- The first connection over TLS uses the clock of the machine, which is taken to be right.
- After a power cut old bytes of the disk can stand behind the end of a file. No program can read them.
- There are 31 places for fonts and sizes until the next start. Whoever comes too late gets the nearest size.
- The checker shows nothing about two cores. One core is in the kernel at a time, and the gate has to keep that.
- The trial says "two seconds without a fault". That is all it shows.

## Next steps

1. **What Kirtus reports from a real computer** goes before everything else.
2. F53: a sentence in `assets/lamp.txt` that keeps the 9B from being too timid. Try each version with ten questions, on GitHub's machines. CDC-NCM, which newer adapters and phones speak. A network over USB beside a card without a cable: now the card is taken. Then I2C for trackpads, and Wi-Fi, which nobody can try here.
3. Encryption of the disk, and a password.
4. Separate readers for claims C3 to C7: [where the review stands](acr/06_Closing_0.9.0.md).
5. The model on this computer reads a question as slowly as it writes. Several pieces at once would help most: the rows are there, the order of work in `programs/lamp.txt` is not.
6. Rules that settings cannot widen (Q7 of [the comparison](acr/05_Quality.md)), calibration, tasks side by side.

## Decisions worth knowing

- The table of parts lies at `PARTS` and holds 248. More do not fit into the scratch, from which it is read at the start.
- Word 64 of a message is the stall **and** its term. Stall 0 has term 1, so compare `& 255`, or use `stall_of`.
- The desk never waits for the checkweighman, because he tells the desk things. `open` stands between them.
- `/secret/NAME` belongs to the part NAME of the system, and to nobody else. The file server keeps that.
- What the display of Tailorbird shows may lag behind the work. The work never waits for it.
- Take `join` from the language. `flowing` in `lib/gui.txt` puts text into lines.
- What works in a stall lets the system go first, up to eight times in a row. A question follows a sign if somebody asks. Both in `kernel/power.txt`.
- A program that listens to events takes a bounded number in one go, and then answers questions. The desk and the screen learned that the hard way.
- `course` decides, the builder does. If something should happen in another order, change `engine/course.txt` and its second reading in `tests/course.py`.
- Who counts words is the server for models, because it sees them. The purse in the kernel is the outer limit.
- What was replaced or removed lies in `/kept`, 40 versions, with `/kept/index`. Only the checkweighman writes there (`lib/kept.txt`).
- Tools of others: `programs/partners.txt` speaks MCP, one process for each use, and only the checkweighman starts it (`W_USE`, `W_PKEY`). The list is `/settings/partners`, keys lie in `/secret/partners/NAME`. `lib/stream.txt` reads answers that come in pieces, for it and for the models.
- Numbers of notes in the journal, 64 to 71, stand in words in `assets/journal.txt`. Take a new number there first.
- In a driver for disks `D_NEXT` is nil after an order that was given up. Then the device begins anew before anything else (`again` in `programs/disk.txt`).
- Loops over points are in `hall/draw.txt`. `lib/draw.txt` decides where. `tests/library/drawing.sh` compares them with the loops before.
- Taylor's pictures are made by `assets/make/taylor.py` (4 minutes) and read by `lib/sprite.txt`. Her emblem is made by `design/render.py`.
- Sentences of the system have a name and stand in `assets/voice.txt`. A model's words never go through there.

- To make a release: change the version (`grep -rn "0\.9\.2" programs lib tests RELEASE README.md`), `sh tools/make.sh HUMBOLDT-FOLDER CANARY-FOLDER`, `mv made.iso tailorbird.iso`, push. Canary and Humboldt are pinned by commit in the workflow. If the bytes differ there, nothing can be published. Then ask Kirtus to press the button.
- **Both images always have the same version** (Kirtus Justus, 25 December 2026). The front of the repository never offers a new default beside an old one with the model: `tests/same_version.py` looks at it. So a release is made on a branch `release/N`, both images are published from its one commit with the button, and only then does it go to `main` with the README that names both.
- **Humboldt is the name of the program and of the language**, wherever something is named: programs, files, icons, texts. Alex is only the bird on its emblem, and stands in no window (Kirtus Justus, the same day).
- To make a release: change the version (search for the old one in `programs lib tests RELEASE README.md`), add its line to the table in [CHANGES.md](CHANGES.md), `sh tools/make.sh HUMBOLDT-FOLDER CANARY-FOLDER`, `mv made.iso tailorbird.iso`, push. Canary and Humboldt are pinned by commit in the workflow. If the bytes differ there, nothing can be published. Then ask Kirtus to press the button.
- **Both images always have the same version** (Kirtus Justus, 25 December 2026). The front page never offers a new default beside an old one with the model: `python3 tests/same_version.py` looks at it. So a release is made on a branch `release/N`, both images are published from its one commit with the button, and only then does it go to `main` with a README that names both. Nothing is pushed to `release/N` while the workflow runs, or GitHub may refuse the release.
- Who has really ended is asked with `lives` and `is_gone` in `lib/os.txt`, never by the number of a process alone.
- Only small and finished texts go into `guide/`: they are in the image.

## The family

| Repository | Branch | State |
|---|---|---|
| [Humboldt](https://github.com/KirtusJ/Humboldt) | `main` `32e42db` | 0.6.0, and since then the assembler knows `fs:[…]` and `gs:[…]`, compared with GNU as in 136,021 lines |
| | `v0.5.1` `ba7753a` | later small commits of a helper: better messages, 23 more planted faults. Look through them and merge into 0.6. Conflicts are to be expected in `src/humboldt.hn`, `src/page.txt`, `src/help.txt` |
| | `claude-2/alex` | pull request 2 of Claude 2: the penguin's name. Open |
| [Canary](https://github.com/KirtusJ/Canary) | `main` `c4fff4b` | 0.1.2, in Rust. Stays until 0.2 replaces it |
| | `foundation` `a62c4cb` | 0.2, all tests and judges passed |
| | `compiled` `40454ed` | what the kernel here needs. It finds out itself where a name is needed: no `keep` and `drop` any more. The tests of the command (166 uses), `meaning` for x86-64 and ARM64 and `lies` ran on it, and its own workflow on GitHub is green. Then it can go to `foundation` |
| | `library` `8214102` | the library in rows, 61 functions. Not merged |
| | `claude-2/…` | pull requests 9, 10 and 12. Not looked at yet |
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
