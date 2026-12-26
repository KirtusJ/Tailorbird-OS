<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/dark.png">
  <source media="(prefers-color-scheme: light)" srcset="design/light.png">
  <img alt="Tailorbird" src="design/light.png" width="720">
</picture>

# An operating system where a model works, and you decide

For x86-64 computers with UEFI.

> **1.0.0 is experimental and waits for testing.** It is the first complete baseline: both images are built from the same commit, with a record of what was tried. It is not finished, and nobody says that it is secure or ready for daily work. Its makers tested it in emulators only. It was not yet tested on a real computer, or by anybody outside the project.
>
> **Nothing on the stick is encrypted, and there is no password.** Whoever has the stick can read your files and your keys for models. Do not keep the only copy of anything on it, and do not try it on a computer whose disks hold something you need.

[What works, what does not, and how each was tried](acr/1.0.0/README.md) is one page, and [what is missing before it stops being experimental](acr/1.0.0/Gap.md) is another. **Known to lose work:** Macaw, the editor for pictures, can close without asking although the last strokes are not saved. If you try the system, [tell us what happened](https://github.com/KirtusJ/Tailorbird-OS/issues/new): which computer, what you did, what you saw.

| | Get it | |
|---|---|---|
| **The default** | [`tailorbird.iso`](https://github.com/KirtusJ/Tailorbird-OS/raw/main/tailorbird.iso), 90 MB, version 1.0.0, at the front of this repository | no model inside. Use one over the network, [bring one](#with-a-model-on-this-computer) with the window *Models*, or use none at all |
| **With Qwen3.5 9B** | [release 1.0.0](https://github.com/KirtusJ/Tailorbird-OS/releases/tag/v1.0.0), three pieces that [become one file](#the-three-pieces-become-one-file), 5.8 GB | talks, summarizes and writes without any network. Needs a computer with 12 GB of memory (the model takes 8 of them) and a processor with AVX2. It is the same system, made from the same commit |

[How to put it on a stick and start it](#on-a-stick).

In an emulator it starts to a desk in about three seconds, with windows, files, a terminal, a small web browser, settings and a firewall. In the middle of it is Tailorbird, the program that builds things for you, and Taylor, the bird that speaks for it: you type what you need, watch the program being written, try it, and decide whether it goes into your system.

![Tailorbird, with things that can be asked for](docs/start.png)

The *checkweighman*, a part of the system without any model in it, asks you before a finished program goes in:

![The checkweighman asks whether a finished program may go into the system](docs/asks.png)

If something is changed, every line that would be different is shown first, and what was there before can be had back:

![A changed text, line by line](docs/change-night.png)

## What happens when you ask for something

This is how it is meant to work. [The review](acr/1.0.0/README.md) says what was tried of it.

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

This needs an x86-64 Linux, a shell, and two more repositories at the commits this release was built with. No other compiler. It takes about two minutes:

```
git clone --branch v1.0.0 https://github.com/KirtusJ/Tailorbird-OS && cd Tailorbird-OS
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

1. Take a stick that may be **erased**: 1 GB, or 16 GB for the one with the model.
2. In Windows, with [Rufus](https://rufus.ie): choose the file, press Start, and take **DD image** when it asks. If Windows offers to format the stick afterwards, say no.
   In Linux: `sudo cp tailorbird.iso /dev/sdX && sync`, where `sdX` is the stick and nothing else. The wrong letter erases a disk.
3. Switch **Secure Boot** off in the settings of the computer's firmware (UEFI).
4. Start the computer and choose the stick in its boot menu. The key for that menu is often F12, F9 or Esc.

The system then keeps your files on the stick and uses all of it. With **ISO image** instead of DD image it starts too, but keeps nothing, and says so in the bar. For the one with the model take DD image in any case.

**It was not tried on a real computer.** `python3 tests/release.py tailorbird.iso` tries all of this in an emulator, with programs of others as judges.

### The three pieces become one file

The version with the model comes in three pieces, because a file on GitHub may have 2 GB at most. You need about 12 GB of room. Put the three into one folder.

- Windows: click into the address bar of that folder, type `cmd`, press Enter, and paste this line:
  `copy /b tailorbird-qwen9b.iso.0+tailorbird-qwen9b.iso.1+tailorbird-qwen9b.iso.2 tailorbird-qwen9b.iso`
- Linux and macOS: `cat tailorbird-qwen9b.iso.? > tailorbird-qwen9b.iso`

Then compute the checksum: `certutil -hashfile tailorbird-qwen9b.iso SHA256` in Windows, `sha256sum` in Linux, `shasum -a 256` in macOS. It has to be the one that stands beside the same name in `SHA256SUMS`. If it is not, download the pieces again.

It is meant to leave the disks of the computer as they are, unless you save something there. In emulators it did: `python3 tests/other_disks.py tailorbird.iso` starts it from a stick beside four other disks and compares their bytes. `python3 tests/two_birds.py NEW.iso OLD.iso` does the same with another Tailorbird. [What is known to be wrong](acr/1.0.0/README.md).

**On a laptop:** there is no Wi-Fi yet. A network cable works with common cards, and a network over USB if the computer has no card the system knows: an adapter that speaks CDC-ECM, or an Android phone with USB tethering (RNDIS), which brings its own Wi-Fi along. An iPhone speaks neither. Take a mouse for USB with you, because most new trackpads are connected in a way that no driver here speaks. No sleep, no sound, no state of the battery. The bar always says in words whether you are connected, and Settings says why not.

Do not write the image to a disk that holds something you need.

## Without windows

Tailorbird can be used in lines of text as well: `tailorbird a shopping list with milk` in the terminal. If the file `/settings/start` says `console`, the system starts without a desk, and the whole conversation runs over the serial line, questions of the checkweighman included. Whoever has that line has the computer, as with the desk: there is no password in front of either.

## With a model on this computer

The window **Models** has four that run on this computer, and some that are asked over the network. The four were compared with llama.cpp for sixteen words each when they came in with 0.9.0 (three gave the same each time, the 9B fourteen times): [Qwen3.5](https://huggingface.co/Qwen) with 9, 4, 2 and 0.8 billion parameters, the numbers a model consists of. They are brought from Hugging Face in pieces, go on where they stopped, and are kept only if their checksum is the one in [the list](assets/gallery.txt). What calculates them is [in Canary and Humboldt](lamp) as everything else here, on all cores, and needs AVX2. What you write to such a model is not sent anywhere.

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
