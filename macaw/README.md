# Macaw in Tailorbird OS

**Ctrl S** saves an editable OpenRaster picture (`.ora`). **Ctrl Shift S** chooses a new name. **Ctrl E** exports a separate PNG, JPEG or BMP. An export leaves unsaved edits in the window. The dot beside the name means there are changes.

If the original has changed, save under another name. After placing or exporting a file the desk may require you to pick your picture again with Ctrl Shift S. Macaw compares the previous file before replacement and reads back the result. Another writer could still intervene between those operations. A successful readback cannot establish that a device has flushed its cache. Keep separate backups, especially when the desk says files live only in memory.

## Recovery

Macaw tries to keep a compressed log of commands about every 20 seconds. The desk gives each of up to eight simultaneous windows a separate slot. After a stop, open Macaw and choose **Bring it back**. If asked, select the original file. Close the prompt with the window to leave the copy for later. **Throw away** removes the copy.

* A new checkpoint binds the original name and SHA-256 of the file when the log needs one. Macaw checks the displayed picture and layer descriptions after replay. This does not compare every hidden point, selection or undo step. An older or mismatched replay opens as unverified work without a target filename.
* A paste, an imported layer, some undo paths or an oversized log can prevent a current checkpoint. A previous checkpoint can lack later edits. Save manually when warned. An unreadable copy stays on disk.
* Ctrl T lets Taylor suggest commands. A model may see layer names, including filenames used as layer names, and descriptions of the picture. It does not receive the pixel buffer through this feature.

## Source and tests

`macaw.txt` is the only editor the system builds. `kernels/` supplies its Canary routines to the [hall](../hall/README.md). [tailorbird.patch](tailorbird.patch) records the Tailorbird source changes, including scaling and file tracking. To reproduce the generated text, start in a clean checkout of [Macaw at c7c84af](https://github.com/KirtusJ/Macaw/tree/c7c84afc03befd6c1b675bb0c584c0f9c4f0a2f4), with absolute paths in `OS` and `HUMBOLDT`.

```sh
patch -p1 < "$OS/macaw/tailorbird.patch"
out=$(mktemp -d)
mkdir -p "$out/assets/icons"
sh tools/to_system.sh "$HUMBOLDT" "$out"
cmp "$out/macaw/macaw.txt" "$OS/macaw/macaw.txt"
```

From Tailorbird OS after the build, run `python3 tests/macaw.py ./hall.humboldt`. The host tests use the shipping editor and desk with simulated messages, file faults and an independent ZIP reader. The emulator check is separate.

The design draws on [GIMP project saves](https://docs.gimp.org/3.0/en/gimp-save-dialog.html), [Krita recovery](https://docs.krita.org/en/user_manual/autosave.html) and [GIO change detection](https://docs.gtk.org/gio/method.File.replace_contents.html). GIO can enforce a version check in the file service. Macaw currently checks in the editor.
