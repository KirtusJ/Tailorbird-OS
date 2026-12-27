# The brand of Surfbird

![Kai](mascot.png)

**Surfbird** is the web browser of Tailorbird OS. **Kai** is its bird: a surfbird, *Calidris virgata*, and a bird of the [Emperor family's](https://github.com/KirtusJ/Emperor-Family/blob/main/brand/README.md) kind: raised enamel, a dark line, an edge of ice, light from above on the left. He looks to the right.

He comes from [Scarlett](https://github.com/KirtusJ/scarlett/tree/main/branding/library/colour), where he wears cardboard glasses with one red and one cyan lens and rides a small wave of digits: the sea and the web. He keeps the glasses, the board and the wave here. The other birds of the family go without clothes and without legs. Kai and [Scout](../mockingbird/README.md) are the exception, because these things are how people know them, and nobody can surf without legs. Kirtus Justus asked for it.

## How to know him

| | |
|---|---|
| The living bird | a stocky wader of rocky shores, close to the breaking water. Short bill with an orange-yellow base, yellow legs, a white stripe along the wing, a white tail with a black band. In the breeding season dark spots below and rust-coloured feathers on the shoulder. Sources: [eBird](https://ebird.org/species/surfbi/CO), [USGS](https://www.mbr-pwrc.usgs.gov/id/htmid/h2820id.html), [BirdForum](https://www.birdforum.net/opus/Calidris_virgata) |
| What is his | the glasses, the teal board with a wave on it, the blue water |
| What nobody else in the family has | open wings, and water made of 0 and 1. The digits say nothing |
| What is not as in life | the living bird wades and feeds at the edge of the surf and does not ride on it. His head is larger than a real one |

The lens for his right eye is cyan and the one for his left eye is red, as it is usual with such glasses. The right one is nearer to us.

## Files

| Use | File | Size |
|---|---|---:|
| Transparent mascot | [`mascot.png`](mascot.png), [`mascot-1024.png`](mascot-1024.png) | 512, 1024 |
| Small mascot | [`icon.png`](icon.png) | 64 |
| Wordmark on light and dark | [`light.png`](light.png), [`dark.png`](dark.png) | 1440 × 360 |
| Head of a page | [`banner.png`](banner.png) | 1600 × 720 |
| Window "about" | [`about.png`](about.png) | 480 × 300 |
| One colour, from 16 points on | [`mark.svg`](mark.svg) | any |
| Sources | [`kai.svg`](kai.svg), `light.svg`, `dark.svg`, `banner.svg`, `about.svg` | any |
| For the system | [`system/`](system): `mark.icon` and `mark-night.icon` for title bars, `mark24` to `mark160` and the name as sprites | |
| In the list of programs | [`surfbird.icon`](../../assets/icons/surfbird.icon) | any |

Every SVG is flat and can be used as it is. [`make/enamel.py`](../make/enamel.py) gives it the light. `python3 brand/make/make.py LibreBodoni-Regular.ttf surfbird` draws everything anew, and `sha256sum --check --strict SHA256SUMS` compares.

## Colours

| Use | By day | On | By night | On |
|---|---|---|---|---|
| Letters of the name | `#102437` | `#f2f5f4` | `#f8f6ef` | `#142f45` |
| What stands out: a link, the chosen tab | `#1c4fae` | `#faf7f0` | `#8dbcff` | `#151d20` |
| Quiet words | `#13666f` | `#faf7f0` | `#6fc9c6` | `#151d20` |
| Letters on a button | `#ffffff` | `#1c4fae` | `#0a1730` | `#8dbcff` |
| Text that is selected | `#1d2b2f` | `#cfe3ff` | `#e9f1ff` | `#234a86` |

Blue is the water, teal is the board. All pairs have a contrast of at least 6.2 (WCAG 2.2 asks for 4.5 at level AA). `python3 tests/brand_colours.py` measures them out of [`colours.txt`](colours.txt). `#faf7f0` and `#151d20` are the papers of the system.

Only for pictures: board `#22a7a2` to `#0a5f6b`, lenses `#24a7dd` and `#e8323c`, feathers `#a78a76`, legs `#f4ab2c`. These colours belong to the frame of the browser. A page that is shown keeps its own.

## How it speaks

**In one sentence:** the web browser of Tailorbird OS. Surfbird is the program and Kai is the bird. Say in the same breath what it cannot show yet. When a page does not come, say which address, what went wrong and what one can do. No waves in a message.

**Where the bird stops:** he stands in the window "about", on the page for a new tab and at the head of a README. He is never where somebody decides about safety: a certificate that is not right, a download, a password, a page that wants a right. Those say plainly what is so.

## Letters and rights

The name is set in Libre Bodoni, the program in IBM Plex, both under the SIL Open Font License. The digits are letters of Libre Bodoni too. Kai belongs to Kirtus Justus, like Scarlett. He was drawn for this folder from contours, after [his picture of him](https://github.com/KirtusJ/scarlett/tree/main/branding/library/colour/kai-colour). Nothing was taken from anybody else's picture.
