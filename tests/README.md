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
| `hostile.sh HUMBOLDT KERNEL` | 66 ways out of a stall, and 17 to more than an ordinary program may ([`intruder.txt`](programs/intruder.txt)). It counts whether all of them were tried, and whether a part of the system stopped |
| `image_with.sh HUMBOLDT KERNEL tests/programs/mcp_door.txt OUT`, then `mcp_.py OUT` | the MCP server, asked from outside: 66 questions, among them damaged ones, lengths that are no length, wrong tokens and names of files elsewhere |
| `net_state.py IMAGE [CARD]`, image from `console.sh` | is there a network? This file plays one and takes it apart: cable, addresses, router, names, what is behind them. Each time the system has to say so, soon, and with the right reason |
| `release.py FILE.iso` | a release as people use it: written to a stick, unpacked onto one, in a drive for CDs, and started each way. sgdisk, fsck.vfat, xorriso and pycdlib say whether it is sound |
| `two_birds.py NEW.iso [OLD.iso]` | two disks with Tailorbird in one computer. The one it was not started from may not change by one byte. If nobody can tell which is which, neither does |
| `from_cd.py FILE.iso` | started from a CD beside a disk with another Tailorbird: not one byte of that disk may change |
| `inside.py HUMBOLDT KERNEL` | work in a stall asks every server for everything, 8,960 questions with values of every kind, also empty ones. Nobody else may stop |
| `leaving.py FILE.iso` | switching off, starting again and closing with something unsaved: it asks, and there is a way out |
| `bad_stick.py`, with `HUMBOLDT` as for `run.py` | sticks that are damaged on purpose: long names, folders in circles, sizes no stick has, deleted files. fsck.vfat and a second reading are the judges |
| `image_with.sh HUMBOLDT KERNEL tests/programs/odd_places.txt OUT`, then `odd_places.py OUT [KIND]` | orders for a disk that nobody should give: places near the largest number, and memory that begins inside a page |
| the same with `card_swap.txt`, then `card_swap.py OUT` | a card is changed just before everything is made safe. **The emulator gives the reason twice, so this passes without the repair too** |
| `usb_flush.py HUMBOLDT` | USB retries, write protection, flush refusals and media changes with scripted device replies |
| `image_with.sh HUMBOLDT KERNEL tests/programs/usb_media.txt OUT`, then `usb_media.py OUT` | Three disposable USB devices in QEMU. Compare every byte after a write to normal, read-only and 4096-byte media. Never boot this test image on hardware. |
| `image_with.sh HUMBOLDT KERNEL tests/programs/doors.txt OUT`, then `net_doors.py OUT` | closed doors, names with a point at the end, names that lead home, and answers nobody asked for. This file plays the network |
| `saving.py FILE.iso [web or others]` | saving as a person does it, in Surfbird, Mockingbird, Drawing, Macaw and the Terminal. Everything is copied to a stick, and mtools reads it: is it what the server gave? Also without room, over a name that is taken, and with Cancel |
| `backdrop.py FILE.iso [WIDExHIGH ...]` | the picture behind the windows, looked at all the time: at the start, after each change between light and dark, and when somebody does it seven times in a second |
| `image_with.sh HUMBOLDT KERNEL tests/programs/windows_seen.txt OUT`, then `openings.py OUT [WORDS]` | how many windows are there after somebody clicked the same thing again and again? Also with one that is put away, was stopped, or is about to close, and with a file that is open already |
| `stopped.py HUMBOLDT KERNEL [WORDS]` | what a person reads when a program stops by itself, is refused before it starts, when the part for the screen stops, and when the gate has to. Programs get planted faults in a copy. Closing and ending by a person must say nothing |
| `last_message.py HUMBOLDT [make]` | the picture of words in `gate/gate.s`: is it what `tools/last_message.txt` draws? |
| `slow_end.py FILE.iso [RATE]` | an image that was made larger on a computer that fills it with zeros first, as Windows does. Also stopped in the middle of it |
| `other_disks.py FILE.iso` | started from a stick, in a computer with four disks of its own: not one byte of them may change |
| `shop.py HUMBOLDT` | Four offline QEMU boots on one disposable disk with a guest observer. Checks real bundled apps, full storage, damaged files, repair, launcher, saved data and removal. |
| `shop_service.py HALL [--mutations]` | Checks the actual worker and service with simulated file errors, launch options and permissions. The optional pass repeats the tests with nine seeded faults. |
| `shop_ui.py IMAGE --out NEW_FOLDER [--profile or --installed]` | Drives Shop, Terminal, the launcher and Taylor on an offline QEMU copy using English Tesseract and Pillow. With the integrated profile fixture and Python cryptography, `--profile` adds two accounts, sign-out, separate installations and a cold sign-in. Use `--installed` with a fresh installer test disk before first boot to exercise those checks after actual installation. |
| `shop_apps.py HUMBOLDT` | Timer presets, conversion against rational arithmetic and Tally recovery with controlled input. |
| `shop_catalog.py HUMBOLDT --image made.iso` | Regenerates the offline catalog in a temporary folder and compares bundled source, package metadata and compiled bytes inside the image. |
| `windows.py HUMBOLDT KERNEL [--size WxH] [--press]` | every window, looked at by a machine: text that is cut off or lies over other text, buttons that do nothing. `faulty` as a name tries a window with planted faults |
| `zones.py HUMBOLDT` | the time in 407 places against Python's zoneinfo |
| `usb_net.py HUMBOLDT KERNEL` | a network over USB comes and goes, once as CDC-ECM and once as RNDIS. With `NET=usb DISK=usb` in front, `talk.py` and `gallery.py` go over it too |
| `gallery.py HUMBOLDT KERNEL` | a server that this file plays gives models: whole ones, one that breaks off three times, a wrong one, one that is too large, none. What lies on the disk afterwards is compared |
| `again.sh HUMBOLDT KERNEL` | 1,200 connections by programs that end at once. Does everybody get an answer? |
| `with_model.sh HUMBOLDT KERNEL MODEL OUT [console]`, then `lamp_talk.py OUT [MEMORY] [CORES] [SECONDS]` | a release with a model inside, and a conversation with it. Needs KVM, or much patience |
| `lamp_rows.py`, `lamp_parts.py`, `lamp_model.py CANARY MODEL.gguf` | what calculates the model on this computer, beside llama.cpp and beside a calculation without rounding. `lamp_parts` has nine planted faults |
| `network_wall.py IMAGE` | a knock at a closed port gets no answer |
| `console.sh HUMBOLDT KERNEL OUT`, then `talk.py OUT [WORDS]` | 46 conversations with Tailorbird in lines, with a stand-in for a model that uses tools, makes mistakes, breaks off, asks back, or wants what it must not have. Tools of others over MCP, the journal, trials that fail. Both interfaces, both voices. `DISK=nvme`, `ahci` or `usb`: the disk it starts from |
| `greedy.sh HUMBOLDT KERNEL` | sixteen kinds of greedy programs, four of each at once, and the longest time others have to wait |
| `hall.sh HUMBOLDT KERNEL` | the functions in Canary that all programs share: results, speed, and 22 wrong calls |
| `twice.sh HUMBOLDT KERNEL` | a server that answers the same message twice: three who ask and two who have nothing to do with it all come to their end |
| `image_with.sh HUMBOLDT KERNEL tests/programs/slow_disk.txt OUT`, then `slow_disk.py OUT [nvme, ahci, virtio or usb]` | a disk that answers after the driver gave up. What is said to be done after that has to be true, and a refused write must not land later |
| the same with `bad_sector.txt`, then `bad_sector.py OUT [KIND]` | a disk with one place that cannot be read and one that cannot be written |
| `bad_reads.py HUMBOLDT KERNEL` | a folder on a stick that cannot be read while something is saved into it, and the log of the file system that cannot be read once at the start. Nothing else may be lost by that. Needs dosfstools and mtools |
| `plugged.py FILE.iso [grow, swap, own or boot]` | disks that come and go: an image that was enlarged, a stick that is swapped, the own stick taken out and put back, and `boot` beside another loader. Needs dosfstools and mtools |
| [`outside/`](outside) | whom the system believes, by judges that others made: Wycheproof, x509-limbo, servers that break the rules of TLS, odd keys, and a decoder for the rights of the processor. [What they found](../acr/claude-2/02_Findings.md) |
| `keys.py HUMBOLDT KERNEL` | a program in a stall wants the keys all the time. What is typed for others, and for the checkweighman, must not reach it |
| `journal_check.py FILE` | a journal that was written into a file: is each checksum the right one? Shares nothing with the system |
| [`model_server.py`](model_server.py) | a stand-in for a model. It answers from files, breaks off, or never ends |
| [`partner_server.py`](partner_server.py), [`partner_sdk.py`](partner_sdk.py) | servers with tools for `talk.py`: a strict one that also behaves badly, and one made with the official SDK for Python (`pip install mcp`) |

