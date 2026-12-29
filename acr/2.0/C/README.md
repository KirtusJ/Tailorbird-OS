# Director C · Shop on Tailorbird OS 2.0

[How to use Shop](../../../docs/shop.md) · [Recorded checks](Checks.txt) · [Coordination](https://github.com/KirtusJ/Tailorbird-OS/issues/14) · [Earlier decisions](https://github.com/KirtusJ/Tailorbird-OS/issues/12)

**D07 has positive evidence for three offline apps. D08 establishes the image-only boundary.** Focus, Convert and Tally are part of the system image. The Shop window and Terminal share a service, which also launches installed apps for the desktop. Type `open shop` in Taylor. No model or network is required.

![Shop opened from Terminal in a 1024 × 768 disconnected QEMU desktop on c757e70](Shop.png)

## What the evidence supports

This is a focused, partial adversarial claim review on 29 December 2026. Kirtus Justus commissioned the review. Director C and seven AI collaborators worked on implementation, tests, documentation and follow-up review. They shared project context or files. Separate readings and test oracles increase coverage, but provide no blinded human evaluation. Release authority stays with the integrator.

| Question | Observed result | Remaining limit |
|---|---|---|
| Can a first-time user find and use the bundled apps? | A new owner installed and opened Tally. The launcher reopened the saved count. Taylor opened Shop without a model. In a separate 1024 × 768 run, Focus counted down and Convert gave 0 °C and 273.15 K for 32 °F. | No online store, purchasing, third-party feed or software update service. |
| Is the displayed choice the one that takes effect? | Cancel left the install available. A Terminal install dismissed an outstanding window decision. A stale completion number was refused. Reopening a hidden app raised its existing window. | Receipt numbers serialize Shop work. A separate program can still change the filesystem. |
| What survives removal? | Repair restored changed program files. Normal removal kept Tally data. Reinstall showed 1, including on the owner's return after another user signed out. The second user saw an empty installation list and installed only Focus. | The two-profile result is for the actual installed combination below. User documents and whole-machine backup were outside this check. |
| Can a stray Enter erase a count? | Two screenshots of the second decision were byte-identical across Enter. Ctrl+Delete then removed the app and its saved data. Reinstall showed 0. A separate observer checked deletion after reboot. | The erase test used disposable data. There is no promise of physical media sanitization. |
| Does a failed operation look successful? | Malformed lists blocked launch and changes. Failed writes did not publish a new installation. Failure to confirm cleanup was visible. All nine seeded host faults were detected, up from six of the first eight. | An interrupted change may leave unlisted files. No exhaustive power-cut study of Shop. |
| Where does execution come from? | Ten bundle files, three compiled Humboldt programs and three native sections matched their build inputs. Active versions and assets were checked against the image. The apps had separate data folders and lacked network permission. | Matching the supplied image cannot authenticate its publisher. No independent signing authority, earlier version selector or rollback channel was exercised. |

## What changed the conclusion

The [starting image](https://github.com/KirtusJ/Tailorbird-OS/commit/cb269496096fc30b97993efab3ea14d5721df196) reproduced at SHA-256 `5b178fb25a585c72bb4ea0cff87d6b9310c54e753808ee01e460a12beb569533`. Its 251 records contained no working Shop. Launcher search and Taylor could not open it.

An early zero-space test passed while another test at **12 KiB free** failed. Three files fit, but the installed list needed another block. Shop now includes that block in the estimate, checks real writes, then verifies the list before publishing. Removing one of several apps on a full disk explains the 4 KiB needed for a replacement list. Releasing space and retrying worked.

A later test of the total free space failed once. Six instrumented starts observed journal writes around the fill operation and retained all 12,288 bytes on refusal. The cause of that one failure remains uncertain. The observer now waits for journal creation, verifies the total and checks that no Tally files or folder appeared. The four-boot run passed. A separate check found that a malformed yet readable list could stop the GUI while Terminal still changed it. The worker, launch and listing paths now share the same validation. Seven malformed variants left the list unchanged.

## Which build was tested

These are historical test inputs. Use the release on main for installation. A pass belongs to the image in its row.

| Source or fixture | SHA-256 | Scope |
|---|---|---|
| [C d0e73d2](https://github.com/KirtusJ/Tailorbird-OS/commit/d0e73d2f99a3036a891620aa046398a4da608dcc) | `c65259735b2def67e8548b9d8699d3fec37c2ba2adca6f1a7de29ada9d4641b0` | Catalog, compiled files and host checks. One initial GUI run lost its monitor after reinstall. |
| C d0e73d2 with observer | `2ec1d6a97ce22904146e5ea6b90031c0f8eaaa6030fb037d5c83f546b051ff33` | Four boots on one initially blank 89 MiB volume, 1536 MiB RAM. The observer is absent from normal images. |
| [Primary 23cb14a](https://github.com/KirtusJ/Tailorbird-OS/commit/23cb14a5ebb7671024140a60672e077b2e45ef01) plus C d0e73d2 Shop files | `7af6697a078112e55eadd17e9487f646fc051f8d430467bee8d47268f8224050` | Actual installer from read-only CD, unrelated synthetic disk and blank 192 MiB target. Zero writes before consent. Only the target received writes afterward. |
| Result before first boot | `339e12856ab1d349afea3540de41a1aa82e0583768cd0d3210c701cbf8fd5d5a` | Three offline boots, 896 MiB, 1280 × 800, 25 visible checks and separate stopped-disk profile checks. |
| [C c757e70](https://github.com/KirtusJ/Tailorbird-OS/commit/c757e7034db32612b4fe3bcd8e9030617ea97fac) | `752380aa9cd702190fd5ca61bed21fe755d75bb6c2c52e5bdca809a34812cb47` | Terminal alias and Repair hint. 512 MiB, 1024 × 768 keyboard run. The requested 800 × 600 mode fell back to 1920 × 1200, where only a partial run completed before the monitor closed. |

Linux, QEMU 10.0.13, q35, OVMF, two emulated max CPUs, TCG, virtio storage, VGA, no NIC. The installer harness used a local stdio monitor adapter. Humboldt 32e42db and Canary 40454ed built the C baseline. The joined build reused the independently identified hall beginning 9127dc66 and kernel beginning cbe3317f. A later integration [a4dda9d](https://github.com/KirtusJ/Tailorbird-OS/commit/a4dda9d8bf7a9c2f908696d13fb0a2536ba9b81d) also rebuilt to Primary's `ce9ea7517e87fff0eb310085aea4afef230ce692ecc40153d377753fb5df51a3` and passed the catalog and compiled-file comparisons. Later integrated results belong in the rendezvous and release checks.

## Repeat on the intended image

Run after building from the corresponding source. Use a new output directory. These checks are offline. The GUI smoke uses screenshots, English Tesseract and Pillow. Review the screens when OCR fails. The profile checks use Python cryptography and synthetic credentials. The observer and installed-profile tests exercise different paths.

```sh
python3 tests/shop_catalog.py ../humboldt/humboldt --image made.iso
python3 tests/shop_service.py ./hall.humboldt --mutations
python3 tests/shop_apps.py ../humboldt/humboldt
python3 tests/shop.py ../humboldt/humboldt
python3 tests/shop_ui.py made.iso --out shop-live
python3 tests/shop_ui.py made.iso --profile --out shop-profile
```

The profile option simulates the installer handoff. For the actual installed case, use the installer test's install function to create a fresh disposable target. Keep it before its first boot. Pass that file instead of the ISO to the UI test with `--installed` instead of `--profile`. The test boots a private copy. Never use a personal disk or credentials.

## Lattice handoff

Open [C.workspace.json](C.workspace.json) in Lattice. The native document engine echoed all 30,440 bytes unchanged. Generation 39 contains 16 records, 35 revisions and four locks. The evaluated selection is handoff@4. The [review packet](Shop.packet.json) has 15 inputs and 19 links. The [reader sheet](Shop.bird.txt) is plain LATTICE/1 text. The Tailorbird reader traced all 16 records. [Desktop Lattice](https://github.com/KirtusJ/Lattice/tree/712071097c1ab8155fb35a4e12cdd62ff571bb07) validated the workspace and packet with zero warnings. This checks internal consistency only. No publisher receipt or certification is implied.

## External comparison

[Ubuntu App Center](https://help.ubuntu.com/stable/ubuntu-help/addremove-remove.html.en) supplied search, visibility and confirmation criteria. [Apple's removal guidance](https://support.apple.com/en-am/102610) informed closing running apps and keeping user-created material. [WinGet show](https://learn.microsoft.com/en-us/windows/package-manager/winget/show) informed the publisher, source and digest details. [Ubuntu archive trust](https://documentation.ubuntu.com/security/common-mistakes/deb-download-archive/) informed the distinction between integrity and provenance. [Canonical's desktop coverage](https://certification.canonical.com/docs/programmes/desktop/Desktop_Coverage_Guide_24.04/) also calls for testing hardware and power transitions. This Shop review establishes no physical laptop, Wi-Fi, battery, suspend, screen-reader or system-wide daily-driver qualification.
