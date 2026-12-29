# D12 · Can a laptop reliably get online?

**Open for native Wi-Fi and physical devices.** The tested path is emulated Ethernet or USB Ethernet in a virtual machine. A separate phone or bridge handles any wireless connection. Tailorbird cannot scan, authenticate or reconnect to an access point itself. See the [connection guide](../../../docs/connectivity.md).

Director D started at cb269496096fc30b97993efab3ea14d5721df196. Coordination began in [#12](https://github.com/KirtusJ/Tailorbird-OS/issues/12) and moved to [#14](https://github.com/KirtusJ/Tailorbird-OS/issues/14). Intermediate hashes identify experiments. Use the integrated main branch for distribution.

## Standard and challenge

- [Windows](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/connect-to-a-wi-fi-network-in-windows) and [GNOME](https://help.gnome.org/gnome-help/net-wireless-connect.html) let the user discover and choose a network, supply credentials and see the result. An adapter label or phone sharing a connection cannot meet that standard.
- [Android tethering](https://support.google.com/android/answer/9059108) is a useful alternative on a laptop without Ethernet. Check availability and mobile charges. Test the temporary Off choice after restarting the network service. It returns to Auto. It does not power down a radio.
- Challenge a successful DHCP lease by taking away the route, DNS service and upstream separately. A local resolver may answer even without Internet access. A captive API advertisement alone does not establish a captive session. The service keeps a hint, discards the advertised address and leaves an HTTP redirect check to the user. See [RFC 8910](https://www.rfc-editor.org/rfc/rfc8910), [RFC 8908](https://www.rfc-editor.org/rfc/rfc8908) and [RFC 2131 §4.4.5](https://www.rfc-editor.org/rfc/rfc2131#section-4.4.5).
- Challenge a successful handoff with identical IP addresses on both paths. An unchanged status label can hide cached results. Require a new DNS exchange and a distinct HTTPS response after each path change. Break a response after a TCP acknowledgement but before the declared length. The application must return failure and no partial body. A new request must return only the new peer's content.

## What changed the verdict

| Check | Observation | Boundary |
|---|---|---|
| Baseline and fallback | With wired DHCP working and USB detected, the original image failed to acquire the USB lease within 35 seconds after cable loss. The revised image acquired it, handled unplug and same-address reattachment, and returned to Ethernet. | Restricted emulated networks. Auto follows link indications, so a failed upstream with carrier up may need manual USB selection. |
| Production checkpoint 5052098 | 50 USB-only cycles, 12 mixed cycles per virtio-net-pci, e1000 and e1000e. All three passed keyboard controls, DHCP renewal, rebinding, takeover, expiry, rejection and reacquisition. Extended state runs reported zero wrong and no stopped components. | QEMU 10.0.13 TCG, q35 and OVMF. These repetitions exercise the same implementation. |
| Integration 23cb14a | Booted from USB storage and used a separate USB network device on the same xHCI controller. Ran 4 cycles without PCI networking, 5 with virtio and 3 each with e1000 and e1000e. Verified Super+N and all four choices on virtio. | No claim for a single composite device exposing both storage and networking. The driver chooses one function. |
| Isolated HTTPS | Two peers gave the same IPv4 address. Receipts were wire-1, usb-1, wire-2, then an interrupted wired response was rejected and the retry yielded usb-2. Five consecutive serial repeats passed. | A temporary test desk and trust root replace the normal ones. No public site, credential, public trust-store or live Shop purchase was tested. Some concurrent compiles terminated before boot. Those are excluded from guest results. |
| USB protocols | CDC-ECM worked with QEMU. A separate test image giving RNDIS priority passed all three wired combinations. The NCM host suite exercised 108 setup, 96 outbound, 30 inbound and 10 full-speed bridge cases. | [USB-IF NCM](https://www.usb.org/sites/default/files/NCM11.pdf) subset only. NTB16, single table, 2048-byte receive limit, 1514-byte frames. No MBIM, link notification handling, firmware run or real adapter verification. |
| Slow storage | On 23cb14a the file service held the seventh status query for nine seconds. The network service logged cable removal but the desk missed it. Separate readers reported down and up during that interval, followed by fresh storage and network reports. | Controlled delay in an instrumented image. Storage warnings survive an unknown result. A stale healthy report becomes unknown after five seconds. An unresponsive storage reader is replaced after 30 seconds. |

The [selected test output](checks.txt) separates the failed seventh-query experiment from the later passing run. The new storage reader has its own entry point, file-service permission and 4 MiB memory limit. The network reader retains its original limit and no longer asks for files. On the D branch the ordinary rights checker covered 44 starts of 42 programs with zero mismatches. On fe4803f with the D changes through 32c9983, three supervised desktop restarts each left exactly one live reader of each type. The uninstrumented image for that combination had SHA-256 `aab9e0d71332dcb954b87c170b71f6e7553dc781b8e59890412ae13c7b705719`.

The 5052098 image SHA-256 was `ffc1458cf4fd0000a2df717f77e56ecb3c461d44e0b632bfe0550a1abc0e265b`. The 23cb14a reconstruction matched `ecddec30666f400a5125ec6e5514912f52a14264ccf18c51fba9b76f61c741e0`. After a local compilation was killed, the latter used Director B’s compiled hall and mapped Canary file with checked digests and a locally built kernel. Both modules passed the Canary checker. This comparison does not establish an independent hall compilation.

The later a4dda9d integration, before the split readers, rebuilt to `ce9ea7517e87fff0eb310085aea4afef230ce692ecc40153d377753fb5df51a3`. Four mixed e1000e cycles passed while booting from the enlarged USB image. Release changes after that commit need a fresh image check.

## Smoke test and extended checks

Use the repository build instructions and an unlocked test desktop. From the repository root with the built kernel, hall, compiler, QEMU, OVMF and Python cryptography available, run the following. If only a private firmware installation is available, set OVMF_CODE and OVMF_VARS. The VM tests write disposable images and temporary firmware variables. Run sequentially on a memory-constrained host.

```sh
export HUMBOLDT="$(realpath ../humboldt/humboldt)"
for check in net_card net_transition net_dhcp usb_ncm net_storage_state
do
    python3 "tests/$check.py" || exit 1
done
python3 tests/net_failover.py made.iso none --usb-boot --cycles 4
for card in virtio-net-pci e1000 e1000e
do
    python3 tests/net_failover.py made.iso "$card" --usb-boot --cycles 3 || exit 1
    python3 tests/net_failover.py made.iso "$card" --controls || exit 1
    python3 tests/net_dhcp_vm.py made.iso "$card" || exit 1
    python3 tests/net_state.py made.iso "$card" || exit 1
done
python3 tests/net_paths.py
python3 tests/net_status_wait.py
python3 tests/net_status_wait.py --restarts
```

For the longer D runs on 5052098 use the default virtio boot disk, omit the USB boot flag and increase the cycle counts to 50 for no PCI adapter and 12 per wired adapter. Repeat the private HTTPS test five times for the serial series. The earlier RNDIS diagnostic used a separate image with W_HOW 2 preferred over 1 in the USB configuration chooser. That preference is absent from the distribution.

## Evidence still required

On the HP EliteBook 840 G7, identify the controller and firmware, test real USB tethering and unplug during transfer, then compare the completed retry byte for byte. For native acceptance, discover a controlled SSID, join and verify addressing, DNS and HTTPS, disconnect and reconnect after a restart, try an unavailable network and verify that offline work remains possible. Repeat on another supported device and after suspend. Do not record passwords or unique device identifiers.

The [workspace](workspace.json), [packet](network.packet.json) and [compact handoff](network.bird) were produced with [Lattice](https://github.com/KirtusJ/Lattice/commit/712071097c1ab8155fb35a4e12cdd62ff571bb07). Packet verification checks the projection against the source records. It cannot prove the observations or certify a release.

Lattice lock `handoff` selects D9. Canonical packet receipt `b8ed87d60a1a59538a84fd6c2ad971ea50de35ebca3abbba4cc083fbbc6be6ed`. Use Lattice check-packet with the --against and --sha256 options. The packet receipt differs from a checksum of the serialized file.

A fresh SQLite import of the workspace verified 10 records, 20 revisions and four locks. The locked packet matched the receipt with zero warnings. Exporting D9 again from that import produced byte-identical network.bird content.
