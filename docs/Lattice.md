# Lattice on Tailorbird OS

Open **Super → Lattice** in the [default image](../tailorbird.iso). Lattice starts as a Humboldt window on the desk. It uses the OS file picker, drawing library, clock, theme and local storage. It requires no web server, compiler installation, model account or network connection.

## Try the changed booking

1. In **First Light**, open **Check the invitation**. It still says 6 pm. Its pin points to **room@1**. The live booking is **room@2**, at 7 pm.
2. Choose **Revise**. Change the body to give the new time. In **Inputs**, select **Current** beside the booking. Save the revision. Correcting a pin alone leaves the old text in place.
3. Open **Impact** to see exact downstream citations to the revision you selected. In **Review**, check **Send invitations**. Its old citation now needs attention. Choose **Review** on a record to attach a reason and outcome to that precise version.
4. Choose **Baselines**, give the selection a name and save. Inspect the earlier **Print proof** selection. **Changes** compares the revisions selected there with the live ones. Choose **Return to live** before editing.

![The earlier gallery booking, with the live revision identified below](lattice-baseline.png)

## Work with your own files

The built-in example is immutable. On first change the app writes `/notes/Lattice.json`. It looks there again on launch. **New file** creates a blank workspace. Choose a fresh filename. **Open** edits a workspace in place, and **Save copy** switches to a new full copy. Reopen other projects with the file picker. Avoid editing the same file from multiple windows. The program compares the last loaded file before writing, but concurrent writers can race. Keep a backup on a separate device. A memory-only desk cannot keep changes through shutdown.

* **+ Record** creates an ID. Set the title, kind, body, author and role. A Work item also has an owner and a status. Use **Inputs** for exact pins and propagation. Enter a bare ID to cite its current selection or enter a specific key such as `room@1`.
* **Data** exposes the JSON for facts, components, payload and protocol rules. **Inspect** displays a revision and lets you copy fields. Use **History** to select an earlier revision or branch from it. Old revisions remain intact.
* **Explore** has a clickable map of up to five neighbours on each side, a four-column board, a world tick filter, section paths and metric records with frame, coordinates and unit. **Trace** and **Impact** traverse beyond the local map. Search filters the view. Ctrl+F focuses search, Ctrl+S saves a revision, and Esc cancels a draft.
* To transfer between systems, use a complete JSON export from [desktop Lattice](https://github.com/KirtusJ/Lattice). Transfer it through a second FAT disk under `/disks`. On return, validate the JSON on the desktop and import into a fresh workspace before switching clients. Keep the original. A review sheet, a SQLite file and a complete JSON workspace are different formats.

## Scope and evidence

The system includes the [window](../programs/lattice.txt), [document engine](../lib/lattice.txt), [launcher entry](../assets/apps.txt), [example](../assets/first-light.json) and [boot entries](../system.txt). The app has the file permission. Use trusted inputs. It checks structure, pins, parents, selections and baselines. The desktop remains the reference validator for arbitrary nested JSON, Unicode and numeric limits. Use desktop Lattice for SQLite, MCP, browser automation, 3D views and measured spatial comparisons. The native desk shows metric records as a list. Large workspaces can exhaust the program's memory or take time to redraw. The fixed window was tested at 1280 × 800.

[Build the current image](../README.md#build-and-start-it) from main. For a worked example, open a copy of the [storage review workspace](../acr/2.0/A/A.workspace.json). Select **handoff** by ID and follow its inputs back to the baseline. The JSON workspace contains the full history. The accompanying review packet describes a single result and its dependencies.

### Earlier emulator trial

The original Lattice integration test used QEMU 11.2.0 with Q35, x86-64 UEFI, 1,536 MiB, two CPUs, a disposable writable virtio copy and no network. The trial created a new project, edited the proof and its citation, added an assessment, saved a baseline, rebooted and reopened both projects. An independent desktop import verified 12 revisions, ten records and two baselines in the edited sample. The results describe emulation. No physical machine trial was made.

Run the document tests from the repository root with the pinned Humboldt terminal tool. Optional workspace paths after the compiler check that the native document reader accepts each file and returns its contents unchanged. Give it full workspaces, leaving the smaller packets for desktop Lattice.

```sh
python3 tests/lattice.py ../humboldt/humboldt acr/2.0/*/*workspace.json
python3 tests/sources.py --check
python3 tests/same_version.py
python3 tests/links.py
```

The [cases](../tests/programs/lattice.txt) cover exact traversal, a changed selection, judgments, forks, rollback, canon changes and saved selections. The [driver](../tests/lattice.py) also tests sixteen invalid inputs. The [delivery review](https://github.com/KirtusJ/Lattice/tree/main/audit/delivery) preserves the earlier test files. The [integration review](integration.md) covers the current image.
