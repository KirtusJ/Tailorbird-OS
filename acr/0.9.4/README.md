# The review of 0.9.4

*0.9.4 was never published. Its repairs went into 1.0.0, with [a review of its own](../1.0.0/README.md). This page stays as it was written.*

A constructive Adversarial Claim Review, as [the first](../README.md): repairs and tests at the same time. Opened on 25 December 2026, before the repairs were built.

| | |
|---|---|
| Method | Adversarial Claim Review 1.0, made by Kirtus Justus |
| Asked for by | Kirtus Justus: finish what is there safely, the first pass as a draft only |
| Who did what | Somebody outside the project wrote the review that started most of it, and Kirtus Justus passed it on. Claude, in three sessions of its own, made the audit of main, the repairs and the tests. Claude 1 built what is repaired here. Claude 2 made Macaw and many of the judges |
| Start | `f33bc2f`, which is 0.9.3 |
| Tools | Humboldt `32e42db`, Canary `40454ed` |
| Not in it | round 2: the Shop, new sizes, new settings. Wi-Fi. Encryption |

**So every check of a repair is a self-check.** Whoever wrote the repair also wrote its test. What helps against that: each test fails on 0.9.3, the judges share no code with the system, and faults were planted to see whether they are noticed. A reader who did not write any of it is still missing.

## Claims, and what became of them

| | Claim | Refuted by | State |
|---|---|---|---|
| C1 | The repairs of issue 10 do what they say and bring no new fault | a case in which 0.9.3 behaves better | One was found and repaired: with an older Tailorbird on a disk inside, the first repair left its list of partitions alone, and still saved files there |
| C2 | A model of 533 MB comes whole, and goes on after a break | another checksum, or memory that grows | Shown with a server of our own, over an emulated network. Not with a real model from the real place |
| C3 | Beside a disk of another system or another Tailorbird, no byte of it changes | one byte | Shown: `other_disks.py`, `two_birds.py`. In emulators |
| C4 | The own disk still grows, and no power cut loses a file | a missing file | Shown: `plugged.py grow`, `shelf/run.sh` |
| C5 | A swapped stick or card gets nothing that was meant for another | a damaged photo | Shown for sticks. For cards by reading only |
| C6 | `boot` writes only to the disk that the system came from, or to none | a changed loader elsewhere | Shown: `plugged.py boot` |
| C7 | Unsaved work in Text and Drawing survives closing, "Switch off" and "Start again" | work lost without a question | Shown: `leaving.py`. Macaw asks by itself, and was not tried |
| C8 | There is always a way to switch it off | a computer that stays on | Shown: the second time it does it |
| C9 | A program in a stall reaches nothing outside of it | one way out | 83 tries without success, and the kernel's test bench. **This claim failed once before with the same words**, because nobody had thought of the way. It holds for the ways that were tried |
| C10 | Two builds in different folders give the same bytes | other bytes | Shown: `0dbb2642…`, twice. The kernel in it is `048fe9b6…` |
| C11 | What passed on 0.9.3 passes on 0.9.4 | one test that does not | Shown, but for what the test machine lacked: one line of `release.py` (pycdlib), one server of `run.py tls` (tlslite-ng, missing for 0.9.3 as well), and Capstone for `outside/rights.py`, where objdump took its place. **Open:** one round of `desk` out of nine stopped to react, on an earlier build and a busy machine, and did not come back since |

[The findings](findings.md) have the rest, one line each.

## What is needed before anybody relies on it

- A start on a real computer. Nothing here ever ran on one.
- Somebody outside who tries to break 0.9.4.
- Three decisions of Kirtus Justus: a license, who signs for the Shop and where that key lies, and who may change `main`.
