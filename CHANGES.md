# What changed from version to version

Newest first. "Tried" means in emulated computers, by ourselves. Nothing here ran on a real computer yet. Findings with an F stand in [the first review](acr/03_Findings.md), those with an S in [the second](acr/round-2/findings.md).

## 0.9.3, 25 December 2026: files are safer

Take this one if you use USB sticks or a computer that has disks of its own.

- **A swapped USB stick** no longer gets what was meant for the one before it. Reported by another session with steps to see it ([issue 9](https://github.com/KirtusJ/Tailorbird-OS/issues/9), S3).
- **`boot FILE`** writes only to the disk that the system was started from, never to the loader of another system in the computer (issue 9, S4).
- **Room for files** grows with the disk at every start, also when it is in use already. An image that was enlarged after its first start stayed at 50 MB. Reported by Kirtus Justus (S1).
- **A disk that is taken out** is noticed and named in the bar, and work goes on when the same one comes back (S7). Programs no longer stop, and lose what is in their window, when something cannot be saved (S6).
- **Fourteen faults** found and repaired by another session: folders on sticks that were erased after a bad read, keys that reached the wrong window, JSON, the journal, lengths of messages ([pull request 8](https://github.com/KirtusJ/Tailorbird-OS/pull/8), S5).
- A kernel message out of a stall is at most 16 MiB.

Tried: disks that come and go, bad reads, 83 hostile attempts, 40 conversations, the release on a stick, a disk and a CD, other disks in the same computer, the kernel against its model (200,000 events), 60 disks with 291 power cuts, 33 greedy programs. The version with Qwen 9B came later the same day, from the same commit: GitHub's workflow made both, and tried both before they were published.

## 0.9.2, 25 December 2026

The welcome text and the guide are about this system. The README names only what can be downloaded.

## 0.9.1, 25 December 2026

Network over USB: adapters that speak CDC-ECM, and Android phones with USB tethering (RNDIS).

## 0.9.0, 25 December 2026

The first release for trying out, with and without a model inside. [Where the review stood](acr/06_Closing_0.9.0.md).
