# Tailorbird OS

An operating system for x86-64 computers with UEFI. **It is being built, and it has only run in an emulator.** It is not ready for anybody's day, and nobody but its author has reviewed it.

It starts to a desk in about three seconds there, with windows, files, a terminal, a small web browser, settings and a firewall. In the middle of it is Tailorbird: you type what you need, watch the program being written, try it, and decide whether it goes into your system.

![The checkweighman asks whether a finished program may go into the system](docs/asks.png)

## What happens when you ask for something

1. The work begins in a **stall**: a room without network, without your files, and with limits. The mark on its windows is yellow, and no program can remove it.
2. A builder writes the program, from one of six kits or with a model that you chose. Taylor shows each step and each line.
3. It is compiled and tried in the stall. Its window is open, so you can try it too.
4. The **checkweighman**, a program without any model in it, compiles it once more and asks you. It shows what it computed from the bytes, and separately what the builder says.
5. If you say yes, it is in your list of programs. It gets a stall of its own there as well.

"Stop the work" ends everything in the stall. What the stall was allowed before is worth nothing from then on.

## What it is made of

| | Language | |
|---|---|---|
| [Gate](gate) | machine code, by the assembler of [Humboldt](https://github.com/KirtusJ/Humboldt) | what needs the rights of the processor |
| [Kernel](kernel) | [Canary](https://github.com/KirtusJ/Canary) | memory, processes, messages, stalls, grants, and a journal in which each entry carries the checksum of the one before |
| [Programs](programs), [libraries](lib), [kits](kits) | Humboldt | everything else, each in memory of its own |

The drivers, the file system, TLS and the desk began as programs of [Humboldt OS](https://github.com/KirtusJ/Humboldt-OS).

## Build and start it

With the command `humboldt` of Humboldt's `main`, and `canary` made from Canary's branch `compiled`:

```
sh kernel/make.sh CANARY kernel.canary
humboldt run build.txt system.txt --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output tailorbird.img
qemu-system-x86_64 -machine q35 -m 1024 -smp 2 -cpu max -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd -drive format=raw,file=tailorbird.img,if=virtio -nic user,model=virtio-net-pci
```

Do not write the image to a disk that holds something you need.

## Where to read on

- [Notes](NOTES.md): what works, what is missing, what is known to be wrong
- [Design](DESIGN.md), and [the kernel](kernel/README.md)
- [The review](acr/README.md): what is claimed, and what would count against it. It was written before the code
- [Tests](tests/README.md)
- [Notices](NOTICES.md): what comes from others

Kirtus Justus asked for it, and Tailorbird, Taylor and the languages are his. Claude 1 (Claude Opus 5.6 by Anthropic) builds it. No license was chosen yet for what is new here. What came from Humboldt OS is under [its MIT license](LICENSE-Humboldt-OS).
