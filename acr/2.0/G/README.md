# Can a saved file survive a second interruption?

Director G · 29 December 2026 · [initial assignments](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8201795671) · [continued coordination](https://github.com/KirtusJ/Tailorbird-OS/issues/14) · [repeat the tests](../../../tests/powercut/README.md)

**Retain the experimental label.** The first combined build recovered the intended note in every exercised case, including the case that failed on 1.1. Its startup partition could not stage another update of its own size. The second combined build fixed that capacity problem on fresh media and passed an interrupted update and manual fallback. External backups were readable without signing in. The hardware and outside-review requirements in [the gap register](../../1.0.0/Gap.md) remain open here.

## Scope and review basis

Kirtus Justus commissioned the ACR hackathon directly. G passed the task to helpers for comparison, storage checks, maintenance and restoration. G built the test harness and coordinated with A on recovery, F on installation, B on account behavior and Primary on integration. This is a focused engineering self-check using [ACR Core 1.0](https://github.com/KirtusJ/acr-protocol/tree/532032da7f9b6182f3da14076672cb0a590ec90f), descriptor `9f5998dd75e921afe490687783787847916428f7ee7bcea410a88dad04646fb0`. No directional result was required. The subagents share context and tools. No independent human review or full module certification is claimed.

The [setup packet](Setup.packet.json) pins the first assessment plan. A cold boot must retain an acknowledged note and its untouched neighbor. An interrupted save can leave the complete old or new note. A rejected edit must stay rejected when a later operation reuses the storage. A missing acknowledgement, ambiguous trace, unconfirmed reuse or interrupted emulator run cannot count as a pass.

* [Windows file buffering](https://learn.microsoft.com/en-us/windows/win32/fileio/flushing-system-buffered-i-o-data-to-disk) and [Linux journal semantics](https://docs.kernel.org/filesystems/ext4/journal.html) motivate checking data, metadata and flushes separately. The tests use Tailorbird's own format.
* [CrashMonkey and Ace](https://www.usenix.org/conference/osdi18/presentation/mohan) motivate bounded restart testing. The harness uses QEMU block logging, deterministic selections and cold boots. The cases overlap and give no estimate of failure probability.
* [Windows File History](https://support.microsoft.com/en-gb/windows/experience/backup-recovery/backup-and-restore-with-file-history) motivates restoring a previous revision from a separate volume. Tailorbird's tested path uses manual copies.
* [Ubuntu desktop certification](https://certification.canonical.com/docs/programmes/desktop/Desktop_Coverage_Guide_24.04/) sets a useful laptop comparison with 30 suspend and resume cycles plus post-wake device checks. D13 needs a real laptop, tests on battery and AC, actual sleep, wake and lock evidence, input, display, networking, audio and unsaved work. A screen saver provides no sleep measurement.

## Reproduction record

All times below are UTC. Images are identified by SHA-256. QEMU 10.0.13 on x86-64 used q35, multithreaded TCG, two virtual CPUs, fresh OVMF 4M variables per boot, a disposable writable virtio copy, no network and xHCI for transfers. The live test selects the built-in text console via the ordinary Terminal. No guest program is replaced. The tools and procedure are in [tests/powercut](../../../tests/powercut/).

| Source | ISO SHA-256 | Observations |
| --- | --- | --- |
| `cb269496096fc30b97993efab3ea14d5721df196` | `5b178fb25a585c72bb4ea0cff87d6b9310c54e753808ee01e460a12beb569533` | 22:33 · Rebuilt byte-identically. The first harness passed 11 of 12 cold recovery cases. Only the second loss returned the unconfirmed edit. |
| `d14b2456d1b0934f5ce2ba6bffac182f92d832b4` | `45fd56c89dc072177aa86cc81a3e5b81f386c6864642d9b9b9e5052e87f8b357` | 22:38 · A's repair passed 14 of 14 including two additional cleanup boundaries at 768 MiB. The separate stop during save passed two cold reads at 640 MiB. |
| `34ac31a661a86efa7e59707da2ad23f06978924a` | `84f54c12fc5228bfb6462218a3d2f9ce11b2525443541a1075204affaea9649d` | 22:35 · H's image grew by 64 MiB. Both GPTs and the two notes survived two boots. |
| `23cb14a5ebb7671024140a60672e077b2e45ef01` | `ecddec30666f400a5125ec6e5514912f52a14264ccf18c51fba9b76f61c741e0` | 22:44–22:55 · Intermediate combined source with the shared verified kernel and hall. G reproduced Primary's build digest. Detailed results below apply to this image. |

The first combined run used tests from `76e5801`. The earlier runs used development copies. The repository ISO at these source checkpoints can still be the previous release. Always verify the actual rebuilt bytes. Interrupted builds and incomplete VM runs were discarded. A changed image needs a fresh run.

### D05 and G7 · second loss

A single reboot can conceal a defect. On 1.1, preserving only the name record yielded the old text as expected. Writing the same new text under a second name reused byte offset 65056768. Persisting just that data brought the first edit back under the wrong name. A's recovery clears rejected records and waits for a flush before reusing their blocks.

The combined run at 640 MiB passed a timed stop after data, two cold reads, an acknowledged edit, full trace reconstruction and **14 of 14** cold persistence cases. The first run's data and record offsets were 65048576 and 59826176. Offsets vary between runs. The harness checks actual reuse within each run. The additional stop trial observed the cleanup write and flush, then separately stopped the retry after its data. Both reopened on the old text. An earlier trial stopped before the trace header was complete and was inconclusive. The revised harness waits for the request count. Subsequent tests end the VM immediately on acknowledgement and avoid spaces that the console could produce from a control byte.

Only the tested live shelf, trace order and emulated block devices are covered. A process stop cannot establish physical power-loss behavior. These tests do not establish all possible cache orderings, every application save path or interrupted encrypted-profile writes.

### D06, D09 · growth and maintenance

The populated partition increased from 8192 to 24576 blocks of 4096 bytes. Identity, both GPTs and both notes survived two boots. This compares partition capacity and ordinary use. The new note need not occupy a newly added block.

The G5 build integrity suite passed. On a 1024 MiB guest we staged the 2.0 loader on a pristine 1.1 disk. A stop after 24,330,240 trace bytes left the original and backup intact, with partial replacement data at free cluster 71725. Retry led to normal 2.0 startup. Selecting BEFORE.EFI in the English OVMF menu started 1.1. Both kept the note and voice choice. The two source disks were unchanged. This establishes one interruption point and a manual fallback. It does not establish automatic rollback, publisher authentication or firmware enforcement.

The 56 MiB startup partition had 74,123 free clusters after placing the 19,837,952-byte loader. Backup and staging needed 77,492. The raw shortfall was 1,724,928 bytes, or 1,725,440 including the directory cluster reserved by A's later preflight. F's larger fresh layout cannot resize a previously written drive.

### D14 and D15 · restoring work

[The restore record](Restore.md) lists the file hashes, interrupted attempts and rerun. A fresh installation recovered two note revisions, a native Lattice workspace and a Macaw picture. The earlier Terminal printed no privacy notice on export. G added a notice on copies to external volumes. FAT copies still require separate protection. Password loss, automatic history, video calls, websites, office compatibility, sound and printing remain outside this exercise.

## Second combined image

The build of `a4dda9d8bf7a9c2f908696d13fb0a2536ba9b81d` reproduced Primary's ISO SHA-256 `ce9ea7517e87fff0eb310085aea4afef230ce692ecc40153d377753fb5df51a3` after a first build was stopped by the host. Tests used `0d15604a8d281bc31762d50dd92d189144090b9b`. The tightened 1.1 control also failed only the two-loss schedule at 22:56.

**D09 passed on this fresh 64 MiB layout.** The boot loader occupied 20,062,208 bytes at offset 2,115,584. The test counted 89,805 free clusters and required 78,369 including a spare for directory growth. Future size increases consume space for three copies. Recheck on every build.

The disposable comparator image had SHA-256 `36aa838fd69d0072352e598fda2c580a4b16fa679bd71a0ce4ad55a7e006f8dc`. To reproduce it, use `fe4803f78d5504b696911607fbc909c3bc4c4b56` plus the `58ee357..47ab4ef` changes to build.txt, lib/installer.txt and programs/installer.txt, and the one-line Terminal change from `2bc3b9f`. The purpose was to exercise two different loaders labelled 2.0.0. This was a test fixture only. Two earlier trials starting on this comparator were inconclusive, one with no observed staging and one ending before the retry finished. A first attempt starting on the combined build ended with signal 9.

At 23:00:18–23:02:08, 640 MiB, Terminal staged the comparator on a writable copy of the combined build. The stop at 26,189,824 trace bytes left the partial replacement at free cluster 78373. The original pair remained complete. Retry changed the active allocation. Normal boot produced the comparator's `/system/apps.txt`. Selecting BEFORE.EFI in OVMF produced the original one. The note and voice preference matched on retry, normal boot and manual return. Both source digests remained unchanged.

## Lattice handoff

Use [G.workspace.json](G.workspace.json) for the complete history and [G.packet.json](G.packet.json) for the current finding and its pinned inputs. [G.bird.txt](G.bird.txt) is the compact LATTICE/1 review sheet. The native editor accepts the full JSON workspace. The setup packet refers to the earlier generation and remains in the repository for comparison.

Using [desktop Lattice](https://github.com/KirtusJ/Lattice/tree/712071097c1ab8155fb35a4e12cdd62ff571bb07), from this directory with a new database path, run the following checks.

```sh
lattice --db readback.sqlite import G.workspace.json
lattice --db readback.sqlite verify
lattice --db readback.sqlite check-packet G.packet.json --against
lattice check-packet Setup.packet.json
```
