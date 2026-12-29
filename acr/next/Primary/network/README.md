# Stock Tailorbird 2.0.0 fetched the pinned Shop files

On 29 December 2026 from 23:34:48 to 23:36:05 UTC, QEMU 11.1.0 booted the stock desktop ISO (SHA-256 `2d6bcd9a27c32465bdbe784df5d83e50ee66361aee47a7dd69b2b25cb67d81a8`). Terminal's existing `get` command retrieved the [catalogue pinned to c93619d](https://raw.githubusercontent.com/KirtusJ/Tailorbird-OS/c93619dda8752b6dc73356e0621f72eb861a9380/store/index.json) and three Tally files in one virtual desktop session. All four guest files matched their Git blobs byte for byte.

| Path under store | Bytes | Guest result |
|---|---:|---|
| index.json | 3,747 | exact |
| tally/package.json | 585 | exact |
| tally/main.txt | 3,979 | exact |
| tally/app.icon | 725 | exact |

The Windows host separately received HTTP 200 and matching bytes over TLS 1.3 for each path. The guest used one virtual Ethernet adapter behind IPv4 user-mode networking with no incoming port forwarding. Its virtual disks were writable snapshots of the ISO and an empty FAT12 fixture. After each GET the test paused the VM and copied the guest-visible FAT volume to a new file. The offline reader verified both allocation tables, the four cumulative file changes, and the catalogue-to-manifest and manifest-to-file SHA-256 links. The original backing files remained unchanged. No downloaded code ran.

The first launch stopped because the host lacked the optional network boot ROM. The successful run disabled network boot for that adapter. QEMU warned that it used a default transfer block size during export. Exact readback of every file provided a separate check.

This demonstrates fetching the selected files on this network. The guest did not report its negotiated cipher. The trial makes no claim about package publisher authentication, rollback protection, automated updates or installing a new app directly from Shop.

[Terminal screen](live02/result-3.png) · [Detailed receipt](live02/report.json) · [Live test](trial.py) · [Offline verification](verify.py)

A [second stock boot](replay.json) using the checked-in harness reproduced the four results during the closing review.

## Replay in Windows

The two replay scripts use this checkout's guest helper and a separate output directory. The original screenshots and five generated FAT snapshots remain in the local lab. The repository contains the terminal frame and receipt. Use a full Git clone including the pinned commit, stock 2.0.0 image, Python 3.11 or later, Git and QEMU. Set TAILORBIRD_QEMU and TAILORBIRD_FIRMWARE as for the [launcher](../../../../docs/launcher-capture.md). Set TAILORBIRD_TRIALS to an existing scratch directory on the E drive. From this directory use a fresh run name.

~~~powershell
python -IB trial.py fresh01
python -IB verify.py fresh01
~~~

The first command makes public GET requests. The second checks the images from the specified run without a network. A successful Terminal request cannot establish a Shop transaction.
