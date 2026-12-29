# Windows guest lab

These tests run the x64 UEFI image on QEMU with TCG, a Q35 chipset and no guest network adapter. The monitor and serial connection stay on host loopback. Use Windows, Python 3.11 or newer, Git, a matching reviewed Canary and Humboldt toolchain and QEMU with its x64 firmware. The installation test also uses Python cryptography to check the generated accounts against the independent test reader. All examples use the E: workspace of this run. Configure TAILORBIRD_QEMU with the path to the x86_64 QEMU executable and TAILORBIRD_FIRMWARE with the directory holding edk2-x86_64-code.fd and edk2-i386-vars.fd.

Run the following commands from the directory containing the scripts. Use new run names every time. The build defaults to E:/Tailorbird2/Primary/os and reads from a specific Git commit. Override the checkout and compiler directories with --repo and --tools. The tool paths and hashes are in lab.py. For a release check use a clean checkout whose tracked image already matches the intended version.

```powershell
python -IB lab.py --ref HEAD --name candidate --appearance --restart --match
python -IB lab.py --boot-run candidate --name usb --disk usb --restart
python -IB lab.py --boot-run candidate --name ahci --disk ahci --restart
python -IB lab.py --boot-run candidate --name nvme --disk nvme --restart
python -IB installed.py --boot-run candidate --name installed --external --second-user
```

The first command checks the desktop image byte for byte against the tracked file. Omit --match for a new build before updating the tracked image. Add --cold to rebuild the Canary modules even when the content-addressed cache is warm. Use --tree for an in-progress tracked working copy only. This mode cannot establish a source commit. For one mode use --mode desktop, --mode console or --mode modules. A serial-console image has an extra startup setting, so its tests alone cannot establish behavior of the desktop release.

Each invocation creates a new directory under E:/Tailorbird2/Primary/lab/runs. Review report.json, the serial captures, QEMU logs and screenshots there. A successful build checks both partition tables, the FAT boot path, boot catalogue and source bytes. The guest uses a write overlay. A restart within one console test reuses that overlay. A new boot in another test starts with a clean one. The --profiles option uses a synthetic first-boot fixture for quick tests. Use installed.py for actual installation.

The installer test starts the unmodified desktop through emulated USB and a fresh, separate 192 MiB virtual disk. It checks a wrong disk number, cancellation and the count of target write operations. Once the installer reports verified completion the VM is paused. QMP copies the overlay to a new, unattached image for structural inspection. Subsequent VMs have clean firmware variables and no installer attached. Synthetic credentials exist only for the lifetime of the test. The runner checks lock, incorrect unlock, correct unlock, a wallpaper change, screen blanking and wake, saved text, installation of Tally, guest power-off and a later cold login. Inspect the Tally launch and counter screenshots before making visual claims. A separate reader verifies fresh profile file markers using the test inputs. Add --second-user to check owner approval and separation of two profiles. Add --external to hotplug a 1.44 MiB FAT12 fixture after sign-in, open Disks and USB, then request ejection. Check the volume identity and actual ejection result in the two screenshots. A framebuffer change by itself only confirms a response. For a shorter installation-only run use --install-only. Its verified export can initialize a subsequent --resume-setup NAME run using the same --boot-run source.

These are virtual-device checks. They cannot establish hardware coverage, all crash schedules, universal confidentiality or usability by an independent person. A raw image, serial transcript, cache or UEFI variables belong in the local lab only. Publish source, reviewed receipts, hashes and selected synthetic screenshots.

## Writable live USB

Two runs stopped on an assumption about write counts. The [first](../receipts/installed-final-observation.json) saw the live volume change during review, the [second](../receipts/installed-stable-observation.json) saw it change on opening the installer after twelve seconds of quiet. The destination remained untouched until the correct confirmation in both cases. Write counts alone do not identify the origin of writes.

The revised runner keeps every target counter assertion. It samples the live disk during idle, opening, cancellation, review and final confirmation. In addition to comparing the original backing image, it exports the guest-visible live overlay. Each changed sector must lie in the 2.0.0 writable Tailorbird partition, LBAs 133120 through 198655. A change to either GPT, the ESP or other bytes fails the run. This tests the final contents. It cannot exclude a transient change subsequently reversed, or establish that every write within the file area was intended.
