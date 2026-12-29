# Check the stock launcher screenshot

Run the offline check with Python 3.11+ and Pillow. The default input is
`docs/launcher.png` in the script's checkout, independent of the working
directory. A path argument selects a candidate. Use `-` for binary stdin.

```text
python -B tests/launcher_capture.py
```

The check expects one opaque 1280×800 PNG frame. It compares two decoded RGB
regions against the reviewed Tailorbird 2.0.0 stock image. The first samples
every other row of the bird and leaves at x=[815,1260), y=[320,665).
The second covers the open launcher from search through the footer at
x=[40,621), y=[50,628), excluding the caret, pointer and desktop clock.
The sharp wallpaper measured 7,335 strong green-channel edges, compared
with zero in the enlarged 120×75 preview at c93619d. Edge counts are
diagnostics. Both region digests must match. A sharp desktop alone fails.

## Capture a new candidate

On Windows, point `TAILORBIRD_QEMU` to the QEMU x86-64 executable and
`TAILORBIRD_FIRMWARE` to its firmware directory with
`edk2-x86_64-code.fd` and `edk2-i386-vars.fd`. Build the image first.
Use a fresh output directory outside the checkout for each attempt.

```powershell
python -B tools/capture_launcher.py E:/captures/launcher-01 --image E:/build/tailorbird.iso
python -B tests/launcher_capture.py E:/captures/launcher-01/launcher.png --receipt E:/captures/launcher-01/capture.json
```

The default image is `tailorbird.iso` at the checkout root. Supply `--root`
when running the tool from a separate directory tree. The existing guest
helper uses a snapshot, no virtual NIC and a private firmware variables copy.
The tool samples QMP's RGB framebuffer until the wallpaper is sharp and
stable, opens the menu with Super and saves QEMU's PNGs directly. Confirm
a successful exit, review both frames, and check `base_image_unchanged` in
`capture.json`. Publish the original launcher PNG unchanged. Recheck it
against the retained receipt after copying.

```powershell
python -B tests/launcher_capture.py --receipt E:/captures/launcher-01/capture.json
```

Only `--receipt` checks byte identity with the recorded PNG. The two
regions alone cannot prove provenance or rule out changes elsewhere.
Changes to wallpaper, resolution, menu, labels, version text or rendering
may require new reference regions or hashes. Review the raw frames and
repeat the preview and desktop-only negative controls before revising
the references. Never bless an unexpected image solely because it is sharp.
