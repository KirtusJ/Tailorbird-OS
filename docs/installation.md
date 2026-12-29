# Install Tailorbird OS 2.0.0

**Experimental. Use a disposable virtual machine.** Back up anything you need elsewhere. This installer takes an entire, separate, zero-filled disk. A disk with no visible files or no partition table can still contain data. The installer refuses it if it finds even one nonzero byte. It has no erase, upgrade or dual-boot mode.

## From the desktop

1. Start the current model-free Tailorbird ISO in x86-64 UEFI mode. Use a clean test machine with a separate empty disk, 128 MiB to 2 TiB, and 512-byte logical sectors. A 1 GiB or larger disk leaves more room for files. No network is needed.
2. Press **Super**, type **Install Tailorbird** and press **Enter**. Check the disk number, connection, device name and capacity. Use **Refresh** or **F5** after plugging in a disk. If two possible targets show the same details, disconnect the one you want to leave alone and refresh.
3. Click the target or select it with the arrow keys. Choose **Review disk** or press **Enter**. Check the whole-disk plan. **Cancel** or **Esc** returns to the list without writing.
4. Type the exact phrase shown for that disk and choose **Check and install** or press **Enter**. The scan reads every sector and can take a long time. You can cancel while it scans. If the disk is empty the installer starts writing automatically. Leave the disk connected and keep the machine on.
5. Wait for **Installation verified**. Shut down, disconnect the original media and select the new disk in the firmware boot menu. Set up a local account when prompted. If the desktop opens without the expected setup on a new installation, do not save private data. Stop and report the image and how it booted in [issue 12](https://github.com/KirtusJ/Tailorbird-OS/issues/12).

The installer rebuilds the startup file from the running system. Only built-in programs and assets travel with it. Personal files, additional Shop apps, settings, account credentials and optional model data stay on the original medium. Protect that medium separately. The firmware partition remains readable. The account setup step manages protection for account files.

## If installation stops

- **Data present** means at least one checked sector contains data. **Check on install** means the initial checks succeeded. Only a complete scan establishes whether all sectors read as zero.
- **Read failed** can mean the device needs a different sector size, is unavailable or has a connection problem. A missing flush capability can also prevent installation.
- After removal, reconnect the disk, refresh the list and review the disk again. The original selection cannot transfer to a newly attached USB disk.
- After a write error or power loss, the target may be incomplete. Do not boot it or assume it is still blank. Preserve it if you need to investigate. Start again with a different empty disk. No automatic erase or rollback is attempted.

## Reproduce the installation test

With the model-free image built from the assembled sources, QEMU, OVMF, Python and Pillow, run from the repository root.

```sh
python3 tests/installer/boot.py made.iso --expect-setup
```

This uses temporary disk images only. It boots offline from CD, presents two same-size disks, tries an incorrect confirmation and cancellation, then installs. It checks QEMU write counters and untouched-disk hashes. A separate Python reader compares the installed EFI file with the ISO, walks both FATs, checks both GPTs, verifies the new enrollment marker and rejects mutated copies. The test disconnects the CD before first boot, interrupts setup at the prompt, starts again, creates a temporary account, saves a note, restarts, signs in and checks the note through an export disk.

The installer uses a fresh disk GUID and partition GUIDs, writes the enrollment marker and startup files first, and publishes the backup GPT before the primary. It flushes and reads each region back. Readback is a check against the device's reported bytes. It cannot establish physical durability, authenticity of the running system or performance on a particular laptop.
