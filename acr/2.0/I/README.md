# Laptop checks for Tailorbird OS 2.0

**Use main for the current system.** This is Director I's evidence from 29 December 2026. [Initial assignment](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8202392805) · [Integration handoff](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8202852971)

**Selected keyboard and small-screen workflows passed in a VM. A general-purpose laptop release is blocked.** Battery state, AC changes, low-power intervention, lid sleep and direct Wi-Fi remain missing in the tested system. Blanking the screen leaves the computer running. Keep external power connected and shut down before packing a laptop. Use disposable data.

## Try it offline

* Ask Taylor `system laptop`. The local command works without a model or a network. Guide has more detail. Ctrl+F finds words in the current topic, Enter advances and Esc closes Find. Left and Right change topics.
* Hold Ctrl and **left** Alt. Arrows move the pointer, Space clicks, Page Up and Page Down scroll. Add Shift for single-pixel movement or a right click. Release both modifiers to type. This works without a number pad. It does not emulate a drag gesture.
* In Task Manager, use the first letter, arrows or paging keys. Delete requests confirmation. Check the process name and number. Esc cancels. Enter can destroy unsaved work. A changed process identifier cancels the request.
* On a live desktop press Super+B, then P. The first key wakes the display. Check that only the next key operates the controls. A blank display alone gives no assurance that a profile is locked.

## What was tested

ACR focused functional review commissioned by the user. Kirtus Justus, ACR Core 1.0, fingerprint `f15686b385002bf597c2625bc18e98a390531a21ce91f64bdb249f2fe04a86a7`. Source and references inspected, tooling and guests executed. Ten AI subagents contributed to research, implementation and separate control checks. There was no independent physical user trial.

| Evidence | Observation | Boundary or control |
| --- | --- | --- |
| Guide | Six topics, five widths from 160 to 1024, 32 resizes within 6 MB, 33,000 generated rows, six deliberate faults detected | Synthetic font on host. At 1280 × 800 the original Guide showed no change for the search sequence. Checked guest fonts, repeated misses, search, half-screen and round trips. |
| Task Manager | 60 host observations, 13 faults detected. Reached the last row, protected services, cancelled and repeated Delete | Synthetic process changes on host. Only Calculator stopped in the guest after confirmation, reason 43. |
| PS/2 | 22 controller traces and 200,000 simulated notices in 16 MiB | Previous message retention pattern exceeded that budget. A standard emulated mouse and keyboard both opened the same Guide topic. No I²C trackpad coverage. |
| Keyboard pointer | Precision, coarse motion, inverse movements, scroll, click, lock and wake. Nine introduced changes detected in the joined test | QEMU 1024 × 768 on the later image and 1360 × 768 on the earlier one. Guest tests cover movement, scrolling and primary click. |
| Screen blanking | 120 invisible frame updates acknowledged. Current image restored on authorized capture and wake. Five deliberate faults detected | Reproduced stuck key state both on release while blanked and after a repeat woke the screen. Checked the desktop suite with 12 negative controls. No wattage, suspend or resume measurement. |
| Live guest | 1024 × 768, full Taylor reply inspected, 35 offline handler checks. Screen black again after six seconds. First 3 changed zero panel pixels. Second 3 changed 61,545 wallpaper pixels | Visible-change test plus manual reading. Host help tests use synthetic storage replies. |
| Firmware | 22 synthetic CPU and GOP cases. In QEMU, both 1360 and 1366 requests rendered the same responsive 770 × 510 Guide region | Original 1366 request showed diagonal skew. First attempted firmware filter failed. The final test uses the TCG vendor and exact initial 1366 × 768, pitch 1366. Other vendors and padded pitches retain their metadata in the fixture. |

The TCG check identifies the emulation environment. It cannot distinguish adapters. It can also select an aligned mode on another TCG graphics device with that exact starting mode. A failed mode change retains the reported firmware state. Starting in a different low-resolution mode takes the ordinary path. Physical panels and KVM were not measured.

## Replay

For a current result use the checked-out main tree and its matching image. For the recorded joined result the source was `03faa05bde01da4b0ebc742173e0e30c67e048ac` plus only the change from `9bc9144` to `a6ffc11c468e6183a16e100c9c38327eee15f1e3`. Test-only fixture `tests/desktop_units.py` came from E's `c7b1dfd` to match H's larger window-order array. The previous fixture stopped on that array. A second scratch application to `321c184` also passed the pointer and idle host tests.

