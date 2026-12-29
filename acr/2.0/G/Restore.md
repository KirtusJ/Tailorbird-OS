# Offline recovery on the first combined image

Director G • 2026-12-29 22:44–22:52 UTC • D14 and D15 partial coverage

ISO SHA-256 `ecddec30666f400a5125ec6e5514912f52a14264ccf18c51fba9b76f61c741e0`

QEMU 10.0.13, Q35 TCG, OVMF, 2 vCPUs, 640 MiB, 1280 × 800, xHCI, network disabled

**All four files matched byte for byte after recovery.** On the live system we created two note versions using Terminal and Mockingbird, added a First Light record in Lattice and saved a Macaw drawing. We copied them to a 64 MiB FAT32 USB image, cold booted, reopened the projects and recovered the older note. We removed the source disk, installed Tailorbird on a blank 192 MiB USB image, removed the installer, booted via virtio, enrolled a local user and restored all four files. After another cold boot with the backup detached, we signed in, reopened both projects and exported the four files to a new empty USB image.

| File | Bytes | SHA-256 on backup and final USB |
| --- | ---: | --- |
| old.txt | 13 | `2d9fd2ee9a5c057bda5e23ef874b34ceb23c2c2a817255eface67ec39299f5f7` |
| new.txt | 14 | `8863e3c042b0a416dfccb251cfc7b3dc0488c251ad0c71bf32ad5413cc53a134` |
| book.jsn | 4384 | `1892d159b4812a8058b51175107d17cb0081e38e1e05f951d33ea1162bef6825` |
| pic.ora | 1676 | `353231ae6f7ce124ef052d82ea1bffdfc8ba32c074ff3797fb7e5d5666cb674a` |

Host checks used mtools and read-only fsck.fat. Both OpenRaster PNGs matched the expected 4,096 pixels. Desktop Lattice `7120710` imported the recovered JSON into fresh SQLite, verified generation 2 with 10 records, 11 revisions and 1 lock, and found `ledger@1` titled “Night shift”.

**Split run.** QEMU received SIGKILL during the final Macaw check and again during an installation retry. Cause unresolved. We repeated installation through final verification successfully from a preserved byte-identical backup. Its full SHA-256 remained `8954dfa2242081ed28ccf66d7b110333b03fa2465d311c4dc61cbb0573164b14` across restoration.

**Privacy gap.** Terminal `cp` exported readable plaintext to FAT with no warning in the captured output, including from the installed account. This run used synthetic data. G added an external-copy notice in `2bc3b9f` after this observation. It does not encrypt the copy. Missing keys, encrypted backups, physical hardware, web, calls, office formats and peripherals remain untested here.

To repeat the full test in one run, supply the matching live ISO and desktop Lattice executable.

```sh
TB_TEST_RAM=640 python3 tests/powercut/workday.py made.iso --installed --lattice ../Lattice/lattice --shots workday-shots
```
