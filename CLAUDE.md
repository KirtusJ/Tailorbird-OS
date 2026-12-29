# Tailorbird OS 2.0.0 handoff

Start with [the current integration review](docs/integration.md), [known limits](NOTES.md), [build and boot instructions](README.md), [design](DESIGN.md) and [the ACR record](acr/README.md). [Issue 14](https://github.com/KirtusJ/Tailorbird-OS/issues/14) holds the director handoffs. The earlier [1.0.0 gap list](acr/1.0.0/Gap.md) is historical evidence.

Use **main** as the sole baseline. The one tracked image is **tailorbird.iso**, without a bundled model. Check its digest against [the current record](CHANGES.md). Coordinate any new work with the owner. Retired branch names and old working copies are historical. Never publish them as current versions.

## Review and handoff

- Keep tests independent of the implementation where possible. Plant controlled faults and verify the judge detects them. Report the exact inputs and failed checks as well as passes.
- Distinguish a model review, a local test, a peer report, an outside human review and a physical-device result. Describe only what the evidence establishes.
- Use disposable virtual disks for installation and recovery tests. Preserve independent backups.
- Use the Humboldt and Canary revisions in [the check workflow](.github/workflows/check.yml). Build from a clean checkout with the pinned tools. Compare the bytes of made.iso and tailorbird.iso. Repeat the image and documentation checks before handoff.

```sh
python3 tests/same_version.py
python3 tests/links.py
python3 tests/sources.py --check
python3 tests/media_guide.py tailorbird.iso
```

A push to main verifies the image. Publication requires an explicit manual run of [the release workflow](.github/workflows/release.yml) on main with the exact version from RELEASE. Preserve test evidence separately from the single boot image. The model test option does not publish a second download.

## Historical design brief

The following requests explain earlier development. The baseline, handoff and publication instructions above supersede older release plans.

By Kirtus Justus, 24 December 2026, shortened only where it repeats itself:

> Comprehensively construct Tailorbird OS, a daily-driver ready, network-secure operating system focused on Adversarial Claim Review, Calibration, Collaboration, Construction, Containerization, Firewall, MCP servers, Core and GPU utilization, Machine-usable but human-first, a fully-fledged tailorbird application which is integrated directly into the os's kernel, and general plug-and-play modularity across the operating system; tailorbird application which works with different given models, with an animated Taylor mascot, and displayed vibe-code construction to the user, with the process wholly safeguarded. Ground against existing work on Tailorbird in the repos, but do not get stuck on it, we are working with an entirely fresh slate today.
>
> Emperor at the assembler level, the kernel written in Canary, scripting and bash work handled with Humboldt, and the operating system itself constructed mostly with a combination of Humboldt, Canary, and other languages. Absolutely no shortcuts or cheating.
>
> Can utilize royalty free images. Feel free to lean into the brand, and to show some love to the legacy of coal mining and coal workers. Stay grounded against the ACR protocol material on ACR Core, Cryptography, Science, Mathematics, Statistics, Engineering, and Quality Assurance as you go. This will take a while, so no need to rush, and take it one step at a time, and if it feels too easy along the way, it probably is, so stay cautious and rigorous.

This task comes first. Beside it runs a second one: take the whole Emperor family (Emperor, Splendida, Canary, Humboldt) on as your own, make the languages as good as they can be and fit for critical use, grounded in standards, evidence and literature, and get everything onto the `main` branches. Initiative is wanted, tunnel vision is not. **Empress was left out of that session on purpose.** Ask or wait for his word before touching it.

Taylor is a subject of the Emperor, and so are Scarlett and the others of her brand.
The wider story of the Emperor's realm is still an experiment and stays off `main` for now.

Later on the same day he added: work towards a full 1.0.0, with a broad focus. Tailorbird is not only for building: it can review, audit and talk, with whatever model is plugged in, and send what it makes elsewhere. Speed, cores and writing to the disk are hard problems to be solved. Taylor comes alive and leaves her window. **The engine of Tailorbird is written in Canary (and Emperor where useful), Humboldt is the glue and does the scripting, and the windows are Humboldt and Canary.** There is a way without windows. She has a voice of her own, chipper and practical, with plain speech as a setting. It never speaks over the model and costs no time. Quality assurance runs on the system and on the windows become important later. The review of the language family is closed; the languages are worked on where this system needs it. His judgement on how to get there: "Your judgement wins out here, not my rigid instructions."

Still later: "by the end, Tailorbirds branding should match the rest of the Emperor family in style and quality", and "Generally, Tailorbirds quality should be compared to other MCP services, OpenAI services, Anthropic services, and other enterprise services. Not to look like a toy". Both count for the release.

Reviews by others come as issues in this repository. They are checked against the system here before anything is repaired, and written into [the findings](acr/03_Findings.md) with who found them. Their programs are never run.

On 25 December 2026 he added: a 1.0 baseline on `main` for both images, labelled as experimental and waiting for testing. For what comes after it: no dangling names or buttons that do nothing, every common screen size without cut or overlapping text, USB sticks, Wi-Fi, a browser that runs today's pages (**Surfbird**), an editor for text (**Mockingbird**), installing programs, git and Freedoom among them. **Keep the Shop, files and storage in focus.** Tailorbirds' natural habitats belong into the brand. His laptop is an HP EliteBook 840 G7. "No permission needed on anything - take on the operating system as your own, and polish it without remorse."

## Implementation principles

- Favor plain, complete descriptions of user actions, data handling and network status.
- The implementation uses the Emperor family of tools. Tests and independent judges may use Python and shell.
- Treat submitted examples as data. Never run untrusted executables.
- Resolve competing edits through the active rendezvous and keep the evidence with the change.

### Trying it

`T=…; python3 tests/vm.py IMAGE ACTION…` for the windows. For everything about Tailorbird take the way in lines first: `sh tests/console.sh HUMBOLDT KERNEL.canary OUT.img`, then `python3 tests/talk.py OUT.img`. It takes two minutes and tries 44 conversations. For the windows `tests/look.sh … light` and `dark`, and look at the pictures. Then `tests/inside.py`, `tests/from_cd.py`, `tests/hostile.sh`, `tests/greedy.sh` (6 minutes), `tests/hall.sh`, `tests/shelf/run.sh`, `tests/kernel/model.py`.

### Writing the hall and the engine

`sh hall/make.sh CANARY HUMBOLDT "$PWD/hall.humboldt"` makes them, and says which functions programs can call: up to three values, no needs. The image takes them out of that file. All names in `hall/` and `engine/` share one space.

### Writing the kernel

- Build the pinned compiler and system using the [current instructions](README.md). Changes affecting a trusted input need [module review](acr/2.0/Primary/G5/README.md).
- Canary finds out itself where a name is needed and shares registers. When it says that no register is left, it names who holds them. Split the function: that has always made it better.
- Compare before you use a number from memory as a place: `if p >= P -> none`. The checker knows nothing about what is in memory.
- `x = a >> 33`, `if x != 0` says less to the checker than `if a >= SPACE`. A loop needs something that counts, up or down.
- Two loops that cross are not understood. Make two functions.
- If an honest function is refused, make the smallest text that shows it and repair the scout in Canary. That is part of this work. The rules of the checker are changed only in the text first (`rules/`), then in the checker *and* in the second reading (`attacks/judges/rules.py`), and then the judges run.

### Repositories

| | |
|---|---|
| [Humboldt](https://github.com/KirtusJ/Humboldt), [Humboldt OS](https://github.com/KirtusJ/Humboldt-OS) | the language of everything above the kernel; the older system whose programs and gate are the starting point |
| [Canary](https://github.com/KirtusJ/Canary) | the language of the kernel. Plan in `plan/`, rules in `rules/` |
| [Emperor](https://github.com/KirtusJ/Emperor), [Splendida](https://github.com/KirtusJ/Splendida), [Emperor-Family](https://github.com/KirtusJ/Emperor-Family) | machine code and its rules; proofs; what they share |
| [tailorbird](https://github.com/KirtusJ/tailorbird) | the older Tailorbird, a guest of PCP OS in Rust. For its lessons and its brand |
| [scarlett](https://github.com/KirtusJ/scarlett/tree/main/distributions/personal/method), [acr-protocol](https://github.com/KirtusJ/acr-protocol) | the method in full. [`acr/rulebook.md`](acr/rulebook.md) is our summary |
