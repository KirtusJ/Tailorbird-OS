# The review of 1.0.0

**1.0.0 is experimental and waits for testing.** This page says what was claimed, how it was tried, and what is not known. It is meant for a reader who has never seen the project.

| | |
|---|---|
| Method | Adversarial Claim Review 1.0, made by Kirtus Justus. A claim is written together with what would refute it, and then somebody tries to refute it |
| Asked for by | Kirtus Justus, 25 December 2026: a 1.0 baseline for both images, properly catalogued, labelled as experimental and waiting for testing |
| Subject | both images of version 1.0.0, and the sources they are made from |
| Who did it | Claude 1 (Claude Opus 5.6 by Anthropic), which also built the system. **So this is a self-check.** Before it came [a review of 0.9.3 by somebody outside](../0.9.4/findings.md) with about 90 findings, and a second reading of the repairs by another session of the same model. That session wrote none of them, but it is not independent. For this version, a helper without any context read the documents and named 20 places that were wrong or unclear |
| Where it ran | emulated computers (QEMU 8.2), on two cores without hardware support, and on GitHub's machines. **Never on a real computer** |
| State | **Closed as incomplete.** What only a real computer or an outside tester can show is open |

## Why this is called 1.0.0

It is a baseline: one fixed state with a number, two images from one commit, and one record. Later work is measured against it.

It is **not** the 1.0.0 that [an earlier page of this review](../02_Release.md) had set as its bar. These are the most important gaps:

| Asked for there | In 1.0.0 |
|---|---|
| Files on the disk are encrypted | no |
| Readers who had no part in it checked the main claims | in part: 0.9.3 was read by somebody outside, 1.0.0 was not |
| Its use of many processor cores was measured | no |
| Power cuts were tried with the whole system | no, only with the file system alone |
| It has what professional tools of this kind have | [not all](../05_Quality.md) |

A start on a real computer was not asked there, because it was known to be impossible here. It is missing as well.

Kirtus Justus decided to give the number to this baseline, with the label *experimental*, and to do the rest afterwards.

**[What is missing until the label can go](Gap.md)**: the final disposition, the gaps in order, and what comes next.

## Claims

The words in the last column: **held** means that nothing refuted it in what was tried, and not more than that. **Open** means that what was tried cannot decide it.

| | Claim | What would refute it | How it was tried | Result |
|---|---|---|---|---|
| A1 | Both images are made from one commit, and the default one has the same bytes each time | other bytes from a second build | built from the sources here. GitHub builds it again, and publishes nothing if the bytes differ. The system also built its own file for UEFI from within: the same bytes, and it starts (`run.py itself`, on the state just before the version number changed) | held |
| A2 | It starts from a stick, a disk and a CD, and says when files are not kept | one form that does not start, or that is silent | `release.py`, and 25 emulated machines (`run.py machines`) | held in emulators. **Open** for real computers |
| A3 | A program in a stall reaches nothing outside that nobody allowed | one way out | 83 ways out (`hostile.sh`), 8,960 questions from inside a work (`inside.py`), 120 programs that ask for nonsense (`run.py attack`), the kernel against a second model for 200,000 events, 40 planted faults in the kernel, all noticed | held for the ways that were tried. Such a claim was refuted twice before (K-01, V1). **Open** until others try |
| A4 | A yes counts for what stood in the question, and for nothing else | something allowed that was not asked | 11,374 names and questions against a second reading (`allowed.py`), conversations | held |
| A5 | The disks of the computer stay as they are, unless somebody saves there | one byte that differs | four other disks beside it, a second Tailorbird on a stick, on a disk and beside a CD (`other_disks.py`, `two_birds.py`, `from_cd.py`), sticks that are swapped or pulled out (`plugged.py`) | held in emulators. **Open** for real disks, firmware and card readers |
| A6 | A file that was reported as saved is still there after a power cut | a file that is missing or mixed | 300 played disks with 1,393 power cuts (`shelf/run.sh`). See V7 for what can appear besides | held with the file system alone. **Open** with the whole system |
| A7 | Nothing unsaved is lost without a question | work that is gone | Text and Drawing at closing, "Switch off" and "Start again" (`leaving.py`). Macaw was not in that test | held for these two |
| A8 | Tailorbird works without a model, with one over the network, and with one on the computer | a conversation that does not come to its end | 44 conversations with a stand-in for a model, also over USB. The image with Qwen 9B is started and asked by GitHub's workflow before it is published | held with stand-ins. **Open** with a real model over the network |
| A9 | A model can be brought over the network, whole, and is checked | a wrong file that is taken | `gallery.py`: 180 MB, breaks, a false checksum, no room | held with a server of our own. **Open** with the real address |
| A10 | The system stays usable when programs are greedy or a part hangs | a desk that does not answer | 33 rounds of greedy programs, a network that hangs, a slow disk, 600 random clicks and keys | held. One earlier build failed in one round of nine, and nobody knows why |
| A11 | The documents say what is true, and a stranger can use them | a wrong link, a wrong number, a sentence nobody understands | `links.py` for 30 documents, and a reader without context, who named 20 places. They were changed | held for links. **Open** until strangers have tried |

