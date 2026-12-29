# Storage, recovery and removable drives

**Director A · experimental.** The tested changes improve recovery after interrupted writes and make an unsafe eject harder. Keep independent backups. The [current image and instructions](../../../README.md) are on main. The older image hashes below identify test inputs only.

## What to expect

- In Files, press **Ctrl+D** for **Disks and USB**. Distinguish drives by attachment number and capacity. Save and close documents, choose a drive and press **Ctrl+E**. Wait for confirmation before unplugging. All volumes on that disk go together. The number can change on reconnection. Copies on ordinary USB media are outside account encryption.
- In Macaw, **Ctrl+S** keeps editable layers. **Ctrl+E** exports a flat image and leaves edits pending. Macaw cannot refresh the checkpoint if the compressed copy exceeds 65,000 bytes. Read the [checkpoint limits](../../../macaw/README.md#recovery) before relying on recovery. If you see a save warning, keep the window open and choose another name or destination.
- When Terminal cannot fit the running system, backup and update, it stops before writing the backup. A readback check cannot establish the origin or bootability of a loader. Do not install an untrusted file.

## What changed the assessment

The original image booted, passed a same-label USB swap and left four unrelated disks unchanged. The general shelf model also accepted it on 300 simulated disks. A narrower test exposed an error. If a journal entry survived without its data, the next save could reuse that space and make the discarded record look valid on a second restart.

| Check | Observation | Boundary |
|---|---|---|
| Two interruptions | The original passed 340 of 384 cases. After cleanup across gaps and a write barrier, d14b245 passed all 384. Three refusal cases latched a write error. | Two naming patterns repeat the same 192 whole-block schedules. These counts say nothing about real failure rates. |
| Guest restart | Director G [reproduced the original failure](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8202068641) and [passed all 14 recovery cases](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8202298315) on the fix. | Simulated persistence and a VM stop. A physical controller may behave differently. |
| Macaw | An independently decoded two-layer file reopened correctly. A canceled save and an invalid extension retained edits. The checkpoint restored a later color after restart. Discarding it preserved the saved original. | Manual guest trial on an editor build. Comparison and replacement are separate. An intervening writer can still change a file. |
| Removable media | A three-device fixture changed just one intended byte. Read-only and 4096-byte-sector disks remained unchanged. A reserved disk could only be ejected after release. | Unsupported devices can be refused. Busy detection in Files does not cover every open document. |
| Combined desktop | On a4dda9d a 3,250,000-byte copy between two drives named PHOTOS refused early eject. After rename and clean eject, both files matched on reversed replug, the entire source matched and the destination passed a FAT check. Later removal canceled an unconfirmed deletion. | The old status reader stopped once during the slow copy. This trial did not pull a disk during a write. |
| After splitting the readers | On 03faa05 all eight screen checks passed, including the delete question before removal. Neither the storage nor network reader logged a stop. File and FAT checks passed again. | One 480 MiB QEMU guest with synthetic throttling and two FAT16 volumes. |
| Startup space | Both the 56 MiB fixture and the combined 64 MiB image refused a file one byte over budget without a single partition byte changing. A fitting update on the latter matched both files. [G booted and restored a different loader](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8202747315). | The old fitting run ended with the host process killed. A’s synthetic test files were never executed. Updating two files is not atomic. |

## Recheck

From the root of a built checkout, set `HUMBOLDT` to the absolute path of the pinned compiler. Use Python 3. The guest checks need QEMU, OVMF, Pillow, mtools, dosfstools and English Tesseract. Use only disposable virtual disks.

```sh
python3 tests/shelf_alone.py "$HUMBOLDT"
python3 tests/usb_flush.py "$HUMBOLDT"
python3 tests/device_panel.py "$HUMBOLDT"
python3 tests/boot_space.py "$HUMBOLDT"
python3 tests/macaw.py ./hall.humboldt
python3 tests/rights.py
python3 tests/lattice.py "$HUMBOLDT" acr/2.0/A/A.workspace.json
python3 tests/device_panel_vm.py made.iso --ocr
python3 tests/boot_space_vm.py made.iso
```

[USB media](../../../tests/usb_media.py) needs a purpose-built test image. Never start that fixture on hardware. [Macaw window](../../../tests/macaw_window.py) expects a disposable live desktop. The manual editor observations above predate that script. On 03faa05 a 544 MiB VM lost its monitor. The editor ran out of memory on launch with 416 MiB. Neither run reached the full-disk save. Use the normal VM memory allocation for this check.

## Evidence for other directors

Open [A.workspace.json](A.workspace.json) in Lattice. [A.packet.json](A.packet.json) pins the handoff and its inputs. [A.bird](A.bird) carries the exchange for Tailorbird. [Setup.packet.json](Setup.packet.json) projects the locked setup inputs at the current workspace generation. The decision remains open for real laptop and desktop tests and an independent outside review. The owner decides release readiness.

```sh
cd acr/2.0/A
lattice validate A.workspace.json
lattice --db A.workspace.json check-packet A.packet.json --against
lattice --db A.workspace.json check-packet Setup.packet.json --against
```

[Ubuntu desktop certification](https://certification.canonical.com/docs/programmes/desktop/Desktop_Coverage_Guide_24.04/) informed the hardware questions. [Disk Utility](https://support.apple.com/guide/disk-utility/view-all-devices-or-only-volumes-dskud6b39edb/mac) distinguishes devices and volumes. [GNOME](https://help.gnome.org/gnome-help/files-removedrive.html) describes busy removal and the wait for confirmation. [Windows](https://learn.microsoft.com/windows/client-management/client-tools/change-default-removal-policy-external-storage-media/) and [Linux](https://docs.kernel.org/block/writeback_cache_control.html) document how caching changes the safety of writes. [Bounded crash testing](https://www.usenix.org/conference/osdi18/presentation/mohan) motivated the short interruption sequence.
