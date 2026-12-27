<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/dark.png">
  <source media="(prefers-color-scheme: light)" srcset="design/light.png">
  <img alt="Tailorbird" src="design/light.png" width="720">
</picture>

# Tailorbird OS 1.1.0

**[Download Tailorbird OS](https://github.com/KirtusJ/Tailorbird-OS/raw/main/tailorbird.iso)** · [Checksum](CHANGES.md) · [Start in QEMU](#build-and-start-it) · [Use a USB stick](#on-a-stick)

One image for x86-64 computers with UEFI. Press **Super** to open the launcher. Use **Surfbird** for the web, **Mockingbird** for writing, **Macaw** for pictures and **[Lattice](docs/Lattice.md)** for projects. The new desktop has display scaling, a trash folder and messages when applications stop. Read [the integration review](docs/integration.md) for what was tested.

![The Tailorbird launcher with Surfbird, Mockingbird, Lattice and Macaw](docs/launcher.png)

> **Experimental.** Tested in emulators only. Keep separate backups. The disk is unencrypted and has no password. Anyone with access to it can read your files and model keys. Use a disposable virtual disk and keep other drives disconnected.

The download has no bundled model. Open **AI models** to [add one locally](#with-a-model-on-this-computer) or [connect to a remote service](#with-a-model-elsewhere). You can use the desktop and Lattice offline.

The computer starts at a desk with windows, files, a terminal, a small web browser, settings and a firewall. In the middle of it is Tailorbird, the program that builds things for you, and Taylor, the bird that speaks for it: you type what you need, watch the program being written, try it, and decide whether it goes into your system.

The *checkweighman*, a part of the system without any model in it, asks you before installing a program.

If something is changed, every line that would be different is shown first, and you can restore the previous text.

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

This needs an x86-64 Linux, a shell, and two more repositories at the commits used for the default image. No other compiler. It takes about two minutes:

```
git clone --branch main https://github.com/KirtusJ/Tailorbird-OS && cd Tailorbird-OS
git clone https://github.com/KirtusJ/Humboldt ../humboldt && git -C ../humboldt checkout 32e42db
git clone https://github.com/KirtusJ/Canary ../canary && git -C ../canary checkout 40454ed
sh tools/make.sh ../humboldt ../canary      # made.iso, the same bytes as tailorbird.iso
```

Or step by step, after that, with the `canary` command it leaves here:

```
H="$PWD/../humboldt/humboldt"; C="$PWD/canary.made"
sh kernel/make.sh "$C" "$PWD/kernel.canary"
sh hall/make.sh "$C" "$H" "$PWD/hall.humboldt"
"$H" run build.txt system.txt --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output tailorbird.iso
qemu-system-x86_64 -machine q35 -m 1024 -smp 2 -cpu max -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd -drive format=raw,file=tailorbird.iso,if=virtio -nic user,model=virtio-net-pci
```

**The image has little room for files.** A model needs 1 to 7 GB more. Shut the system down, make the file larger, and start it again. Your files stay:

```
qemu-img resize -f raw tailorbird.iso 12G
```

In PowerShell on Windows, in the folder of the image: `& "C:\Program Files\qemu\qemu-img.exe" resize -f raw tailorbird.iso 12G`. The next start takes longer, once, because Windows fills the new part of the file with zeros. The screen shows how far it is. `space` in the Terminal then says how much there is.

## On a stick

1. Take a stick that may be **erased**: at least 1 GB, or 16 GB if you plan to add a local model.
2. In Windows, with [Rufus](https://rufus.ie): choose the file, press Start, and take **DD image** when it asks. If Windows offers to format the stick afterwards, say no.
   In Linux: `sudo cp tailorbird.iso /dev/sdX && sync`, where `sdX` is the stick and nothing else. The wrong letter erases a disk.
3. Switch **Secure Boot** off in the settings of the computer's firmware (UEFI).
4. Start the computer and choose the stick in its boot menu. The key for that menu is often F12, F9 or Esc.

The system then keeps your files on the stick and uses all of it. With **ISO image** instead of DD image it starts too, but keeps nothing, and says so in the bar.

**It was not tried on a real computer.** `python3 tests/release.py tailorbird.iso` tries all of this in an emulator, with programs of others as judges.

It is meant to leave the disks of the computer as they are, unless you save something there. In emulators it did: `python3 tests/other_disks.py tailorbird.iso` starts it from a stick beside four other disks and compares their bytes. `python3 tests/two_birds.py NEW.iso OLD.iso` does the same with another Tailorbird. [What is known to be wrong](acr/1.0.0/README.md).

**On a laptop:** there is no Wi-Fi yet. A network cable works with common cards, and a network over USB if the computer has no card the system knows: an adapter that speaks CDC-ECM, or an Android phone with USB tethering (RNDIS), which brings its own Wi-Fi along. An iPhone speaks neither. Take a mouse for USB with you, because most new trackpads are connected in a way that no driver here speaks. No sleep, no sound, no state of the battery. The bar always says in words whether you are connected, and Settings says why not.

Do not write the image to a disk that holds something you need.

## Without windows

Tailorbird can be used in lines of text as well: `tailorbird a shopping list with milk` in the terminal. If the file `/settings/start` says `console`, the system starts without a desk, and the whole conversation runs over the serial line, questions of the checkweighman included. Whoever has that line has the computer, as with the desk: there is no password in front of either.

## With a model on this computer

The window **AI models** has four that run on this computer, and some that are asked over the network. The four were compared with llama.cpp for sixteen words each when they came in with 0.9.0 (three gave the same each time, the 9B fourteen times): [Qwen3.5](https://huggingface.co/Qwen) with 9, 4, 2 and 0.8 billion parameters, the numbers a model consists of. They are brought from Hugging Face in pieces, go on where they stopped, and are kept only if their checksum is the one in [the list](assets/gallery.txt). What calculates them is [in Canary and Humboldt](lamp) as everything else here, on all cores, and needs AVX2. What you write to such a model is not sent anywhere.

They answer, summarize and write. For building programs a larger model over the network is needed. **A small model is often wrong, and says it well.** On a machine with four rented cores the 9B read a question in about 80 seconds and wrote about two words a second.

## With a model elsewhere

Under Models in Tailorbird's window, or in `/settings/models`: one line for each, `name|anthropic or openai|address|what it is called there|words at most`. The second kind is what llama.cpp, Ollama, vLLM and LM Studio offer on a computer of your own. A model can look into the sources of this system, and for your files, folders and the network it has to ask you each time. Its words are shown as they come; how Taylor speaks is only about the system's own sentences, and can be switched off.

## With the tools of others

Servers for the Model Context Protocol are named on the same page, or in `/settings/partners`: `name|address`. Without a desk: `server NAME ADDRESS KEY`. Tailorbird is told which ones there are, and has to ask you for each use, with the tool, all of its values and the address. A yes can hold for a whole tool, until the work is over. A key lies where neither the model nor the work can read it, but not encrypted: whoever has the disk can. Spoken are the revisions 2026-07-28 and 2025-11-25, over HTTP. Servers that are started as a program, and OAuth, are not.

## What was done

The journal of the kernel is on a page of its own. A click, or `journal /notes/journal.jsonl` without a desk, writes it into a file that other programs read. `python3 tests/journal_check.py FILE` computes its chain again on another computer.

## Where to read on

- [Notes](NOTES.md): what works, what is missing, what is known to be wrong
- [What changed from version to version](CHANGES.md), with the commit and the checksum of each
- [Design](DESIGN.md), and [the kernel](kernel/README.md)
- **[The review of 1.0.0](acr/1.0.0/README.md)**: each claim, how it was tried, and what is open. [All reviews before it](acr/README.md), as they were written
- [Tests](tests/README.md)
- [Artwork](design/README.md)
- [Notices](NOTICES.md): what comes from others

Kirtus Justus asked for it, and Tailorbird, Taylor and the languages are his. It is built by Claude 1, a session of the AI model Claude Opus 5.6 by Anthropic. [Macaw](https://github.com/KirtusJ/Macaw), the editor for pictures in it, and many of the judges are by Claude 2, another session. No license was chosen yet for what is new here. What came from the earlier system is under [its MIT license](LICENSE-Humboldt-OS).
