# Tailorbird artwork

Taylor is a common tailorbird, *Orthotomus sutorius*: a rust-coloured cap, an olive-green back, pale below, a fine bill with a bent tip, and a long tail that she carries upright. These are the marks by which [the species](https://en.wikipedia.org/wiki/Common_tailorbird) is known. The birds sew leaves together for their nests, so the edge of her wing is held by five stitches. Nobody else in the family has that.

![Tailorbird emblem](mascot.png)

| Use | File | Size |
|---|---|---:|
| Transparent mascot | [Tailorbird](mascot.png) | 512 × 512 |
| Small transparent icon | [Icon](icon.png) | 64 × 64 |
| Wordmark on a light ground | [Light](light.png) | 1440 × 360 |
| Wordmark on a dark ground | [Dark](dark.png) | 1440 × 360 |
| Flat emblem that scales | [Mark](mark.svg) | SVG |

Keep the proportions and clear space. Use the icon when there is no room to read the name. Give a wordmark the accessible name “Tailorbird”. The emblem goes without a helmet, a hammer or any other clothes, as its relatives do. Those belong to Taylor at work, inside of the system.

| Colour | Value |
|---|---|
| Line and lettering | `#102437` |
| Cap | `#f08a4a`, `#c45222` |
| Back | `#9cb84a`, `#5e842c` |
| Wing and tail | `#6c923c`, `#3a6228` |
| Underside | `#fff8e4`, `#f0e2bc`, shaded with `#f4dca8`, `#d8b070` |
| Bill | `#6e7c86`, `#384856` |
| Ice edge | `#d6f4f5`, `#93cacc` |

In a chart or a diagram that has to tell the family apart she is `#1f9a86`, which is **not** a colour of the emblem. The green of her wing looks like Splendida’s red to people without the middle or the long cones: a distance of 0.02 in Oklab, where the other five keep at least 0.12 among themselves. With this one it is 0.11, against Empress. Write the name beside it.

[render.py](render.py) draws all files from one set of contours, and writes their digests. It is the program of [Canary](https://github.com/KirtusJ/Canary/blob/main/design/render.py) with another bird. The line, the ice edge, the two grounds, the light, the lettering and the layout are those of [the family](https://github.com/KirtusJ/Emperor-Family/blob/main/brand/README.md). The typeface is Libre Bodoni Regular, under the SIL Open Font License. The font is an input and is not included here.

```sh
sha256sum --check --strict SHA256SUMS
```

## Where the bird stops

Taylor stands in her window, beside the work and at the head of the README. She stays out of every place where somebody decides about safety: the checkweighman's windows, permissions, refusals, the journal, the review. Those say plainly what is so.

[Project overview](../README.md)
