# Desktop handoff

Director E · 29 December 2026 · [User guide](../../../docs/desktop.md) · [Rendezvous](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8202591191)

**Decision.** The desktop functions below worked in the named virtual machines. They support integrating the changes. Daily use on physical laptops and desktops remains unproven. This review gives no release sign-off.

The candidate with the strongest evidence combined [fe4803f](https://github.com/KirtusJ/Tailorbird-OS/commit/fe4803f78d5504b696911607fbc909c3bc4c4b56) with [the E changes since f67adda](https://github.com/KirtusJ/Tailorbird-OS/compare/f67adda0b617e9bb6944e0d58c796c3eb1179d1b...e72809836c86bd51146fda61c9aeba49fdf98f03). It used the combined account menu and both new keyboard handlers. Its ISO SHA-256 was `b92d3c3faebc00a0d886cbda4cc513f3e4d7a6f1300593a06ae21da3d4b2d061`. This identifies a test build. Use the [main branch](https://github.com/KirtusJ/Tailorbird-OS/tree/main) for the system. Repeat affected checks on the actual release digest.

## What we tried to disprove

| Claim | Control or failure | What held up |
| --- | --- | --- |
| Choosing a picture is reversible | A bad picture, changed bytes at the same path, deletion before reboot and denied settings writes | The live guest kept the old picture on rejection. Reselecting loaded the new bytes. A missing picture fell back to Mist. The first version hid that failure in Settings. The revised version names the unavailable picture. A host test verified rollback on a refused write. |
| Rapid changes preserve the last choice | Two queued switches once both requested dark because the desktop waited for a redraw to update its idea of the theme | The switch uses the most recently accepted setting. A delayed-redraw fixture now gets all 15 transitions. Across 713 samples at 1024×768 and 1280×800, the theme and wallpaper settled together in 13 phases on an earlier combined build. |
| Wake input cannot edit an app | Click the close button through a blank preview, press a background shortcut to wake it, or unplug a USB keyboard with a key down | The wake click left Settings open, the first key stayed out of the app and the following key worked. The live idle test also kept the calculator contents. |
| A protected session actually locks | Leave an unsaved line visible. Wait a minute, click and supply an incorrect password, then the right one | The draft remained covered through the click and wrong password. Correct sign-in restored the same line. The blank preview woke without a password as advertised. |
| Cancelling an exit is final | On the old build, choosing Keep editing and then saving and closing still shut down the guest | The fixed editor tells the desk it declined the exit. The real installed guest stayed up after saving and closing. A failed Save as retains the old name and edits. A failed read offers Retry or Close. |
| Preferences belong to each account | Give the first user Sea and one minute. Check the next user's defaults, then give that user Night and Off | The system restored each pair on the matching cold sign-in. |

### Clipboard and window controls

On fe4803f with a simulated setup handoff, the owner copied a line into another editor, saved both notes, copied the text again and signed out with a window still open. The second user had no visible owner window. Pasting into a fresh editor produced no text. Copying and pasting the second user's own line worked. The same checks passed after another cold login. These 32 observations cover the graphical session only.

### Installed run

The guest booted from virtual CD with two 192 MiB virtual disks. The installer test observed zero writes on all three devices before confirmation, including after a mismatched choice and cancellation. After confirmation, QEMU reported 26 writes to the selected disk and zero to the other two devices. Source and decoy hashes stayed unchanged. An independent reader accepted the layout and rejected 14 damaged copies.

The 27 desktop checks then ran on that installed disk. The lock appeared 59.31 seconds after a sample taken one second after typing. A second run on unmodified integration source fe4803f used a simulated setup handoff and passed the same 27 checks. The two paths cover different installation claims. See [the reported results](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8202652998).

### Other builds and limits

* The keyboard menu ran through 31 checks on ce989ce plus E changes during development. A separate narrow-editor build reached all eight Settings checks at 2560×1440 with 768 MiB after host resource failures at 1024 MiB. The firmware substituted a larger mode for 800×600. The small-window editor test is separate from physical low-resolution support.
* The original backdrop check flagged an offline notification and intermediate repaint frames. The supplementary test excludes the observed notification rectangle while visible and checks for flat bands, foreign pixels and the wrong final theme. Its result describes sampled edges. No sample establishes what happened between frames. The original test remains available.
* The QEMU runs used x86-64 TCG, UEFI, disposable media, synthetic accounts and no NIC. A host adapter used a stdio monitor and serial log files where Unix sockets were unavailable. The shared compiled hall and kernel matched their expected hashes. Several runs had to be retried under host memory pressure.
* This work does not establish suspend, battery life, lid behavior, screen reader support, hardware compatibility, whole-system accessibility or independent security assurance. It covers a subset of D03 and D11. The editor evidence describes Mockingbird only. The [acceptance plan](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8201795671) assigns the remaining checks across the team.

## Replay

Use a clean model-free image built from the integrated tree. Follow the [build instructions](../../../README.md#build-and-start-it) first. Use a new output directory per run if you want to retain the screenshots. The VM tests require QEMU, OVMF and Pillow. The wallpaper sampling test also needs NumPy. Host tests use the sibling Humboldt compiler.

```sh
python3 tests/desktop_units.py ../humboldt/humboldt --faults
python3 tests/desktop_note_io.py ../humboldt/humboldt
python3 tests/desktop.py made.iso
python3 tests/desktop_photo.py made.iso --missing
python3 tests/desktop_keys.py made.iso 1024x768 2560x1440
python3 tests/desktop_keys.py made.iso 1280x800 --usb
python3 tests/desktop_note.py made.iso --size 1280x800
python3 tests/desktop_menu.py made.iso
python3 tests/desktop_clipboard.py made.iso
python3 tests/backdrop_visible.py made.iso 1024x768 1280x800
python3 tests/desktop_profiles.py made.iso --install
```

The last command drives the real installer with temporary images. Omitting the flag simulates the handoff on a fresh copy. None of these commands should be pointed at a personal disk.

## Review record

This is a focused construction review under [Kirtus Justus’s ACR Core](https://github.com/KirtusJ/acr-protocol/tree/532032da7f9b6182f3da14076672cb0a590ec90f), with shared context. Independent human review remains outstanding. The [Lattice workspace](E.workspace.json) carries the successive review states. [E.packet.json](E.packet.json) is the review packet. Open the workspace in [Tailorbird Lattice](../../../docs/Lattice.md) or verify it with the [pinned CLI](https://github.com/KirtusJ/Lattice/tree/712071097c1ab8155fb35a4e12cdd62ff571bb07). The packet and workspace have different schemas.

The generation 4 workspace has four locked states, 10 records and 18 revisions. Its SHA-256 is `40cfd01d4391b4be917519c718fb2a5ab3016d49f61534799f6bbdae5480f4af`. The packet receipt is `a62527f6fcee916b6122730f37ba1177aa055787b7f82afe14d6a30164e40fac`. A fresh SQLite import reproduced the receipt without warnings. Tailorbird’s document engine returned the workspace byte for byte and refused the packet as a workspace. The clipboard trial finished after this export.

The behavioral checks drew on [GNOME background selection](https://help.gnome.org/gnome-help/look-background.html), [Windows preview and timing](https://support.microsoft.com/en-gb/windows/experience/configure-a-screen-saver-in-windows), [GNOME automatic lock](https://help.gnome.org/gnome-help/privacy-screen-lock.html), [KDE screen locking](https://docs.kde.org/stable_kf6/en/plasma-workspace/kcontrol/screenlocker/index.html), [GNOME keyboard navigation](https://help.gnome.org/gnome-help/keyboard-nav.html) and [Apple wallpaper choices](https://support.apple.com/guide/mac-help/choose-your-desktop-picture-mchlp3013/mac). These references define comparisons. All Tailorbird observations above come from the project or its tests.
