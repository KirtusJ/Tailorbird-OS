# 5 Compared with what professionals use

Kirtus Justus, 24 December 2026: Tailorbird's quality is to be compared with other MCP services, with those of OpenAI and Anthropic, and with enterprise services, and it is not to look like a toy. And her brand is to match the rest of the Emperor family in style and quality.

Read were the public documents of the others, in excerpts, and not their products. So the table compares what they *say* with what we *tried*. "Here today" holds for the emulator.

| | What the others offer | Here today | Missing |
|---|---|---|---|
| Q1 **A boundary, and questions at its edge** | Codex separates the two: [a sandbox sets the technical limits, a policy says when to stop and ask](https://developers.openai.com/codex/concepts/sandboxing). [Claude Code does it with the means of the operating system](https://docs.claude.com/en/docs/claude-code/sandboxing) | the same division, made by the kernel for every program: stall, grants, purses. 81 hostile tries, none open | nobody else has tried to break it |
| Q2 **Consent before a tool runs** | [MCP asks hosts for it](https://modelcontextprotocol.io/specification/2026-07-28.md), and to take descriptions of tools as untrusted. [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet) warns of tools that change after they were approved | each step outside of the stall is asked for, with all of its values. A yes belongs to a checksum and a term, so a changed thing needs a new one | nobody else has tried it |
| Q3 **Few questions, but the right ones** | Anthropic reports [84 % fewer questions](https://www.anthropic.com/research/claude-code-sandboxing) in its own use, after the sandbox came | inside of a stall nothing is asked | how many questions a usual task takes was not counted |
| Q4 **See what changed, line by line** | [Codex: a pane with the differences, comments on lines, and parts can be refused](https://developers.openai.com/codex/app/review) | every changed line, with the ones around it, before the yes, in the window and in lines of text. A judge makes the new text again from what is shown: 900 pairs, none wrong | comments on single lines, and saying yes to a part |
| Q5 **Take it back** | [Claude Code keeps a state before each request](https://code.claude.com/docs/en/checkpointing), and either the files or the conversation can go back to it | the version before each change and each removal is kept, 40 of them, and comes back by one click or by saying so. Doing it twice goes forward again. If the old version cannot be kept, it is not replaced | going back several steps at once; the conversation does not go back |
| Q6 **Know what was done** | [OpenAI: logs of requests, approvals and network, which a company can collect](https://openai.com/index/running-codex-safely/) | a journal in the kernel, chained by checksums, on the disk. It is written into a file as lines of JSON, in words and with the raw entry, so that anybody can compute the chain again: [`tests/journal_check.py`](../tests/journal_check.py) does, and shares nothing with the system | sending it to a collector by itself; OpenTelemetry |
| Q7 **Rules from whoever is responsible** | [Codex: requirements a user cannot override](https://developers.openai.com/codex/enterprise/managed-configuration) | settings for one person | a file of rules that settings cannot widen |
| Q8 **Several tasks at a time** | [Codex: threads side by side, each with its own copy of the files](https://developers.openai.com/codex/app/features) | a queue, one after the other | tasks side by side |
| Q9 **Tools of others** | all of them are MCP clients | an MCP server of the current revision, 2026-07-28, and a client for it, and for 2025-11-25. Each use is asked for, with the tool, all of its values and the address. A yes for a whole tool holds in that stall only. The key never comes near the model or its work. Tried with a strict server of our own and with the official SDK for Python, 2.3.0 | OAuth, servers that are started as a program, resources, prompts, tasks, and questions a server asks in the middle |
| Q10 **Certificates, support, accounts for teams** | [Anthropic lists SOC 2 and ISO 27001](https://code.claude.com/docs/en/security) | nothing | will not be in 1.0.0, and is said so |

## What must be true of the look

"Not like a toy" is a judgement, so these are the things it is judged by. Each is looked at in pictures of every window, at two sizes and in both kinds of light:

1. Every control has its states: at rest, under the pointer, pressed, with the keyboard on it, switched off.
2. Text on its ground reaches a contrast of 4.5, large text 3 ([WCAG 2.2](https://www.w3.org/TR/WCAG22/), 1.4.3). This is computed for all pairs of colours that are used.
3. Everything can be done with the keyboard.
4. Distances come from one scale, and nothing touches or is cut off.
5. A window with nothing in it says what belongs there. A failure says what happened and what can be done.
6. Taylor is drawn by the rules of [the family's brand](https://github.com/KirtusJ/Emperor-Family/tree/main/brand): a real bird, raised enamel, an edge of ice, one thing nobody else has. She is measured by the same program as the others.
7. Where a decision about safety is made, no bird and no wink. That is a rule of the family as well.

## Order

Q4 and Q5 came first, since a person cannot answer for a change they cannot see or undo. Then Taylor's emblem and the look, then Q9 and Q6. Q7 is next. Q8 last, and perhaps not in 1.0.0.

## State of the look, 24 December 2026

`tests/look.sh` goes through 29 views with a stand-in for a model, by day and by night, at 1280 × 800. All were looked at by their maker, not by anybody else. `tests/contrast.py` computes 2: at first 9 pairs were too low, now none of those it knows is. Taylor's emblem and wordmark are "of the family" by the family's program (6). **Not done:** a second size of screen, 3 (everything with the keyboard), and the icons of the other programs, which are flat and not enamel.

