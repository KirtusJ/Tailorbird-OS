# Review 08 · Installed sessions and removable media

29 December 2026 · Primary · development builds only

**One earlier build passed a two-account offline trial. The later build passed installation but stopped before removable media and persistence could be assessed together.** These results apply to the digests below. Repeat against the release image before extending the claim.

## What ran

QEMU 11.1.0, TCG, 896 MiB, UEFI, no network adapter. The guest started from an emulated xHCI USB image, disk 1, and installed to an empty 192 MiB virtio disk, disk 0. QMP verified disposable snapshots. The reported write counts are cumulative operations on those overlays. They measure neither bytes nor changes to the backing image. Each successful installation exported the stopped target to a new file. A separate reader compared its GPT, FAT and EFI to the source. Subsequent boots excluded the install USB.

| Runs | Source | Install result |
|---|---|---|
| usblive01 → usbowner01 | 23cb14a · ecddec30666f400a5125ec6e5514912f52a14264ccf18c51fba9b76f61c741e0 | Source 14 at cancellation, review and completion. Target 0, 0 and 25. |
| usblive03 | Intermediate probe | No completed report available when checked. Its serial trace ends after the USB announcement. Excluded from the pass count. |
| full03 | a4dda9d · ce9ea7517e87fff0eb310085aea4afef230ce692ecc40153d377753fb5df51a3 | Source 6 at live boot, 12 after settling, 14 from opening through cancellation, review and completion. Target 0 throughout those preapproval checkpoints and 27 after confirmation. |

Wrong confirmation was rejected. The earliest target measurement in usblive01 was after cancel. Neither trial proves the live session performed zero writes. Both reported unchanged source and target backing files.

## Installed behavior

In usbowner01 the owner enrolled, locked the desktop, failed an unlock and successfully resumed. Changing the wallpaper, previewing the black screen and waking restored the selected background. Terminal showed local Taylor storage information, the synthetic note and offline Tally installation. A separate cold boot rejected a wrong password and then reopened the account. The note matched, Tally was still installed and pressing Space displayed a count of 1. This demonstrates installation persistence, not persistence of that later count.

Another cold boot began from the same enrolled image. F2 rejected incorrect owner approval, accepted the owner and created a second account. Its Terminal could not read the first note, could write its own and listed Tally as available. The independent reader verified distinct markers in both slots, with 272 and 266 authenticated blocks, and found no planted markers in raw storage. This sample does not establish blanket confidentiality or password recovery.

In full03 the installer verified disk 0. The cold boot reached account setup, saved an owner, opened private files and passed lock, unlock, background and wake checks. The screenshot shows the local profile warning, 24 MB free of 29 MB and installed Tally 1.0. The run then timed out waiting for a disk record. It did not reach subsequent cold login, second profile or authenticated readback.

## USB test correction

The controller reported a QEMU USB drive. The test waited for a disk entry before opening Files, while the disk service discovers attached devices on a disk-list request. The revised helper opens Files and Disks and USB after controller detection, then still requires a disk entry. Check the selected FAT12 device and explicit eject confirmation in the two screenshots. A changed frame alone does not prove a successful eject.

## Recheck

Run the adjacent digest.py with Python 3.11 or newer and the retained lab runs directory as its sole argument. It rechecks original image hashes, the exported targets, screenshots, snapshot flags, source absence at cold boot and counter samples. Compare output to evidence.json. Visual observations include owner-shop, reopen-readback, reopen-count and second-separate from usbowner01, plus install-done, owner-shop and owner-failure from full03. The digest contains screenshot hashes, not personal data or credentials.

For a new independent VM run, use the Primary installed.py helper on a verified fresh build with --external and --second-user. Supply a new output name. Record failures separately and keep the original reports unchanged.

## Related evidence

[Evidence digest](evidence.json) · [Read-only checker](digest.py) · [Installed-session helper](../../lab/installed.py)
