# 6 Where the review stands with 0.9.0

Written on 25 December 2026 for the image `tailorbird.iso` with the checksum `cb534310…fd`, made from commit `eb7ad3e`. It closes this round of the review and not the work.

**0.9.1**, later the same day, adds a network over USB and changes nothing else in the system but three programs (`usb`, `card`, `net`) and the guide. The conversations, the downloads and the release were run again on it, the other tests were not. **0.9.2** changes the welcome text.

| | |
|---|---|
| State | **CLOSED_INCOMPLETE.** The stages that need readers who did not take part were not done, and nothing ran on a real computer |
| Extent | PARTIAL, at the beginning and at the end |
| Who | Claude 1, author and challenger at once: **a self-check**. Judges that others made, and what other sessions found, are named where they count |
| What it is not | It does not say that the system is secure, safe or ready for anybody's only computer |
| Release | 0.9.0, for trying out. The bar for 1.0.0 is [not reached](#the-bar-for-100) |

## The claims

The words are those of [the first page](README.md#claims-and-what-would-count-against-them), which was written before the code.

| | Finding | On what it rests, and what is left |
|---|---|---|
| C1 The kernel touches only its memory and always returns | CONDITIONAL | Canary's checker accepts the module in the image, 208 functions, each always ends. It rests on that checker, and on what the gate promises for its doors, which no checker looks at. The third session checked an earlier module with another build of the checker |
| C2 The rights of the processor are used only in the gate, and all of it is listed | SUPPORTED_IN_SCOPE | Claude 2's judge, on this gate and kernel: GNU `as` makes the same bytes, Capstone finds what [the list](../gate/rights.txt) says and nothing in the kernel. *Scope: this image. For code that a program brings later, see C3* |
| C3 No program runs before its bytes were judged | UNRESOLVED | True in the text, and planted programs were refused in earlier states. Not run again on this image |
| C4 Nothing leaves a stall without a grant | UNRESOLVED | 83 ways were tried on this state and none is open. The list of ways is mine, and nobody else has added to it |
| C5 After a halt nothing more is committed | UNRESOLVED | The kernel agrees with its model there, halts in conversations work. Halts at random moments on two cores were not tried enough to say it |
| C6 After a power cut a file is old or new; without its key a disk shows nothing | first half UNRESOLVED, **second half REFUTED_IN_SCOPE** | 198 power cuts on 40 played disks without a mixture, but not with the whole system. **Nothing on the disk is encrypted** |
| C7 Nothing passes the firewall without a rule; the application never sees a key | UNRESOLVED | 12,000 questions against a second reading. Watching the packets from outside for a long time was not done |
| C8 Models of different makers, one on the machine, and useful without | UNRESOLVED | **On the machine: yes.** Qwen 9B answered in the system, on a machine with KVM. Without any: kits. Over the network: both interfaces with stand-ins only. Nobody here had a key |
| C9 What is shown as done was done | UNRESOLVED | Where it was compared, it held. Not each line was |
| C10 Somebody's computer for the day | UNRESOLVED | It has no Wi-Fi, no sound and no sleep, and no person has tried. I expect "no" for most people today |
| C11 All cores, and a GPU | cores UNRESOLVED, **GPU REFUTED_IN_SCOPE** | The model on this computer works on up to eight cores at once. The gain was not measured against one. There is no driver for a GPU |
| C12 The same image from its sources with Humboldt and Canary alone | SUPPORTED_IN_SCOPE | Built here and on a machine of GitHub: the same bytes. *Scope: on Linux. From inside the system it was not done* |
| C13 A wish becomes an application | UNRESOLVED | From kits, yes, in every run. With a model, we have only stand-ins and what somebody else reported (R3 in [the findings](03_Findings.md)) |

"UNRESOLVED" is no polite "yes". It says that what was done would also look like this if the claim were wrong in a place nobody looked at.

## The model on this computer

It came late, so its own claims were written after a part of the code, and that weakens them.

| | Finding | Evidence |
|---|---|---|
| L1 It calculates what the file says | SUPPORTED_IN_SCOPE | llama.cpp with the same file, 16 next words each: 2B, 4B and 0.8B the same word each time, 9B in 14 of 16. For the 0.8B a third calculation without rounding: ours is as near to it as llama.cpp. 9 of 9 planted faults noticed. *Scope: Q4_K_M files of these four* |
| L2 It answers in the system, without a network | SUPPORTED_IN_SCOPE | 9B, four rented cores with KVM: 179 pieces read in 78 s, then about two words a second |
| L3 What is brought is what was chosen | SUPPORTED_IN_SCOPE | a download with a wrong sum, one that breaks off three times, one too large for the disk, one that nobody has (`tests/gallery.py`). The four checksums in the list were compared with the files of Hugging Face |
| L4 Its answers are right | not claimed | They are often wrong, and the system says so |

## The bar for 1.0.0

| | Reached? |
|---|---|
| R1 nothing old stopped working | On this state: conversations (36, from four kinds of disks), hostile, greedy, hall, files, network state, the release in five forms. **Not run again:** damaged settings, the tour of windows, the kernel's model, `lossy`, `itself` |
| R2 files after power cuts | on played disks, not with the whole system |
| R3 speed of writing | measured in the emulator |
| R4 encryption | **no** |
| R5 devices | 25 emulated machines. No real one |
| R6 cores | not measured |
| R7 greedy programs | yes, 33 of 33 rounds |
| R8, R9 outcomes, and nothing beyond what was allowed | with stand-ins, yes |
| R10 same bytes | yes, on two machines; not from inside |
| R11 separate readers | **no.** Other sessions and reviews found F4, F30 to F36 and F49 to F51, which shows how much such readers are worth |
| R12 what is missing is said first | yes: README, release notes, guide |
| R13 beside what professionals use | [the comparison](05_Quality.md): Q7, Q8 and Q10 are not there |
| R14 the look of the family | the emblem, yes |

## What the round taught

- The worst faults lay between parts that were each right: numbers of processes that are given again, memory that is shared, an answer in words where a number was expected.
- Three tests looked good and showed nothing: programs that all ended for the wrong reason, a comparison that missed five of six planted faults, a conversation whose end nobody recognised. Each was found by planting or by somebody else's machine.
- The slow machine of this workshop hid what a fast one showed at once. Decisive runs belong on GitHub's machines, where anybody can read them.

## Next, in this order

1. Real hardware, by a person: does it start, which card, which trackpad. One evening of that is worth more than anything below.
2. Wi-Fi, trackpads over I2C, the state of the battery.
3. Encryption of the disk, and a password.
4. Separate readers for C3 to C7.
5. A real model over the network, with a key that somebody lends for it, and a list of wishes for C13 that is written before.