The tests ran on the image `4707c4f0…`. After them one paragraph of the guide was changed, which gives the published bytes, `dfa09672…`. On those the start from a stick, disk and CD, the two Tailorbirds, the questions from inside and the 44 conversations ran again, all without a fault. One test was wrong at first (`run.py attack`): it took a work that was still under way for a stranger. It was corrected and ran again.

## What this review found

| | What | Found by | State |
|---|---|---|---|
| V1 | Work in a stall could stop the checkweighman with one question that carried an empty value. It was started again, but had forgotten which work was open and what it was allowed. The same place is in 0.9.3 | Claude 1, reading the repairs of 0.9.4. Shown by `tests/inside.py`: 8,960 questions from inside a stall | Repaired |
| V2 | `build` and `boot`, used inside the system, left a stick that did not start, because program and machine code were handed out the wrong way round | the second reading of 0.9.4 | Repaired. `tests/run.py itself`: the file that is made inside has the same bytes as the one made outside, and starts |
| V3 | Started from a CD, or from a stick that was only copied, the system used the files of another Tailorbird that it found in the computer, and wrote to them | the second reading | Repaired. `tests/from_cd.py`: wrong on the state before, right now |
| V4 | A start partition of another system could still be written to on disks with the old kind of list (MBR) | the second reading | Repaired. By reading only, no test makes it happen |
| V5 | If the stick of the system answered a second or two late, nothing was saved until the next start | the second reading | Repaired: it is waited for, up to five seconds. By reading only |
| V6 | `tests/sources.py` would have taken files out of the image that `build` needs | the second reading | Repaired |
| V7 | After two power cuts in a row, a change can appear that was begun and never reported as saved | the second reading, on 0.9.3 too | **Open.** No file that was reported as saved was lost |
| V9 | **The Macaw in 1.0.0 is an older one, with faults that can cost a picture.** After save, undo and new work it says that all is saved. After a crash another picture can come back | [an outside review of Macaw](https://github.com/KirtusJ/Macaw/issues/2). That they are in this image too was noticed by Claude 1 only after the release had been started | **Open.** Save pictures under a new name, and keep a copy |
| V8 | Six links and file names in the documents led nowhere | Claude 1, with `tests/links.py` | Repaired. The test runs with every change now |

The second reading also says that 15 repairs of 0.9.4 have no test that would notice if they were gone again. **That is still so**: SB-01 (names of tools), SB-03, SB-06, SB-09, SB-10, SB-11, SB-13, SB-16, SB-17, NW-05 (four bytes of DHCP), NW-08, ST-03, ST-13, ST-15 and SH-05 in [the list](../0.9.4/findings.md). Claude 1 read the repairs of the kernel, of the checkweighman, of the gate and of the file system line by line. For the kernel, every way in which it writes into the memory of a program was followed: all of them go through the one place that was repaired.

## What nobody knows yet

- Whether it starts on a real computer, and which network cards, disks, keyboards and trackpads work there.
- Whether somebody who wants to break it can. The tests try the ways that we thought of. In 0.9.3 there was one that we had not thought of.
- Why one of nine rounds with random clicks and keys stopped to react, on a build before this one.
- How it works with a model over the network at its real address. Only stand-ins were used here.
- How well Tailorbird builds what people ask for. That was never measured with people.

## How you can help

Start it on a computer whose disks hold nothing you need, or in an emulator. Then [write what happened](https://github.com/KirtusJ/Tailorbird-OS/issues/new): the computer, what you did, what you expected, and what you saw. A photo of the screen is enough. "It does not start on this one" is a useful result.