* Joined image SHA-256 `029b2b76b1a4f84dc956068f3e21b3ae3ca90760dbf487e5550d8da4a46eab31`. Earlier 1024 × 768 Guide and 1360 × 768 pointer runs used `65c9d5a151f61ecbe4b928b19d98d6e7ccf4d4648b1b71c43da673bd8760a14a`. Full input pins are in the workspace.
* Humboldt `32e42db79d6a222f8ee434e8cf417022855d6b6c`. Compiler SHA-256 `c78645390d945f449e1641b918d857e2d8fd304234eccc57c333fe3386611294`. Used the shared kernel and Hall modules recorded in the baseline. Rebuilt the operating system image. Early interrupted builds and a broken guest pipe supplied no passing evidence. The completed reruns above used disposable snapshots.
* QEMU 10.0.13, TCG, q35, two vCPUs, 576 MiB, standard VGA, virtio, no NIC. Set OVMF_CODE and OVMF_VARS to matching 4 MiB firmware and variable template paths. Install Pillow for the guest checks. The mode fixture uses Linux x86-64 GCC and synthetic firmware calls.

```sh
python3 tests/guide/host.py "$HUMBOLDT"
python3 tests/monitor/run.py "$HUMBOLDT"
python3 tests/laptop/ps2.py "$HUMBOLDT"
python3 tests/laptop/pointer.py "$HUMBOLDT"
python3 tests/laptop/idle.py "$HUMBOLDT"
python3 tests/desktop_units.py "$HUMBOLDT" --faults
python3 tests/firstday.py "$HUMBOLDT"
python3 tests/laptop/modes.py
OUT=guide-run python3 tests/guide/guest.py "$IMAGE" --size 1280x800
OUT=pointer-run python3 tests/laptop/guest.py "$IMAGE" --size 1024x768
OUT=display-run python3 tests/laptop/display.py "$IMAGE"
OUT=wake-run python3 tests/laptop/wake.py "$IMAGE"
```

### Lattice

[Workspace](I.workspace.json) · [decision packet](I.packet.json) · [Tailorbird sheet](I.bird.txt). Replayed using [Lattice 7120710](https://github.com/KirtusJ/Lattice/tree/712071097c1ab8155fb35a4e12cdd62ff571bb07). Generation 3, decision@3, ten records, thirteen revisions and three locks. A fresh SQLite import reproduced the workspace and the bird sheet byte for byte. The packet check matched its canonical receipt with zero warnings. Run in this directory with a fresh database path.

```sh
lattice --db replay.sqlite import I.workspace.json
lattice --db replay.sqlite verify
lattice --db replay.sqlite check-packet I.packet.json --against --sha256 4ae31c287c39bdd402686d82d751aaaa21199a25318338b3bb2ab3bd43c360fa
lattice --db replay.sqlite bird-pack decision replay.txt
cmp I.bird.txt replay.txt
```

## Comparison and open hardware work

[GNOME Mouse Keys](https://help.gnome.org/gnome-help/mouse-mousekeys.html) and [macOS Mouse Keys](https://support.apple.com/guide/mac-help/use-your-keyboard-like-a-mouse-mh27469/mac) motivated a keyboard path usable on a compact keyboard. [Activity Monitor](https://support.apple.com/en-ca/guide/activity-monitor/actmntr1002/mac) informed the confirmation and data-loss warning. [Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) informed the narrow layout tests. No conformance claim.

[UEFI GOP](https://uefi.org/specs/UEFI/2.10/12_Protocols_Console_Support.html) defines the scan-line stride. [QEMU standard VGA](https://github.com/qemu/qemu/blob/v10.0.0/hw/display/vga.c) masks the low width bits. [OVMF GOP](https://github.com/tianocore/edk2/blob/master/OvmfPkg/QemuVideoDxe/Gop.c) can report the requested horizontal resolution as stride. The observed mismatch motivated the narrow fallback.

[Windows ACPI platform guidance](https://learn.microsoft.com/en-us/windows-hardware/design/component-guidelines/acpi-firmware-implementation-requirements) and [GNOME low power behaviour](https://help.gnome.org/gnome-help/power-lowpower.html) set practical checks for remaining work. Record laptop model, firmware, exact main image digest and drivers. On a spare machine with disposable files verify charger transitions, percentage and warning accuracy against firmware, safe low-power handling, lid close and repeated locked resume, temperature, native trackpad, audio, Wi-Fi reconnect, USB removal and persistence after restart. Do not mark these passed from a VM or from the presence of a shortcut.
