# What changed from version to version

Newest first. "Tried" means in emulated computers, by ourselves. Nothing here ran on a real computer yet. Findings with an F stand in [the first review](acr/03_Findings.md), those with an S in [the second](acr/round-2/findings.md), those with a V in [the review of 1.0.0](acr/1.0.0/README.md), and those with a hyphen (K-01, SB-02 and so on) in [the outside review](acr/0.9.4/findings.md).

| Version | Commit | `tailorbird.iso`, SHA-256 | Where it can be had |
|---|---|---|---|
| **2.0.0, experimental** | [Image inputs](https://github.com/KirtusJ/Tailorbird-OS/commit/a4dda9d8bf7a9c2f908696d13fb0a2536ba9b81d) · [Evidence](docs/integration.md) | `ce9ea7517e87fff0eb310085aea4afef230ce692ecc40153d377753fb5df51a3` | [Current download](https://github.com/KirtusJ/Tailorbird-OS/raw/main/tailorbird.iso) |
| **1.1.0, experimental** | [Historical build](https://github.com/KirtusJ/Tailorbird-OS/tree/cb269496096fc30b97993efab3ea14d5721df196) | `5b178fb25a585c72bb4ea0cff87d6b9310c54e753808ee01e460a12beb569533` | superseded |
| **1.0.0, experimental** | tag `v1.0.0` | `dfa096728f6acfa95bd00d0d1b0fb945e3faf787e04d38e3271dd8a859a20461` | archived as a [release](https://github.com/KirtusJ/Tailorbird-OS/releases/tag/v1.0.0), also with Qwen 9B |
| 0.9.4 | `eec5991` | `0dbb2642c07d6a380ace1daed218ed84c89cf10a6803f76a948ac730ff58e357` | never published. Its repairs are in 1.0.0 |
| 0.9.3 | `e7ecf2f`, tag `v0.9.3` | `4b18cde894035f5c74ff1d65a37842d6815ec8cef579a2e80f54f0539eb6c287` | [release](https://github.com/KirtusJ/Tailorbird-OS/releases/tag/v0.9.3), also with Qwen 9B. **Replaced by 1.0.0, do not use it** |
| 0.9.2 | `3f549ce` | `e2657217813a2d77c4c285a264bbace5219c6524f37d0677cdd05113dbef69e7` | in the history only |
| 0.9.1 | `4e07ac7` | `c2051bf55c8c9c5da5178ce80f032e9ad222b94e1b408d9dcbfa627f0a669df7` | in the history only |
| 0.9.0 | `eb7ad3e`, tag `v0.9.0` | `cb534310038e75287542ae113bc0842c5ca37751b141440439426e2ea758e4fd` | [release](https://github.com/KirtusJ/Tailorbird-OS/releases/tag/v0.9.0), also with Qwen 9B. **It can write to a swapped stick and to another loader** |

All of them were built with Humboldt `32e42db` and Canary `40454ed`. GitHub's machines make the image again from its sources, and nothing is published if the bytes differ.

## 1.0.0, 25 December 2026: the first baseline. Experimental, and waiting for testing

Everything of 0.9.4 below, and what a second reading of it asked for. No new function. [The review of 1.0.0](acr/1.0.0/README.md) says what was tried and what is not known.

- **The checkweighman** no longer stops when work in a stall sends it an empty value (V1).
- **`build` and `boot`** inside the system make a stick that starts, with the same bytes as from outside (V2).
- **Only the disk that the system came from** is used for files. Started from a CD, it leaves the files of another Tailorbird alone (V3). A stick that answers late is waited for (V5).
- **Start partitions** of other systems are guarded on disks with the old kind of list, too (V4).
- **It says itself that it is experimental:** in the list of programs, in Settings, in the welcome text and with `version`.
- **Documents:** one review for this version, one table of all versions, and a test that finds links that lead nowhere.

## 0.9.4, never published: a yes counts for what stood in the question

Repairs only, no new function. Most of the faults were found by somebody outside the project, whose review of the whole code Kirtus Justus passed on. [Each finding, how it was checked, and what is still open](acr/0.9.4/findings.md).

- **The kernel** writes an answer only into the memory of whoever asked. In 0.9.3 a program in a stall could have written into pages that all programs share. Shown in the kernel's test bench (K-01).
- **The journal** cannot be filled by a stall until older entries are gone (K-03).
- **The checkweighman:** a yes to names is none for contents, "all" to a question about the network is none for files, and a new line in a name adds nothing (SB-01, SB-02, SB-07, SB-08).
- **The firewall:** a point at the end of a name, a name from outside that leads into the network at home, and answers nobody asked for are refused (NW-01, NW-04, NW-05, SB-18). A closed door leaves nobody behind for the next program (NW-03).
- **Random numbers** of the processor are tried before they are believed (K-16).
- **Files:** no bytes of others behind the end of a file, no damaged list after a long new name (ST-04, ST-05).
- **Sticks:** long names, folders in circles and false sizes no longer stop anything, and deleted files stay deleted (ST-07, ST-08, ST-18). The start partitions of other systems can only be read (ST-19).
- **Disks** with sectors of 4,096 bytes and USB disks above 2 TiB are left alone, instead of read or written wrongly (ST-10, ST-14).
- **Large downloads** go on to their end. **Another disk with a Tailorbird** stays as it is. **A card that is changed quickly** gets nothing meant for another ([issue 10](https://github.com/KirtusJ/Tailorbird-OS/issues/10)).
- **Unsaved work:** Drawing asks before it closes. "Switch off" and "Start again" ask every window first.
- **Damaged pictures** and packed pages do not stop the program that reads them (BP-01 to BP-03).
- **Publishing** waits for all tests, and a failed conversation stops it (CI-01, CI-02).

Tried, all in emulators: 83 hostile attempts, 44 conversations from an NVMe disk and from a USB stick, disks that come and go, two Tailorbirds in one computer, four other disks beside it, damaged sticks, late and broken disks of four kinds, the release on a stick, a disk and a CD, 26 emulated machines, the kernel against its model with 40 planted faults, and 180 MB brought from a server that points elsewhere. **One thing was seen and not explained:** of nine rounds with 600 random clicks and keys, one stopped to react, on a build shortly before this one and on a busy test machine. It did not come back in seven rounds with this build.

## 0.9.3, 25 December 2026: files are safer

(The advice of that day was to take this one. Take 1.0.0 now.)

- **A swapped USB stick** no longer gets what was meant for the one before it. Reported by another session with steps to see it ([issue 9](https://github.com/KirtusJ/Tailorbird-OS/issues/9), S3).
- **`boot FILE`** writes only to the disk that the system was started from, never to the loader of another system in the computer (issue 9, S4).
- **Room for files** grows with the disk at every start, also when it is in use already. An image that was enlarged after its first start stayed at 50 MB. Reported by Kirtus Justus (S1).
- **A disk that is taken out** is noticed and named in the bar, and work goes on when the same one comes back (S7). Programs no longer stop, and lose what is in their window, when something cannot be saved (S6).
- **Fourteen faults** found and repaired by another session: folders on sticks that were erased after a bad read, keys that reached the wrong window, JSON, the journal, lengths of messages ([pull request 8](https://github.com/KirtusJ/Tailorbird-OS/pull/8), S5).
- A kernel message out of a stall is at most 16 MiB.

Tried: disks that come and go, bad reads, 83 hostile attempts, 40 conversations, the release on a stick, a disk and a CD, other disks in the same computer, the kernel against its model (200,000 events), 60 disks with 291 power cuts, 33 greedy programs. The version with Qwen 9B came later the same day, from the same commit: GitHub's workflow made both, and tried both before they were published.

**Known to be wrong in it:** downloads of models, other disks with an older Tailorbird, cards changed quickly in a reader, unsaved drawings. [In words, with what to do](https://github.com/KirtusJ/Tailorbird-OS/releases/tag/v0.9.3), and [issue 10](https://github.com/KirtusJ/Tailorbird-OS/issues/10).

## 0.9.2, 25 December 2026

The welcome text and the guide are about this system. The README names only what can be downloaded.

## 0.9.1, 25 December 2026

Network over USB: adapters that speak CDC-ECM, and Android phones with USB tethering (RNDIS).

## 0.9.0, 25 December 2026

The first release for trying out, with and without a model inside. [Where the review stood](acr/06_Closing_0.9.0.md).
