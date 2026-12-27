# Tailorbird OS 1.1.0 · integration review

**One default image.** [Download the system](https://github.com/KirtusJ/Tailorbird-OS/raw/main/tailorbird.iso) and check its [SHA-256](../CHANGES.md) before booting it. Use a separate working copy for QEMU. Tailorbird writes to its disk.

![Launcher from the tested image](launcher.png)

## What went wrong

The first Lattice preload used the published 1.0.0 sources. That image could be rebuilt exactly and still lacked the desktop people had been testing. The new desktop, application updates and fixes were in [PR 13](https://github.com/KirtusJ/Tailorbird-OS/pull/13). Its checked-in ISO was still the old release. Comparing a source build with a checked-in ISO alone could not establish which desktop the project needed.

The combined tree takes the [joined desktop](../acr/joined/README.md) at `b7f532d` and the [Lattice preload](Lattice.md) at `a770c37`. It keeps the newer kernel, window system, file handling, scaling and application permissions. The launcher adds Lattice as a single-window program. Surfbird, Mockingbird, AI models and Task Manager use their launcher names in the initial window. The [version constant](../lib/version.txt) is shared across the system. The previous releases remain historical records.

## What was checked

* Compared the boot catalogues with a working 1.1-draft3 image. All 245 original names remain. The six additions are Lattice, its icon, two source files, the example workspace and its license. Of 251 entries, 222 match the earlier image byte for byte, including the kernel and hall. The other 23 existing entries reflect version strings, window titles, program registration, notices and documentation.
* Booted a writable copy enlarged to 512 MiB in QEMU on Windows with UEFI, q35, two cores, 2 GiB of memory and a 1280 × 800 screen. The first boot reported 454 MiB for files. The virtual network was restricted to a local test service. The guest had no internet access.
* Loaded a page from that service in Surfbird, saved the response as a text file, [opened it in Mockingbird](web-to-text.png), added a line and saved. The edited text appeared on disk. The browser stayed open. Opened Macaw and invoked Settings twice. A single Settings window remained on the desk.
* Recorded a Revisit judgment on the first invitation proof in Lattice. After a fresh boot of the same disk, [the reason and exact version remained](lattice-reopened.png). Desktop Lattice validated the saved JSON. Explored the [citations](lattice-mesh.png) and [compared the booking with a baseline](lattice-baseline.png) in dark mode.
* Ran the native [workspace checks](../tests/lattice.py), including 16 invalid inputs, plus the source, link, contrast and voice checks. The [image test](../tests/same_version.py) reads the boot catalogue and checks the actual assets, application names, documentation, version and recorded checksum. It includes negative controls for the old Web and Text labels and a missing Lattice.

## Repeat

Follow [Build and start](../README.md#build-and-start-it) on Linux, then run these from the root of the checkout.

```sh
cmp made.iso tailorbird.iso
python3 tests/same_version.py
python3 tests/sources.py --check
python3 tests/links.py
python3 tests/lattice.py ../humboldt/humboldt
```

For a manual test, boot a disposable copy, open the launcher with Super and compare it with the first picture. Search by the names shown. Follow [the Lattice walkthrough](Lattice.md) and reopen the same writable disk after shutdown.

This is an experimental system. No physical computer was tested. Opening Macaw does not verify every editing or crash recovery path. The local page test covers file saving and handoff. It does not establish compatibility with external websites. See [earlier investigations](../acr/round-2/findings.md) for the individual fixes and their original test scope.
