# Tailorbird OS 2.0.0

**Experimental. Use a virtual machine, disposable media and synthetic accounts.** The current source and download live together on [main](https://github.com/KirtusJ/Tailorbird-OS/tree/main). Check the [digest](CHANGES.md) and [evidence](docs/integration.md) before testing.

## Before you save

- The live image can store files without a password. A snapshot discards its changes when closed. Memory-only mode loses data at power off. Check both the guest status and the host's snapshot settings.
- The [installer](docs/installation.md) expects a separate blank target. It does not migrate a live profile. Stop after a write error or power interruption and preserve the incomplete disk for examination. Do not assume it can be resumed.
- Installed account storage is encrypted. The boot partition, live original, FAT exports and copies on other devices remain outside that boundary. Lost passwords can mean lost work. Neither screen blanking nor lock protects an already exported copy.
- Keep a tested backup. After a refused save leave the editor open and save elsewhere. Wait for eject confirmation. FAT has no guarantee against torn writes. After removal of a protected startup device, reconnect it and restart to sign in.
- Keep the original firmware and system image available. Updates require free space for staging and rollback. Older layouts may refuse a new boot file. Protect all host serial consoles and diagnostic output.

## Known interface pitfalls

- Use Terminal’s `make` command only with trusted Humboldt source text. Compiled HB03 input can start the program. See [the offline toolchain](docs/toolchain.md#build-a-receipt).
- If protected storage disconnects, some prompts suggest reconnecting alone. Preserve unsaved edits elsewhere if possible, reconnect the original disk, restart and sign in again. Settings may display the account share as disk capacity.
- In Print to PDF, select the destination folder before entering the name. Changing folders can clear it. Taylor’s older Journal instructions refer to the Activity log tab. Declining an app can leave temporary source files inside that account.

## Limits to plan around

The [Shop](docs/shop.md) is an offline catalogue of bundled apps. It offers no online distributor verification or update service. The local web browser omits JavaScript. Avoid real service credentials and sensitive browsing. A network connection does not establish that every service or page will work.

[Networking](docs/connectivity.md) supports selected Ethernet and USB devices. A phone can provide connectivity at the cost of mobile data. There is no native Wi-Fi radio connection. Many laptop touchpads, battery status, sleep, audio and hardware printing remain unsupported. The project still needs physical machine trials, a separate human review and a documented maintenance lifecycle.

Historical releases and their issue records describe earlier builds. Do not install an older image to work around a refusal.

<a id="mistakes-of-mine-that-others-should-know-of"></a>
## Earlier findings

The [archived account of earlier mistakes](https://github.com/KirtusJ/Tailorbird-OS/blob/cb269496096fc30b97993efab3ea14d5721df196/NOTES.md#mistakes-of-mine-that-others-should-know-of) belongs to an older build. For current limitations use this page and the [combined evidence](docs/integration.md).
