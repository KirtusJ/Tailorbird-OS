# Director J · Desktop polish and document output

Use [main](https://github.com/KirtusJ/Tailorbird-OS/tree/main) for the system and [issue 14](https://github.com/KirtusJ/Tailorbird-OS/issues/14) for integration. The identifiers below distinguish test inputs. No separate J release or image is required.

## What to try

Snap Tailorbird to half a desktop with Super+Left. Select **Check storage**, edit the draft to `system help`, then press Enter. Verify that the example awaits confirmation and that all six cards remain readable at 1024 × 768. Try the same workflow in the plain voice. Compare [the starter text](../../../assets/starters.txt) with [the paired replies](../../../assets/voice.txt).

Save a plain-text note in Mockingbird. Open **Print to PDF**, press Ctrl+O, select the saved file and review the preview. Ctrl+L selects Letter and Ctrl+A selects A4. Press Ctrl+P, open a folder under `/notes` and choose a new name ending in `.pdf`. The app verifies the saved bytes. A name already in use must leave the original intact.

## What could disprove the result

A clipped title, a card that submits before Enter, disclosure of a previous conversation to a different model, or an unintended write would each defeat the corresponding claim. Early checks found overlapping tabs, a missing list example, an impossible replacement offer, creation of an unintended folder and a nonexistent row selected by Up or PageUp. The fixes cover these observed cases. The PDF path checks the name in the Files dispatch that starts the write, waits for the service and verifies by rereading.

## Reproduce on the integrated tree

Set `HUMBOLDT` to the absolute path to the desktop compiler. Use Pillow for the layout checks and Poppler for independent PDF readback. The guest checks need QEMU, OVMF and an image built from the sources under test. Set `IMAGE` to that image and `OUT` to a temporary evidence directory. Private replay also uses the profile test helpers and Python cryptography.

```sh
python3 tests/brand/fit.py "$HUMBOLDT" --with-search
python3 tests/brand/empty_picker.py "$HUMBOLDT"
python3 tests/voice.py
python3 tests/firstday.py "$HUMBOLDT"
python3 tests/taylor_privacy.py "$HUMBOLDT"
python3 tests/printpdf/engine.py
python3 tests/printpdf/choices.py
python3 tests/printpdf/create.py
python3 tests/brand/taylor.py "$IMAGE"
python3 tests/printpdf/guest.py "$IMAGE"
python3 tests/printpdf/guest.py "$IMAGE" --private
```

## Evidence and limits

The [Lattice workspace](J.workspace.json), [checkpoint packet](J.packet.json) and [portable text](J.bird.txt) record candidate digests, controls and outcomes. The OS document engine accepted the workspace. The packet receipt excludes the final newline. These candidate results do not certify every later build.

Export supports saved UTF-8 text representable by the supported Courier glyphs, up to 64 KiB and 64 pages. Unsupported input is refused. Physical printing, password-protected PDFs and arbitrary document formats are outside this workflow. A verified creation does not protect against later edits or prove persistence under abrupt power loss. Real devices and full daily use still need separate evaluation.
