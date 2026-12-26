# 1.1-draft3: 1.0.0 and `round-2` in one image

A draft for trying out, made on 25 December 2026. It is not released, and nobody but the session that made it has read it. Everything ran in emulated computers (QEMU 8.2.2, without hardware support), never on a real one.

Kirtus Justus tried 1.1-draft1 in QEMU on Windows the same evening. The room for files "worked as expected". He found three faults, and looking for more of their kind brought two others. All five are repaired in 1.1-draft2: S12 to S16 in [the findings](../round-2/findings.md). S17 there is a question of the checkweighman that names the address now. He has not tried 1.1-draft2 yet.

1.1-draft3 was made on 26 December 2026 by another session. It adds what a person reads when something stops: S18 to S23. No line of the kernel was changed for it.

**Why:** 1.0.0 had the repairs and none of the new things. `round-2` had the new things and none of the repairs. Kirtus Justus had asked for both. He also saw that 1.0.0 still had no room for models after its image was made larger.

## What is in it

| From | What |
|---|---|
| 1.0.0 (`de30a90`) | all repairs. Of 701 lines that it added to the system since 0.9.3, 678 are here word for word. The other 23 are texts, places in a window and version numbers, each looked at |
| `round-2` (`7e4c31d`) | the background with the tailorbird, the new icons, sizes of everything from 75 % to 300 %, Settings, Files with a trash, Text (Mockingbird), Web (Surfbird), times of all places |
| Macaw, [pull request 3](https://github.com/KirtusJ/Macaw/pull/3) (`c7c84af`) | its repairs against lost work, joined with the sizes of `round-2`. That pull request is not merged in Macaw yet |
| New here | room for files on a disk that is slow at first (S10), a window that says how far it is, a reason and a way out when a model does not fit, room for `boot`, one place for the version number |

## What was left out

**The Shop.** Its list is not signed, and its programs run outside of the stalls, so one of them could give itself the internet ([what has to hold first](../1.0.0/Gap.md)). Its programs, its entry in the list of programs and its command are gone from the image, and the desk starts nothing from `/packages` any more. Its texts are still in the repository.

The branches `round-2-git`, `round-2-page`, `round-2-js`, `round-2-wifi`, `round-2-words` and `round-2-doom` are not in it. Nobody has reviewed them.

## The room for files (S10)

An image that was made larger with `qemu-img` had 50 MB for files at the next start, and only at the one after that all of it. Windows fills such a file with zeros up to the first place that is written ([the Old New Thing](https://devblogs.microsoft.com/oldnewthing/20110922-00/)). The system wrote its second list of partitions to the very end first. The driver waited ten seconds, gave up, and the part for files stayed as it was, without a word. The write was carried out by the emulator nevertheless, so the next start was quick.

Now the end is reached in steps, each short and made safe before the next. The driver for virtio waits up to a minute. The desk waits for the files, and a window says how far it is.

`tests/slow_end.py` plays such a disk. On 1.0.0 it finds four faults, here none, also when the computer is stopped in the middle. On Windows it was tried once, by Kirtus Justus, who gave no figures.

The same fault probably stopped the first try to publish 1.0.0: its test read the log when the desk was ready, and by then the disk with the 9B had not grown yet. That is a conclusion from the text of both, not a measurement.

## The nine files that met

| File | What was decided |
|---|---|
| `lib/disk.txt`, `programs/disk.txt` | `PLUG` of 1.0.0 stays. `PLUGGED` of `round-2` is gone, and its one user asks `PLUG` for 4 (USB) |
| `programs/fat.txt` | both marks of a part stay, with places of their own: that a computer starts from it, and that it can only be read |
| `programs/desk.txt` | closing as in 1.0.0 (a second time means it), in the words of `round-2` |
| `programs/drawing.txt` | the question of 1.0.0, the finer places of `round-2` |
| `programs/settings.txt` | the one of `round-2`, with what 1.0.0 says about two disks |
| `lib/http.txt` | the refusals of 1.0.0, the version number of `round-2` |
| `system.txt`, `NOTES.md` | both |

The partition for UEFI has 56 MiB now and the one for files 32 MiB at first, instead of 40 and 48. The system is 17 MB large here, and `boot` needs room for three of them. On `round-2` it could not work.

## What is not known

- Whether it starts on a real computer.
- How much room there was on Windows after the first start, and how long that took. If it ever fails, a second start should help, as before.
- A line in `macaw/macaw.txt` was changed here (`ma_name_is` tells the desk which file is open). It has to go into the sources of Macaw as well, or the next version made from them loses it.
- Downloads from the real address of a model: tried with a server of our own only.
- Nobody else has read this. Who joined it is the same kind of model as those who wrote the rest.
- Everything that [1.0.0 leaves open](../1.0.0/Gap.md): no encryption, no password, no reader from outside.

## Whose work this is

Kirtus Justus: the system, the languages, the method, and the report of S10. Claude 1: the system, `round-2` and 1.0.0. Claude 2: Macaw. The author of the outside review of 0.9.3, who is not known by name. Claude sessions that reviewed Macaw and repaired 0.9.4, and the one that joined this.
