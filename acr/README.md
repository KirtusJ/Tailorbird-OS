# The reviews of Tailorbird OS

**Start with the [2.0.0 integration report](../docs/integration.md)**, [review plan](2.0/Primary/Opening.md), [acceptance cases](2.0/Primary/field/Acceptance.md) and [coordination thread](https://github.com/KirtusJ/Tailorbird-OS/issues/14). Earlier reviews below describe historical versions. References to branches and downloads in those records describe their state at the time.

| Review | About | State |
|---|---|---|
| [1.0.0](1.0.0/README.md) | the historical baseline | closed as incomplete: real computers and outside testers are missing |
| [0.9.4](0.9.4/README.md) | repairs after an outside review of 0.9.3. 0.9.4 itself was never published, its repairs are in 1.0.0 | closed, with [open findings](0.9.4/findings.md) |
| [The second round](round-2/README.md) | what comes after 1.0.0: a shop, a new window for files, a larger web browser. Archived design work | superseded |
| [The first](#subject) | the system from nothing to 0.9.0: this page and the stages below | [closed as incomplete](06_Closing_0.9.0.md) |

# The first review

A constructive Adversarial Claim Review: the system is built and examined at the same time. This page is the one record it needs. It was written before the first line of code, so that what counts as success could not be fitted to what came out.

| | |
|---|---|
| Method | Adversarial Claim Review 1.0, made by Kirtus Justus: Core, with Mathematics, Science, Engineering, Cryptography, Statistics and Quality Assurance. Core descriptor `9f5998dd…6fb0`. Its text is his and is not copied here |
| Adopted by | Kirtus Justus, directly, on 24 December 2026. Selecting all six modules is how his words "stay grounded against" were read |
| Director and principal | Kirtus Justus |
| Everything else | Claude 1 (Claude Opus 5.6): author, builder, challenger, checker. **So every check here is a self-check**, unless it says who else did it. Helpers that did not see the reasoning make separated first passes. They are the same model and not independent |
| Procedure | FULL: grounding, steelman, strawman, proposed demolition with the construction, findings and limitations, final checks |
| Expected finding | none stated |
| Calibration record | none, for any participant |

## Subject

A versioned brief and what is built from it. The brief, in the words of the request, shortened:

> a daily-driver ready, network-secure operating system focused on Adversarial Claim Review, Calibration, Collaboration, Construction, Containerization, Firewall, MCP servers, Core and GPU utilization, machine-usable but human-first, a fully-fledged Tailorbird application integrated into the kernel, plug-and-play modularity; works with different models, an animated Taylor mascot, construction displayed to the user, the process wholly safeguarded. Emperor at the assembler level, the kernel in Canary, scripting in Humboldt.

The whole is one image for x86-64 computers with UEFI, and the sources it is made from. Outside of it: the firmware, the processor, the devices, the models that are asked, and the emulator that the tests run in.

## Claims, and what would count against them

| | Claim | Counts as shown if | Counts against it |
|---|---|---|---|
| C1 | Every function of the kernel touches only the memory it was given, and always returns | the Canary checker accepts the exact module in the image, with *always ends* for each | an accepted function that does something else, on a processor or in a second reading of the rules |
| C2 | Everything that needs the rights of the processor is in the gate, and [`gate/rights.txt`](../gate) lists all of it | a decoder that shares no code with the assembler finds the same list in the image | one more such instruction anywhere |
| C3 | No program runs before a receiver has judged its bytes | reading, and programs with planted faults are refused | one that runs |
| C4 | An agent has no effect outside its stall that did not go through one place, `commit`, with a grant that covers it whole | every way out is listed, and each is tried without a grant, with half of one, with an old one and with somebody else's | an effect without a grant |
| C5 | After a halt nothing of the halted work is committed any more, whoever asks, and words in data neither cause nor prevent one | halts at random moments, also together with an approval, and halt words in files, pages, tools and models | one commit with the old term |
| C6 | After a power cut each file is the old one or the new one, and a disk without its key shows neither names nor contents | cuts at each write, compared with a model. The raw disk is searched for planted words | a mixture, or a planted word |
| C7 | Nothing goes in or out over the network that no rule allows. Keys of model accounts are never seen by the application or the model | packets are compared with the rules, from outside. Memory and messages of the application are searched for a planted key | a packet, or the key |
| C8 | Tailorbird works with models of different makers and with one on the machine itself, and stays useful without any | the same task with each, from the sentence to the running program | a task that only works with one |
| C9 | What Tailorbird shows as done was done | each line of the display is compared with the record of the kernel | a line without a record |
| C10 | It can be somebody's computer for the day | a list of ordinary tasks, done by a person on real hardware | see [the open part](#what-cannot-be-shown-from-here) |
| C11 | It uses all cores, and a GPU where there is one | finished work in a time, with one core and with all | no gain |
| C12 | The image can be made from its sources with Humboldt and Canary alone, and is the same each time | two builds on two systems have the same bytes | a difference, or another tool |
| C13 | What somebody types becomes an application: built in view, to the scope they gave, and part of their system as soon as they say yes | a list of requests of different size, from the sentence to the window. Time, bytes written and read, and tries are counted for each, and compared with the version before | one that needs a hand outside of Tailorbird, or that is installed without a yes |

C13 was added on 24 December 2026 while the kernel was being written, from a note of Kirtus Justus: this is where all of it leads, with speed and economy of reading and writing as things to be measured and improved. It is the last to be reached.

## What cannot be shown from here

There is no real computer in this workshop, only an emulator, and no person except Kirtus. So C10 will stay unresolved here, however well the rest goes, and so will anything that depends on real firmware, real devices or real graphics cards. That is known from the beginning.

## Stages

1. [Grounding](01_Grounding.md): what others found, and what follows from it
2. [What 1.0.0 has to be](02_Release.md): a fresh look after the first complete system ran
3. [Findings](03_Findings.md): what was found wrong, by whom, and what became of it
4. [Taylor's voice](04_Voice.md): a small review of its own
5. [Compared with what professionals use](05_Quality.md): what is there, and what is missing
6. [Where the review stands with 0.9.0](06_Closing_0.9.0.md): each claim with its finding, and what is left
7. [Claude 2's part](claude-2/02_Findings.md): connections, certificates, and the rights of the processor
8. [The second review](round-2/README.md), opened on 25 December 2026, with [its own findings](round-2/findings.md)
9. [What an outside review found in 0.9.3](0.9.4/README.md), and what 0.9.4 does about it. **C4 and C7 did not hold for 0.9.3, and its worst finding would have opened C3 and C5 as well**

**The letters:** V findings of the review of 1.0.0. In the first review and the second: C claims, R what 1.0.0 needs (in stage 2) or a reviewer (in stage 3), Q comparison with others, F findings of the first review, P claims and S findings of the second. L are the claims about the model on this computer, in stage 6.
