# Review 05 · Network status and laptop guidance

**Decision.** The tested snapshot supports selected wired and USB paths in emulation. Keep direct Wi-Fi and physical device compatibility open. A green connection label alone cannot show that a particular site, a VPN or a public network works.

## What the labels can establish

I read commit a4dda9d8bf7a9c2f908696d13fb0a2536ba9b81d. In programs/net.txt, state_now checks the link, address, router and resolver before considering outside traffic. A local resolver can answer the random DNS check. An off-subnet TCP peer can be a private machine across a router. Both produce Connected in the host fixture. Same-subnet traffic alone leaves the fixture Connecting. A stale gateway reply overrides a successful DNS reply. An advertised captive API is a hint. A local address for a random name can instead trigger the sign-in warning.

The original guide/1.txt wording incorrectly guaranteed an internet reply. Suggested guide copy follows.

- **Connected** means the router answered and a network check passed. A local DNS reply may suffice. Test the service you need.
- **No internet** means the system cannot confirm access outside this network. Check the router, DNS, firewall and any sign-in request. Local services may still work.
- **Not connected** means no usable link, address or answering router, or that you selected Off.

Programs/settings.txt already explains the limits. In lib/online.txt, the original BY_NOBODY message inferred that the router could reach nobody. A DNS server can refuse a query without establishing that. The proposed correction reports the failed DNS check and updates the corresponding VM expectation in tests/net_state.py. It changes no routing or access policy.

## Practical diagnosis

Open Network with Super+N. Use Ctrl+1 for Auto, Ctrl+2 for Ethernet, Ctrl+3 for USB and Ctrl+4 for temporary Off. The Terminal command **net** reports the selected mode, adapters, address, router and DNS. An IP address can coexist with a dead upstream connection. Auto can remain on a wired adapter with a live link and an upstream outage. Select USB explicitly to try tethering.

Check your phone's plan before enabling tethering. Connecting a phone to Wi-Fi does not guarantee free upstream data. Disable tethering on the phone or unplug it to prevent later automatic selection. A service restart restores Auto. A resolver can see the periodic example.com queries. The optional HTTP sign-in check can redirect. Verify the destination and HTTPS identity before sharing anything. Native access-point scanning and joining remain unavailable. The bridge and experimental NCM cases have no physical-device evidence here.

## Evidence and scope

On Windows, tests/net_transition.py passed 34 transition cases, tests/net_card.py passed 96 permutations and 16 inventory reads, tests/net_dhcp.py passed its discovery, lease, renewal and retry groups, and tests/usb_ncm.py passed 108 setup, 96 outgoing, 30 incoming and 10 full-speed model checks. All exited zero.

The additional tests/net_reachability.py runs the production status and probe functions through the existing host fixture. It failed at the original DNS error wording before the correction. On a staged copy all 13 cases passed, including local resolution, private routed traffic, a missing gateway, stale replies, sign-in hints, DNS refusal and DNS server failure. No packet left the fixture. Rerun with HUMBOLDT set to a trusted executable.

No real radio, DNS service, public website, VM or physical power cycle was exercised by this reviewer. Repeat the network status VM test after integration to verify guest text and timing.

## Related evidence

[Reachability test](../../../../../tests/net_reachability.py) · [Earlier wording](before.log) · [Revised wording](after.log) · [Adapters](net_card.log) · [DHCP](net_dhcp.log) · [Transitions](net_transition.log) · [USB NCM](usb_ncm.log)
