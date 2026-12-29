# Repository Shop audit

29 December 2026. The reviewed source was [c93619d](https://github.com/KirtusJ/Tailorbird-OS/tree/c93619dda8752b6dc73356e0621f72eb861a9380/store). I matched the original eleven store files to all eleven regular blobs in that revision and compared each byte with a fresh public HTTPS response. Both live runs returned the same [receipt](receipt.json). During testing the working branch advanced to 0a54779. Git showed no differences in the tested store, system.txt, ISO, libraries or builders.

## Results

- All 20,525 bytes of the eleven files matched. The [sorted SHA-256 list](store-sha256.txt) has digest `f041d58ff6f773b9c8ba7fe4a6504187f9bed7123fb455d69c8c89f1cad1e6d7`.
- The serial 2 catalog lists Focus, Convert and Tally. The ISO contains the catalog and nine package files. The eleventh repository file, store/packages, controls generation and stays outside the ISO. All three compiled bytecode and native code pairs reproduced exactly with the Windows Humboldt compiler.
- All 35 offline negative controls passed, including duplicate keys, invalid numbers, wrong paths, metadata, file counts, sizes, hashes, program records, and partial or changed responses.
- A [temporary four-package build](fourth-package.log) using tools/shop.txt and build.txt accepted a renamed copy of Focus, verified fourteen repository files, thirteen embedded files and four pairs of compiled outputs. The original revision pin refused the changed store. A stray file was also refused. This demonstrates dynamic counting in this checker. The existing shop_catalog.py still lists three apps explicitly.

## Integration

The [checker](../../../../tests/shop_repository.py) runs alongside the generator tests. To replay it offline from the repository root, run

~~~sh
python3 tests/shop_repository.py --image made.iso --self-test --humboldt "$HUMBOLDT"
~~~

Use `--pinned` for offline comparison to the reviewed store digest. Add `--remote` for an explicit public check. It implies `--pinned`, accepts only HTTP 200 over direct HTTPS from the fixed commit, refuses redirects, bounds each read by the expected file size plus one byte, and compares without saving or executing the reply. Use `--json` for a receipt. The optional `--root` selects a trusted checkout. The default image is tailorbird.iso under that root. Without `--humboldt` the checker verifies file bytes and the presence of both forms of program code. A trusted compiler is needed to verify the compiled bytes.

The pin covers the sorted per-file digests and repository-relative paths of the reviewed store tree. Refresh the revision and digest together only after reviewing a new Git tree. Raw GitHub URLs do not enumerate a directory. Network parity covers all reviewed paths at the pinned revision. This host check does not establish a signed publisher identity, guest networking, an online Shop or a successful install. No release image, frozen review record or repository file was modified.
