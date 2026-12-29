# Cold starts, interrupted saves and recovery

Run from the root on x86-64 Linux. Supply a pristine, trusted live ISO as a regular file. Tests write only to disposable copies and blank virtual disks. Every guest uses a fresh OVMF variable store, q35, two CPUs and no network. No disk is mounted on the host. The tests never need real accounts or personal files.

Use Python 3.11+ and QEMU with blklogwrites and OVMF. On Debian the emulator and firmware packages are `qemu-system-x86` and `ovmf`. For the workday and maintenance tests also install `mtools` and `dosfstools`. The workday test uses Pillow. Set `OVMF_DIR` for a nonstandard firmware folder. The defaults are 1024 MiB and TCG. `TB_TEST_RAM` sets guest memory in MiB. Output directories and disk copies use temporary storage.

```sh
python3 tests/powercut/capacity.py made.iso
python3 tests/powercut/run.py made.iso --recovery-stops
python3 tests/powercut/growth.py made.iso
python3 tests/powercut/workday.py made.iso --installed
python3 tests/powercut/maintenance.py made.iso
```

## What each result means

### D05 and G7 · save, stop, restart

[run.py](run.py) boots the desktop and uses Terminal to select Taylor's built-in console on a disposable live copy. It creates two notes. The control stays unchanged throughout. The other gets a replacement spanning two sectors. The test checks exact console text and directory sizes, including the final newline. The fixture text uses no spaces because the console renders some control bytes as spaces. No guest program is replaced.

* **Actual stop.** QEMU limits writes to one request per second. The host kills the VM after observing the replacement data, requires the stopped disk to contain those bytes and the trace to end at that request, then cold-boots twice. Both boots must recover the previous note. Use `--live-only` to run just this part.
* **Recorded persistence.** The host records complete requests and flushes with [QEMU blklogwrites](https://www.qemu.org/docs/master/interop/qemu-storage-daemon-qmp-ref.html). Replaying the entire trace must yield the same SHA-256 as the abruptly stopped disk. The host ends the VM when it receives the save acknowledgement, without sending another guest command. A confirmed change must survive a cold boot. The test also boots each prefix of the chosen save, a record without its data, two partial writes, and three seeded sector selections. It holds completed earlier flushes fixed. The old or complete new revision can be legitimate before the flush. A mixture, unreadable file or loss of the control fails.
* **Two losses.** Persist only the first save's name record, then observe that the old text is back. Ask for the same new text under a different name. Require actual reuse of the same data block. Keep the second save's data without its record, including the effects of prior recovery. Cold boot must still show the old text under its original name. The retry must appear only in the completed retry case. Each recorded request boundary during recovery is also booted.
* **Additional stops on a repaired build.** With `--recovery-stops` the host starts two more VMs from the first record-only state. One is stopped when the cleanup write is logged. A flush may already have been issued, so read the printed request list. The other is stopped while saving the second name, after its data and before its record. The actual cleanup and reuse requests must match the reference trace. These tests require a single cleared record and flush. Run without the option for the original 1.1 control, which lacks that repair.

A missed timing window, unexpected trace or different block allocation is inconclusive and exits nonzero. Count the reported cases for that run. A cleanup write and flush add two cases on the repaired path. Different schedules can select identical disk bytes. Counts describe coverage, not failure probabilities. The trace test targets the current live shelf's 4096-byte records and 512-byte sectors. It does not test writes through an encrypted profile, every possible reorder, real device caches or loss of power to the host.

### D06 · a larger disk

[growth.py](growth.py) enlarges the populated live copy by 64 MiB. The host checks the protective MBR, both partition arrays, header and array checksums, the new end of the disk, identity and unchanged foreign entries. A note written before growth and one written after must both survive another boot. The reported blocks describe partition capacity. Neither note is required to occupy the newly added area.

### D09 · update space and fallback

[capacity.py](capacity.py) runs without QEMU. It checks the GPT, El Torito boot pointer, ISO 9660 loader extent, mirrored FAT allocation, loader chain and room for a backup and staging a same-size replacement. As in Terminal, reserve one more cluster for possible directory growth. It expects the distribution's hybrid live layout. Passing on a fresh disk gives no guarantee about older or already occupied partitions.

[maintenance.py](maintenance.py) uses the Terminal update command. It stops QEMU during staging, checks old and partially staged bytes, retries and tests ordinary boot and explicit selection of BEFORE.EFI from an English OVMF menu. It checks a note and a voice preference on the same live disk. A second argument supplies the new ISO for a cross-version trial. If the two loaders differ but have the same version label, the test also compares one differing source file from the running system. If both loaders are identical it requires the active allocation to move. In that case the firmware menu selection is the only way to distinguish the boot paths. Use two trusted inputs. One successful interruption point leaves other timings open. Manual firmware selection requires a person and firmware support. This test makes no statement about publisher identity or automatic rollback.

### D14 and D15 · recover work from another disk

[workday.py](workday.py) uses a 1280 × 800 desktop. It creates a Lattice record, saves an OpenRaster picture in Macaw and edits a note in Mockingbird. It backs up two note revisions, the JSON and the picture, then reopens the work and restores the earlier note. It removes the source disk before restoration. With `--installed` it installs onto a new 192 MiB virtual disk and creates a temporary local account. Without that option the target is a new live copy. It reboots without the backup and exports to another empty volume for comparison. It compares every byte, the record and every pixel of both the merged image and the layer. Optionally pass `--lattice /path/to/lattice` for a desktop import and `--shots NEW_DIRECTORY` to keep diagnostic screenshots.

**External FAT copies are readable without signing in.** This exercise uses synthetic files. It gives no assurance about encrypted backups, recovery of forgotten passwords, laptops or physical USB devices. Screenshots depend on desktop geometry, labels and timing. Inspect a failed step before drawing a product conclusion.
