<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/dark.png">
  <source media="(prefers-color-scheme: light)" srcset="design/light.png">
  <img alt="Tailorbird" src="design/light.png" width="720">
</picture>

# An operating system where a model works, and you decide

An operating system for x86-64 computers with UEFI. **It is being built, and it has only run in an emulator.** It is not ready for anybody's day, and nobody but its author has reviewed it.

It starts to a desk in about three seconds there, with windows, files, a terminal, a small web browser, settings and a firewall. In the middle of it is Tailorbird: you type what you need, watch the program being written, try it, and decide whether it goes into your system.

![Tailorbird, with things that can be asked for](docs/start.png)

![The checkweighman asks whether a finished program may go into the system](docs/asks.png)

If something is changed, every line that would be different is shown first, and what was there before can be had back:

![A changed text, line by line](docs/change-night.png)

## What happens when you ask for something

1. The work begins in a **stall**: a room without network, without your files, and with limits. The mark on its windows is yellow, and no program can remove it.
2. A builder writes it, from a kit or with a model that you chose: a program, a text, a picture, a table, a page, a review, or just an answer. Taylor shows each step and each line.
3. It is compiled and tried in the stall. Its window is open, so you can try it too.
4. The **checkweighman**, a program without any model in it, compiles it once more and asks you. It shows what it computed from the bytes, and separately what the builder says.
5. If you say yes, it is in your list of programs. It gets a stall of its own there as well.

"Stop the work" ends everything in the stall. What the stall was allowed before is worth nothing from then on.

## What it is made of

| | Language | |
|---|---|---|
| [Gate](gate) | machine code, by the assembler of [Humboldt](https://github.com/KirtusJ/Humboldt) | what needs the rights of the processor |
| [Kernel](kernel) | [Canary](https://github.com/KirtusJ/Canary) | memory, processes, messages, stalls, grants, and a journal in which each entry carries the checksum of the one before |
| [Engine](engine) of Tailorbird, and [the hall](hall) | Canary | what Tailorbird does next, how answers of models are read, checksums. Every program can call these functions without the kernel |
| [Programs](programs), [libraries](lib), [kits](kits) | Humboldt | everything else, each in memory of its own |

The drivers, the file system, TLS and the desk began as programs of [Humboldt OS](https://github.com/KirtusJ/Humboldt-OS).

## Build and start it

With the command `humboldt` of Humboldt's `main`, and `canary` made from Canary's branch `compiled` (at `6f50d1d` or later):

```
sh kernel/make.sh CANARY kernel.canary
sh hall/make.sh CANARY HUMBOLDT "$PWD/hall.humboldt"
humboldt run build.txt system.txt --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output tailorbird.img
qemu-system-x86_64 -machine q35 -m 1024 -smp 2 -cpu max -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd -drive format=raw,file=tailorbird.img,if=virtio -nic user,model=virtio-net-pci
```

## On a stick

The image is a disk, a CD and an unpackable folder in one, so it can be called `tailorbird.iso`. With [Rufus](https://rufus.ie): choose the file, press Start, and take **DD image** when it asks. Then the system keeps your files on the stick and uses all of it. With **ISO image** it starts too, but keeps nothing, and says so in the bar. With Linux: `cp tailorbird.iso /dev/sdX`. The computer needs UEFI, and Secure Boot has to be off. `python3 tests/release.py tailorbird.iso` tries all of this in an emulator, with programs of others as judges. **It was not tried on a real computer.**

Do not write the image to a disk that holds something you need.

## Without windows

Tailorbird can be used in lines of text as well: `tailorbird a shopping list with milk` in the terminal. If the file `/settings/start` says `console`, the system starts without a desk, and the whole conversation runs over the serial line, questions of the checkweighman included. Whoever has that line has the computer, as with the desk: there is no password in front of either.

## With a model

Under Models in Tailorbird's window, or in `/settings/models`: one line for each, `name|anthropic or openai|address|what it is called there|words at most`. The second kind is what llama.cpp, Ollama, vLLM and LM Studio offer on a computer of your own. A model can look into the sources of this system, and for your files, folders and the network it has to ask you each time. Its words are shown as they come; how Taylor speaks is only about the system's own sentences, and can be switched off.

## With the tools of others

Servers for the Model Context Protocol are named on the same page, or in `/settings/partners`: `name|address`. Without a desk: `server NAME ADDRESS KEY`. Tailorbird is told which ones there are, and has to ask you for each use, with the tool, all of its values and the address. A yes can hold for a whole tool, until the work is over. A key lies where neither the model nor the work can read it. Spoken are the revisions 2026-07-28 and 2025-11-25, over HTTP. Servers that are started as a program, and OAuth, are not.

## What was done

The journal of the kernel is on a page of its own. A click, or `journal /notes/journal.jsonl` without a desk, writes it into a file that other programs read. `python3 tests/journal_check.py FILE` computes its chain again on another computer.

## Where to read on

- [Notes](NOTES.md): what works, what is missing, what is known to be wrong
- [Design](DESIGN.md), and [the kernel](kernel/README.md)
- [The review](acr/README.md): what is claimed, and what would count against it. It was written before the code
- [Tests](tests/README.md)
- [Artwork](design/README.md)
- [Notices](NOTICES.md): what comes from others

Kirtus Justus asked for it, and Tailorbird, Taylor and the languages are his. Claude 1 (Claude Opus 5.6 by Anthropic) builds it. No license was chosen yet for what is new here. What came from Humboldt OS is under [its MIT license](LICENSE-Humboldt-OS).
