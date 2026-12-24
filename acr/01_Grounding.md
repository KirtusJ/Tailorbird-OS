# 1 Grounding

What others found who tried something like it, and what that decides here. Read on 24 December 2026 unless another day is given. "Read" says how much of it.

## A kernel that a machine can check

| Source | Read | What it says | What follows |
|---|---|---|---|
| Nelson and others, [Hyperkernel](https://unsat.cs.washington.edu/papers/hyperkernel.pdf), SOSP 2017 | summary, slides, lecture notes | A kernel can be verified without hand-written proofs if its interface is *finite*: no loops without a bound, no recursion, addresses of the kernel apart from those of programs. One core only | The kernel here is written the same way: every call does a bounded amount of work, all tables have a fixed size. Canary's checker needs that too. But Hyperkernel's solver shows that the calls do the *right thing*; Canary only shows that they touch nothing else and return. That difference is stated wherever C1 is |
| Yang and Hawblitzel, [Verve](https://www.microsoft.com/en-us/research/?p=159433), PLDI 2010 | summary, on 22 December | A small layer in assembler below a kernel in a safe language | The gate is that layer |
| seL4: [Evaluation of coarse-grained locking](https://arxiv.org/pdf/1609.08372), 2016, and [the lock of seL4](https://arxiv.org/pdf/2407.20559), 2024 | summaries | One lock around a kernel with short paths is a reasonable way to more cores. The published proof of seL4 is for one core; the one for several was put on hold | One lock here as well, around calls that all end soon. What two cores do at once is tested and *not* shown by any checker |
| Aiken and others, [Deconstructing Process Isolation](https://www.microsoft.com/en-us/research/?p=153488), 2006 | on 22 December | What the walls of the hardware cost, and what walls in software cost | Both walls stay |

## An assistant that builds things

| Source | Read | What it says | What follows |
|---|---|---|---|
| Debenedetti and others, [Defeating Prompt Injections by Design](https://arxiv.org/abs/2503.18813), 2025 | summary | Do not ask the model to resist; take the decision out of its reach. Control comes from the trusted request, data carries its origin, and a rule is checked at each tool. It solved 77 % of a test's tasks with that guarantee, against 84 % without any | Every buffer has an origin: the machine, the person, or data. Models, pages, files and tools only ever produce data. Data can ask. Only a grant allows |
| [A survey of 2025](https://arxiv.org/pdf/2502.14296), section 9.2 in its present version | a passage | Tests of agents against known attacks say little: new attacks raised the success from 11 % to 81 % in one evaluation, and more tries raise it further | No claim here rests on a model behaving well |
| [Model Context Protocol, 28 July 2026](https://modelcontextprotocol.io/specification/2026-07-28/changelog) | the list of changes | No sessions any more: each request carries its version. `server/discover`, `Mcp-Method` and `Mcp-Name` in the header, results say `complete` or `input_required` | The server and the client speak this version, and the one before for older partners. A state handle is never a proof of who asks |
| The method itself, on permission, halts, receipts and hostile input | in full, by a helper | See the rules in [the design](../DESIGN.md) | Its parts that a machine can check become parts of the kernel |

## Tailorbird until now

[KirtusJ/tailorbird](https://github.com/KirtusJ/tailorbird) at `645b4c2`, README and the notes on its live display read in full, the code not. It is a guest for PCP OS in Rust. Nothing of its code is used. What is taken over, because it was decided by the owner or found the hard way:

- Tailorbird is the program. Taylor is the bird: a tailorbird with a leaf-green back, cream front, yellow hard hat and a hammer, on a branch. Hard-hat yellow `#f2c230`, leaf green `#7fae5c`, cream `#f1f4e4`.
- Taylor is a subject of the Emperor, and so are Scarlett and the others of her brand. This is the owner's word of 24 December 2026. Here it is also how the system is built: she works by leave of the kernel, and the kernel stands on the Emperor's gate.
- She never says that something happened unless the system confirmed it.
- Words of the assistant, proposals, and what the kernel did are three different things and look different.
- A stop and an approval in the same moment were a real mistake there. Here one counter decides it, see *term* in the design.

## The people whose words we borrow

The names of parts in this system come from coal mining, and some of them were rights that people fought for. So they should be used rightly.

- **The checkweighman** was elected by the miners to stand beside the owner's scale and weigh again, because they were paid by weight. In Britain this became a right in 1860, and for 27 years an owner could still dismiss one he disliked ([overview](https://en.wikipedia.org/wiki/Checkweighman), and [a debate of 1889](https://api.parliament.uk/historic-hansard/commons/1889/mar/08/infringements-of-the-coal-mines) about one kept from his work by force). Here the record of what an agent did is kept by the kernel, where the agent cannot reach it.
- **The tally** was a numbered disc that a miner left at the lamp room, so that everybody knew who was below. On 3 May 1887 an explosion in the Number One mine in Nanaimo killed 150 people. The Chinese miners among them stand in the official list as "names unknown", with the numbers of their tallies, and [the monument](https://en.wikipedia.org/wiki/1887_Nanaimo_mine_explosion) shows numbers for them, too. So on the board of this system nothing is only a number: every program is there with its name, with who started it, and what it may do.
- **The canary** is in the language already.
- At Coal Creek near Fernie [128 died](https://thecanadianencyclopedia.ca/en/article/coal-mining-disasters) on 22 May 1902.

## What this stage does not settle

Sources marked "summary" were not read in full. Nothing here says that the system will work. Standards for the disk, the network and passwords are grounded where they are built.