## Parts of it, without an emulator

| | |
|---|---|
| `links.py` | does every link in the documents lead somewhere? |
| `rights.py [show]` | what each program can come to ask for, read from its text, against the rights it is started with. The kernel ends a program that asks for more |
| `allowed.py HUMBOLDT` | which question a yes answers: more than 11,000, against a second reading, and planted faults |
| `shelf_alone.py HUMBOLDT` | Two interrupted writes, stale records beyond a gap, saved prefixes, write and flush refusal, clean startup, names, file ends, folders and size limits on a disk in memory |
| `kernel/heap.py CANARY` | does an answer of the kernel ever land outside of the memory of whoever asked? |
| `wall.py [ROUNDS] [SEED]` | the rules of the firewall against a second reading of them |
| `look.sh HUMBOLDT KERNEL FOLDER light` or `dark` | a tour through the windows, a picture of each. Somebody has to look at them |
| `same_version.py` | the one main image, digest, launcher, source catalogue and version in `RELEASE` |
| `contrast.py` | whether text can be read on its ground, for the pairs of colours it knows |
| `damaged_settings.py HUMBOLDT KERNEL` | all files of settings damaged at once: it has to start and answer |
| `changes.py HALL.humboldt` | the new text is made again from the old one and from what a person is shown |
| `library/drawing.sh HALL.humboldt` | drawing in Canary against the loops it replaced, point for point |
| `course.py CANARY`, `course_faults.py CANARY`, `answer.py CANARY`, `compare.py CANARY` | the engine of Tailorbird, each part against a second reading in Python |
| `voice.py` | both versions of what Taylor says: the same facts, no jokes about what went wrong, no flattery, and nothing of it in what models are told |
| `shelf/run.sh HUMBOLDT [ROUNDS] [SEED]` | the file system, with a disk that the test plays: writes that were not made safe get lost, arrive in part or in another order, and some disks refuse. Needs Rust |
| `json_.py [RUNS] [SEED]` | the reader for JSON against the one of Python: both take the same and refuse the same |

`json_.py`, `wall.py`, `hands_.py`, `pieces_.py` and `run.py` look for the command in `../humboldt/humboldt`. Elsewhere: `HUMBOLDT=/path/to/humboldt` in front.

`run.py TEST` has the tests that came from Humboldt OS. Adapted, and run here: `machines` (26 emulated machines, 25 where QEMU has no qxl), `stuck`, `late`, `wheel`, `fat`, `desk` (random clicks and keys), `attack` (120 programs, each with 1,500 pieces of nonsense for the kernel and 14 servers) and `pages` (the page tables of all programs, read from outside). `itself`: the system builds itself, and the same bytes come out. **Not run here yet:** `lossy`.
