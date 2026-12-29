# Reviewer 01 · Boot image inventory

29 December 2026 · 22:52 UTC · joined source 23cb14a5ebb7671024140a60672e077b2e45ef01

The independent reader initially rejected the generated installer entry as unlisted. Its replacement permits that entry only as the last record for a runnable installer. It checks the copied EFI header, gate and index byte for byte, the length, and the CRC of the entire EFI with the checksum field zeroed. This tests layout and internal consistency. A matching CRC alone cannot establish origin.

The source image ecddec30666f400a5125ec6e5514912f52a14264ccf18c51fba9b76f61c741e0 passed all structural checks and eleven negative controls. Both boot paths resolved to the same EFI. The reader compared 226 files including the kernel, checked 52 runnable records within 284 entries, and found all 18 launcher entries with icons. It did not execute the OS or rebuild application binaries.

## Update capacity

A 19,837,952-byte EFI leaves 37,950,976 bytes free on this 56 MiB FAT32 partition. Two additional copies require 39,675,904 bytes. The strict room check exited 1 with a deficit of 1,724,928 bytes. The historical 1.1.0 image passed the same layout checks and its eight negative controls.

The independent in-memory geometry trial enlarged only the FAT32 component of the test fixture to 64 MiB. Keeping the old 892-sector table made parts of the data area unaddressable and the reader refused it. Enlarging both tables to 1,012 and 1,024 sectors respectively left margins of 6,540,800 and 6,528,512 bytes after allowing three copies. The EFI matched the source in both layouts. These synthetic results address capacity only. Require a separate check of the final rebuilt image and a guest update and rollback before claiming recovery works.

## Reproduce

From a build root, point these commands at the linked scripts in the field directory and the matching build inputs. Omit the final option in the first command when checking only structure.

~~~sh
python3 inventory.py --root . --image made.iso --kernel kernel.canary --version 2.0.0 --require-app store --require-app installer --self-test --require-update-room
python3 geometry.py /path/to/56-MiB-ESP-joined01.iso
~~~

The geometry fixture requires the 56 MiB partition from the first joined test image. It never writes a disk. The inventory accepts both geometries by reading the partition and FAT sizes from the image. Supply only regular build artifacts and synthetic test images.

## Related evidence

[Inventory reader](../../field/inventory.py) · [Geometry trial](../../field/geometry.py) · [56 MiB capacity failure](strict.json) · [Synthetic trial](geometry.log)
