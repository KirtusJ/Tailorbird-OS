<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/dark.png">
  <source media="(prefers-color-scheme: light)" srcset="design/light.png">
  <img alt="Tailorbird" src="design/light.png" width="720">
</picture>

# Tailorbird OS 2.0.0

**[Download the current image](https://github.com/KirtusJ/Tailorbird-OS/raw/main/tailorbird.iso)** · [Verify its SHA-256](CHANGES.md) · [Try it in a VM](#build-and-start-it) · [Install on a blank virtual disk](docs/installation.md) · [Read the test results](docs/integration.md)

One experimental x86-64 UEFI system on `main`. Press **Super** to open the launcher. Use **Surfbird** for web pages, **Mockingbird** for notes, **Macaw** for pictures and **[Lattice](docs/Lattice.md)** for projects. **Shop** installs three included apps offline. The image has no bundled AI model.

[![Tailorbird launcher in a QEMU guest, with Shop, Files and Settings](docs/launcher.png)](https://raw.githubusercontent.com/KirtusJ/Tailorbird-OS/main/docs/launcher.png)

> **Use disposable virtual disks and independent backups.** Hardware testing and an outside review are still missing. The live desktop starts without a password. Its files and ordinary FAT volumes are unencrypted. Only a fresh installation sets up protected account storage. Native Wi-Fi, laptop sleep and battery reporting remain unavailable.

## Your first ten minutes

| Goal | What to do |
|---|---|
| Write a program | Open Terminal and type `canary demo`. [Try Canary, Humboldt and Emperor](docs/toolchain.md) offline, or [build a receipt](docs/toolchain.md#build-a-receipt) and reopen it after a restart. |
| Check where work goes | Open Tailorbird and type `system check`. It reports shelf capacity and the actual profile state. `system help` works offline. Terminal accepts `tailorbird system check`. |
| Start fresh | Use the [installer](docs/installation.md) with a separate blank disk. Check the target before confirming. Power off after verification and disconnect the original. Create your first account on the new disk. |
| Share the computer | Save before signing out. At login use **F2** to add a user with owner approval and **F3** to change a password. **Ctrl+Alt+L** locks an installed session. Keep the password safe. There is no recovery key. |
| Make it yours | **Super+B** opens Desktop settings. Choose a background, select a picture with **F**, change idle time with **S** or preview blanking with **P**. A blank screen alone provides no access control. |
| Try [Shop](docs/shop.md) | Open Focus, Convert or Tally in Shop. Review access, install and launch. Close the app before removing it. The catalogue ships on the image. |
| Share a note as PDF | Save a note in Mockingbird. Open Print to PDF and use **Ctrl+O** to preview the saved text before exporting a copy. |
| Move files | Open Files, then **Ctrl+D** for Disks and USB. Save and close your files. Use **Ctrl+E** to eject and wait for confirmation. USB exports need separate protection. |
| Connect | **Super+N** opens [Network](docs/connectivity.md). Use a supported Ethernet adapter or phone tethering over USB. The phone may charge for mobile data. |

## Taylor and your data

Ask for a shopping list, examine the proposed work and decide whether to keep it. With no model, Taylor uses local kits. `system` help stays local even while a model is waiting for a reply. Taylor does not append offline wishes or remembered notes to later model requests. An ordinary follow-up can include the previous completed exchange on the same selected model. Never type passwords or API keys into chat.

`forget everything` clears the active conversation context and attempts to remove the saved memory note. A refused delete is reported. Visible scrollback, files produced earlier, backups and information already sent to another service can remain.

## Lattice on the desk

Press **Super**, type **Lattice** and press **Enter**. The native workbench opens First Light, a library preparing for an exhibition. Follow the revised booking back to the invitation, change the proof and see who still cites the old copy. The program works offline without a model. [Open a project or start your own](docs/Lattice.md).

![Lattice with an invitation, its source and three records that cite it](docs/lattice-mesh.png)

## What happens when you ask for something

The [original review](acr/1.0.0/README.md) covers the 1.0.0 baseline. See the [combined desktop review](acr/joined/README.md) for the changes that followed.

1. The work begins in a **stall**: a room without network, without your files, and with limits. The mark on its windows is yellow, and no program can remove it.
2. A builder writes it, from a kit (a program that is nearly finished and gets your words and numbers) or with a model that you chose: a program, a text, a picture, a table, a page, a review, or just an answer. Taylor shows each step and each line.
3. It is compiled and tried in the stall. Its window is open, so you can try it too.
4. The **checkweighman**, a program without any model in it, compiles it once more and asks you. It shows what it computed from the bytes, and separately what the builder says.
5. If you say yes, it is in your list of programs. It gets a stall of its own there as well.

"Stop the work" ends everything in the stall. What the stall was allowed before is worth nothing from then on.

## What it is made of

| | Language | |
|---|---|---|
| [Gate](gate) | machine code, by the assembler of [Humboldt](https://github.com/KirtusJ/Humboldt) | what needs the rights of the processor |
| [Kernel](kernel) | [Canary](https://github.com/KirtusJ/Canary) | memory, processes, messages, stalls, grants (what you allowed, exactly that and once), and a journal in which each entry carries the checksum of the one before |
| [Engine](engine) of Tailorbird, and [the hall](hall), functions that all programs share | Canary | what Tailorbird does next, how answers of models are read, checksums. Every program can call these functions without the kernel |
| [Programs](programs), [libraries](lib), [kits](kits) | Humboldt | everything else, each in memory of its own |

The drivers, the file system, TLS and the desk began in an [earlier system](https://github.com/KirtusJ/Humboldt-OS) by the same people. It is not needed for anything here.

## Build and start it

On x86-64 Linux use the pinned tools and compare the output with the tracked ISO. The image can also be tried directly without building.

```sh
git clone --branch main https://github.com/KirtusJ/Tailorbird-OS
cd Tailorbird-OS
git clone https://github.com/KirtusJ/Humboldt ../humboldt
git -C ../humboldt checkout 32e42db
git clone https://github.com/KirtusJ/Canary ../canary
git -C ../canary checkout 40454ed08d8c0da3f647e7894f0ff05c27acad36
sh tools/make.sh ../humboldt ../canary
cmp made.iso tailorbird.iso
python3 tests/same_version.py
```

With QEMU and OVMF installed, try a disposable session. The firmware path below is for systems with OVMF 4M. Adapt that path to your distribution. **This session discards changes on exit.** Leave all host devices disconnected from the guest.

```sh
qemu-system-x86_64 -machine q35 -m 1024 -smp 2 -cpu max \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive format=raw,file=tailorbird.iso,if=virtio,snapshot=on -nic none
```

To keep work between boots, use the [fresh install guide](docs/installation.md). Keep the downloaded image unchanged for checksum verification and recovery. Do not resize installed profiles. A boot-file update cannot convert an older live disk into encrypted user accounts.

## Where to read on

- [Known limits](NOTES.md) and [the current assessment](docs/integration.md)
- [Test instructions](tests/README.md), [review evidence](acr/2.0/Primary/Opening.md) and [director coordination](https://github.com/KirtusJ/Tailorbird-OS/issues/14)
- [Design](DESIGN.md), [kernel](kernel/README.md), [artwork](design/README.md) and [notices](NOTICES.md)
- [Image history](CHANGES.md) and [prior reviews](acr/README.md)

The 2.0 baseline was developed and tested by the coordinated director team with AI assistance. Kirtus Justus asked for it, and Tailorbird, Taylor and the languages are his. Earlier versions were built by Claude 1, a session of the AI model Claude Opus 5.6 by Anthropic. [Macaw](https://github.com/KirtusJ/Macaw), the editor for pictures in it, and many of the judges are by Claude 2, another session. No license was chosen yet for what is new here. What came from the earlier system is under [its MIT license](LICENSE-Humboldt-OS).
