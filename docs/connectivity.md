# Connect a laptop or desktop

Press **Super+N** or click the network status on the top bar. Settings shows which adapters it can use, which link is active and whether it obtained a network address. Page Up, Page Down, Home and End scroll the panel. The terminal command `net` prints the adapter and address details.

| Choose | Keyboard | What happens |
|---|---|---|
| Auto | Ctrl+1 | Prefer the supported built-in or PCI Ethernet adapter. Try USB if there is no supported adapter or its link goes down. |
| Ethernet | Ctrl+2 | Keep the wired path selected even if the cable is unplugged. |
| USB | Ctrl+3 | Wait for a supported USB network device. The cable on the PCI adapter can stay connected. |
| Off | Ctrl+4 | Stop network traffic through this service and clear the active connections. The hardware stays powered. |

The shortcuts apply inside the Network panel. Choices last until the network service restarts, including a reboot. It restarts in Auto. The firewall rules stay in place. **Off is temporary.** If a connection check reports a firewall block, open Settings → Firewall, inspect recent blocks and review the first matching rule. New rules appear first. Disconnect a cable or phone if it must stay disconnected. Changing the active path interrupts transfers. An adapter that cannot report its carrier may keep priority in Auto. Select USB explicitly in that case, or if the wired router has stopped working.

## Get online without an Ethernet port

1. On a phone that supports USB tethering, choose its upstream connection. Check the data plan first. Some phones share only mobile data, even when connected to Wi-Fi.
2. Use a USB data cable. On Android, turn on **USB tethering** under hotspot or tethering settings. A charging-only cable cannot carry network data.
3. In Network, check **USB network**. CDC-ECM and RNDIS are supported in emulation. CDC-NCM is experimental. Select **USB** to use that path even with a wired link.
4. Check the address and router. If no address appears, reconnect the device and check tethering on the phone. If the address appears without a router, local services may still work. Test the actual site or service you need.
5. Choose **Ethernet** or **Off** before disconnecting if you want to prevent automatic fallback. Stop tethering on the phone when finished.

**Native Wi-Fi is unavailable.** The system identifies some Intel wireless controllers and reports the PCI ID of an unsupported controller. It cannot scan for access points or join one directly. No password should be entered into Tailorbird for this purpose. A phone or a separately configured Wi-Fi bridge manages its own radio. The system selects a single supported PCI adapter and one USB network path. It does not combine links.

## What the status means

- **Connecting** covers address assignment, router discovery and the first connectivity check.
- **Connected** means the router answered and a DNS check succeeded or there was recent traffic from outside the local subnet. A local DNS server can answer by itself. This cannot guarantee that a particular website is reachable. The bundled Shop catalog works offline.
- **No internet** covers cases such as no default route, failed DNS checks or apparent redirection to a sign-in service. The panel gives the reason.
- **Not connected** includes a missing adapter, a lost link, no address after the initial wait, an unresponsive router or an intentional disconnect.

The DNS check uses a random name under example.com. It normally waits a minute after success and retries more often after failure. The resolver sees these requests. A network can advertise a captive portal API without requiring sign-in. The system retains a hint and discards the supplied address. **Check for sign-in** (Ctrl+P when shown) asks Surfbird to open example.com over HTTP to trigger a possible redirect. Check the destination and its HTTPS identity before entering anything. Script-dependent portals may require another device.

## Hardware validation still needed

Use a disposable test installation. Record the computer, PCI identifiers, USB protocol, software revision, and results with no passwords, data-plan details or unique device identifiers. Check boot with and without an adapter, the four modes, controlled DHCP renewal, loss and return of the router, removal while transferring a test file and a second connection after restart. Compare the completed file byte for byte. The HP EliteBook 840 G7 with Intel AX201 remains an open direct Wi-Fi target.

A separate test candidate is an ESP32-S3 running [Espressif’s USB network example](https://github.com/espressif/esp-idf/tree/master/examples/peripherals/usb/device/tusb_ncm). Configure Wi-Fi on the bridge separately. The synthetic full-speed USB fixture is informed by [Espressif’s descriptor layout](https://github.com/espressif/esp-usb/blob/0a9b6faa043c1112df9ae6ef72c7234c3ff9f932/device/esp_tinyusb/usb_descriptors.c) and [TinyUSB’s NCM implementation](https://github.com/espressif/tinyusb/blob/6979667e71b682ffaae8b924b9e092d15bf0f073/src/class/net/ncm_device.c). No physical bridge or firmware ran in these tests. The driver handles a narrow NCM 1.0 profile with 16-bit transfers, a single pointer table, a 2,048-byte receive limit and Ethernet frames up to 1,514 bytes. It does not consume link notifications or support MBIM.

See also [Android tethering](https://support.google.com/android/answer/9059108), [Intel wireless drivers and firmware](https://wireless.docs.kernel.org/en/latest/en/users/drivers/iwlwifi.html) and [Intel PCI matches](https://github.com/torvalds/linux/blob/master/drivers/net/wireless/intel/iwlwifi/pcie/drv.c).
