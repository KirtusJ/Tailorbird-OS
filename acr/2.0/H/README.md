# Director H · Desktop and G6 checks

Use [main](https://github.com/KirtusJ/Tailorbird-OS/tree/main) for the integrated OS. The hashes here identify test inputs. The [coordination record](https://github.com/KirtusJ/Tailorbird-OS/issues/14) tracks integration after these runs.

## Desktop behavior

| Action | Expected result |
|---|---|
| Alt+Tab | Return to the previous app. Keep Alt held to visit every ordinary window. Shift reverses the order. |
| Super+Left or Super+Right | Snap to that side. On an odd width the right side receives the extra pixel. |
| Super+Up | Fill the work area, including from a half. Pressing it again keeps that size. |
| Super+Down | Restore a snapped or maximized window. Minimize a normal window. |
| Super+D | Show the desktop. Press again to restore the group. Earlier manually minimized windows stay hidden. |
| Change display scale | Refit the top bar before the apps. Retain the side or maximized state and scale the restore rectangle. |
| Use the extra ISO key next to left Shift | Type the layout's punctuation independently of U, including German Shift+U. |

[GNOME](https://help.gnome.org/gnome-help/shell-keyboard-shortcuts.html) informed reverse traversal. [Windows](https://support.microsoft.com/en-us/windows/hardware/input-devices/windows-keyboard-tips-and-tricks) informed the placement and desktop shortcuts. Tailorbird focuses the selected window at each step. A local XKB comparison used evdev with pc105 and the default US, GB and DE layouts. The input test checks selected characters, including printable AltGr combinations. Login uses separate input handling.

## What ran

With Calculator, Terminal and Mockingbird opened in that order, Alt+Tab brought Calculator to the front on `ce989ce`. It brought Terminal to the front on `fe4803f` with H through `7ad6fb4`. More than one change separates those guest runs. The isolated host fixtures also exercise the switch order and the geometry functions.

The following [completed runs](guest.txt) used source `1cb6c0e` with H through `f63c443`. Each booted UEFI with standard VGA at 100% scale, 512 MiB of RAM, networking disabled and a disposable live disk snapshot.

| QEMU machine | Boot disk | Screen | Input | Observations |
|---|---|---|---|---:|
| PC | AHCI | 1280 × 800 | PS/2 | 16/16 |
| Q35 | NVMe | 1920 × 1080 | PS/2 | 16/16 |
| Q35 without i8042 | virtio | 1280 × 800 | xHCI keyboard and mouse | 16/16 |

The runner uses taskbar colors, client area samples and the editor toolbar to check focus, placement, minimize, click, drag, side-by-side layout and showing the desktop twice. A new theme or changed bar layout may need new samples. The USB run logged both devices and no PS/2 controller. I checked these log lines after the run and added the device check to the runner. The fixture uses QEMU 10.0.13 here with the monitor over standard input and output and local OVMF paths. The repository helper normally uses a Unix socket. Earlier attempts ended before completing, including QEMU processes killed with signal 9 under shared host load. Those attempts do not count as passes.

The trial ISO SHA-256 was `9c8e5f3444ded7d740227625b25f5181b8fc45ba37c16e1611a06b71cd8a41e1`. It used the locally built kernel and B's shared hall artifact, verified against SHA-256 `9127dc663e74ad7f537c1aff138b17e83e6b0c9bee12a94e5e71602abf032479`. A separate clean compilation of that component did not complete here. The final image needs its own verification. The host checks covered nine combinations from 1024 × 600 to 3840 × 2160 including odd widths. They simulate the rendering and service boundaries. The 4K case is a geometry check.

## Repeat on the candidate

Use the checkout root, desktop Humboldt `32e42db` and the live image built from the same source. Set HUMBOLDT to the absolute executable path. The guest runs require QEMU, OVMF and Pillow. Setting KEEP_SHOTS=1 retains screenshots in the VM output directory.

```sh
export HUMBOLDT="$(realpath ../humboldt/humboldt)"
python3 tests/hdesktop/switching.py
python3 tests/hdesktop/geometry.py
python3 tests/hdesktop/layout.py
for profile in sata nvme usb
do
    python3 tests/hdesktop/guest.py made.iso "$profile" || exit 1
done
python3 tests/g6/run.py
python3 tests/g6/image.py made.iso
```

## Regression review

Full G6 passed on the programs and libraries from `03faa05` with the two USB fixture files from `43a3e4d`. The live attachment must resolve before the test can credit its disappearance. The newer service receives a nonzero lifetime and rejects a stale one. The fixture also ran on H's earlier USB code.

The image check reads only the partition metadata of a freshly built live image. The tests make no changes to the image. A failed compiler, a missing function, a timed-out command or an unexpected output fails the run. Each control edits a temporary copy and must produce the specified change in behavior. Some controls shift a threshold by one. Others omit a check. These controls test sensitivity and do not recreate every historical version.

## Observations on the H checkout

The initial build from `cb26949` matched the checked-in image byte for byte. The H review at `02cde11` exercised all 15 identifiers with 39 controls. The four SB-09 cases are a reconstruction from the repair history. The [historical summary](../../0.9.4/findings.md) gives no one-to-one mapping to the original four reports. Keep that attribution open.

| Test | What the host observes | Controls |
|---|---|---:|
| SB-01 | Tool names stay on one line | 1 |
| SB-03 | Open and Save show the picker. A stall cannot request a separate system window | 1 |
| SB-06 | A tool request stops above the journal backlog limit | 1 |
| SB-09 | Empty content, mixed kinds, missing library result and missing recorded sum are handled | 4 |
| SB-10 | Trial memory, elapsed time and caller lifetime are enforced | 3 |
| SB-11 | A script gets a distinct name when the library name is taken | 1 |
| SB-13 | Dummy keys stay out of the serial log | 1 |
| SB-16 | Critic and repair inputs stay within their intended turn | 2 |
| SB-17 | Overlapping reservations and partial answers count against the model budget | 2 |
| NW-05 | Renewal accepts a valid reply and checks every DHCP cookie byte | 1 |
| NW-08 | Redirects respect transport, host, port and method. Short responses fail | 3 |
| ST-03 | USB status, transfer length, failure and residue affect the outcome | 4 |
| ST-13 | One report of a changed or removed card retires the old disk identity | 1 |
| ST-15 | Partition checks, write order, flushes, readback and startup fallback | 11 |
| SH-05 | Ordinary window flags, reserved slots and waiting requests stay bounded | 3 |

A separate subagent reported reproducing the three accounting outcomes on `23b97db` and their corrected behavior on `6cb83e3`. The remaining tests use selected working-tree functions and simulated OS boundaries. The services, network, display, USB device and storage controller are stand-ins. Compiler or source layout changes can require fixture maintenance.

## Live disk handling

Before the repair, a failed final flush could report a larger disk and mount it. A second review found an in-place legacy conversion that could still mount after a failed backup write. The revised path compares the original tables, checks the data range, writes and flushes the backup first, verifies it, then writes, flushes and checks the primary. A failed table update or reread leads to memory-only storage. This fallback does not repair the disk. The installed profile service takes its own path before live growth.

The H image built after the second repair had SHA-256 `6071d81a4684f39b5ddc5452b8042c53f13a7745566e039f2c754f1a22356110`. In memory, two sizes stayed unchanged, four expanded and reopened, six inconsistent maps were refused, and three same-size conversion outcomes matched. When the account code is present the driver also checks that an installed target reaches a stub profile service. The test supplies sector counts and compares the bytes of each table against independently calculated expectations.

## Evidence boundaries

[UEFI §5.3.2](https://uefi.org/specs/UEFI/2.10_A/05_GUID_Partition_Table_Format.html) informs table checks and update order. [Ubuntu's update verification guidance](https://documentation.ubuntu.com/_/downloads/sru/en/latest/pdf/#page=32) motivates observable before-and-after cases. [Ubuntu desktop hardware coverage](https://certification.canonical.com/docs/programmes/pdf/desktop/Desktop_Coverage_Guide_20.04.pdf/#page=7) requires separate physical testing. Host results do not settle G1, G3 or G7, certify encryption or establish day-to-day reliability.

## Lattice handoff

Open [workspace.json](workspace.json) for the 17 records and five locks. [desktop.packet.json](desktop.packet.json) carries the final dependency packet. [desktop.bird.txt](desktop.bird.txt) is its compact Tailorbird sheet. A fresh import with Lattice `7120710` reproduced the sheet byte for byte. Tailorbird's native reader also echoed the workspace exactly. The checked packet receipt was `f3fccb6ccc0419c0eb21fc79275fff83d358b0c4f3a53801f44e327816e89a97` with zero warnings.

[plan.txt](plan.txt) and [handoff.txt](handoff.txt) are historical snapshots. The latter records the first 15 image cases, before the four follow-up cases.
