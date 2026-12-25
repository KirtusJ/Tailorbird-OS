# Macaw in Tailorbird OS

[Macaw](https://github.com/KirtusJ/Macaw) is the editor for pictures: layers, brushes, selections, shapes, letters, filters, and undo for all of it. Whatever is done in it is a line of text, so Taylor can paint in it too: Ctrl T, a wish, and her commands are carried out while one looks. Each can be taken back or changed by hand.

| | |
|---|---|
| `macaw.txt` | the program in one text, made by `gather.txt` in the tools of Macaw. Change it there |
| `kernels/` | its functions in Canary, for [the hall](../hall/README.md). All begin with `mc_` |
| `rodrick.png` | the bird at its beginning. Macaw painted him |

They come from Macaw with `sh tools/to_system.sh HUMBOLDT THIS-FOLDER`.

**What it may do:** use the files that the person picks, and ask a model (`own models` in `assets/apps.txt`). It gets no network and no other file. The model sees the commands, and what the picture is made of in words: sizes, names of layers and their places. It never sees points of the picture or the name of a file. Of what it answers, only commands are carried out, and those for files are refused.

**Tried by** the window test in Macaw's repository, with mouse and keys in the emulator.
