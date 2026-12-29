# Restarting Shop after an interruption

Use a Linux checkout after the normal build. Python 3.11+, QEMU with blklogwrites
and OVMF are required. Install the Python cryptography package for the two
network modes. Set OVMF_DIR to the folder containing OVMF_CODE_4M.fd and
OVMF_VARS_4M.fd if needed. Run from the repository root.

```sh
export HUMBOLDT="$PWD/../humboldt/humboldt"
export TB_TEST_RAM=448
python3 tests/shop_recovery/check.py
python3 tests/shop_recovery/check.py --mode transport
```

Each run builds a disposable image with a test observer as the first process.
It starts the ordinary startup program, Shop, desktop and applications. The
observer sees test files and the screen. Keep the fixture out of distributions.
Only fresh temporary disks are accepted. The two local peers in network
modes use private socket pairs, a temporary test root and the name link.test.

## What each mode measures

- **offline** uses no adapter. Install Tally and save 1 with Space. Reboot,
  check the previous app and count, and record Shop adding Convert.
- **transport** also transfers the checkout's store/index.json with the
  guest HTTP client. Stop the VM after Ethernet acknowledges a 512-byte prefix.
  Restart on the same writable disk. During the next transfer, remove the cable
  after that prefix is acknowledged. Require a failed read with an empty body
  followed by a byte-exact result over USB. Both adapters receive the same IP.
  The observer issues the GET. The real Shop still adds Convert offline.
- **repository** is an integration check for the next Shop service. Run
  `python3 tests/shop_recovery/check.py --mode repository` only on the joined
  tree with lib/repository.txt and programs/shopget.txt. It requires one pinned
  Tailorbird store URL. It replaces that URL only in the temporary source copy,
  uses SHOP_DO refresh and pull convert, and checks the saved catalogue against
  the bundled index. Expected USB requests are a retry of index.json, another
  index.json for pull, then Convert's package.json, main.txt and app.icon.
  It rejects a missing worker. A production download or an upgrade to a
  different catalogue requires separate evidence.

## Publication checks

The full trace must reproduce the observed disk byte for byte. Locate the
single /packages/list journal entry by name and verify the body and flush
boundaries. Restart isolated copies with no adapters under six selections.

| Persisted list writes | Expected immediately after restart |
| --- | --- |
| Package bytes staged, no list writes | Tally only |
| List data alone | Tally only |
| List journal record alone | Tally only |
| Both writes before the flush | Tally and Convert |
| Through the flush | Tally and Convert |
| Complete observed trace | Tally and Convert |

Selections can produce identical disk bytes. The checks model chosen persistence
orders. They do not measure failure probabilities or physical power loss.
A missing Convert entry must prevent launch until an offline retry succeeds.
The observer checks the raw registry, service listing, launcher and installed
files. It opens Convert, then opens Tally and presses Space. The saved count
must reach 2. Only the earlier count of 1 is tested across a restart.

A shortened HTTP body must stay incomplete under
[RFC 9112 §8](https://www.rfc-editor.org/rfc/rfc9112.html#section-8).
A successful retry proves neither publication nor launch. The restart checks
supply that evidence separately for these compatible, precompiled apps.
