# Where the tailorbird lives: the desktop background

![By day](../../docs/habitat-day.jpg)

The picture behind the windows of Tailorbird OS shows the home of the common tailorbird, *Orthotomus sutorius*, early in the morning and in a night with a full moon. It is one place, drawn twice. By day she sews. By night she sleeps on her nest, as a bird does that has eggs.

## What is true

| In the picture | In the world |
|---|---|
| **The bird**: a rust-coloured cap, an olive-green back, a pale underside, a long fine bill, a long tail that she holds up | These are the marks of the species ([BirdForum](https://www.birdforum.net/opus/Orthotomus_sutorius), [Wikipedia](https://en.wikipedia.org/wiki/Common_tailorbird)) |
| **The place**: a bush beside a garden, with fields behind it | She lives in gardens and parks, in scrub, at the edges of woods and on open farmland, over most of southern Asia. In towns she lives there too ([Natural History Museum, London](https://www.nhm.ac.uk/discover/the-bird-that-stitches-its-home.html)) |
| **The nest**: living leaves, drawn together at their edges and sewn, with soft down inside | She makes tiny holes along the edge of a leaf with her bill and pulls plant fibres or the silk of spiders and caterpillars through them. Mostly she takes one leaf, and one or two more when it is too small. The female sews. The nest hangs low, about one metre above the ground ([Natural History Museum](https://www.nhm.ac.uk/discover/the-bird-that-stitches-its-home.html)) |
| **The banana plants** at the edges | Farmers in West Bengal plant them beside vegetables and rice, against the wind ([Down To Earth](https://www.downtoearth.org.in/agriculture/agroforestry-boosts-rice-and-biodiversity-in-india-59377)) |
| **The tall palms** with round heads | Palmyra palms, *Borassus flabellifer*. They are common in West Bengal and grow here and there in Jharkhand ([Central Plantation Crops Research Institute](https://cpcri.gov.in/filemgr/webfs/download/Underutilized_palm.pdf)) |
| **The bamboo, and the wooded hills** | Jharkhand and Bihar have forests of sal and thickets of bamboo ([Botanical Survey of India](https://bsi.gov.in/uploads/userfiles/file/ENVIS/ABSTRACTS/11.%20Abstract%20Bihar%20&%20Jharkh%202018.pdf)). The hills of Parasnath reach into the coal district of Dhanbad ([forest department](https://forest.jharkhand.gov.in/know-your-division_dhanbad.aspx)) |
| **The mine** on the hill | Bird and coal share this land. In the valley of the Damodar lie the coalfields of [Raniganj](https://www.wikipedia.org/wiki/Raniganj_Coalfield), where coal has been dug since 1774, and [Jharia](https://wiki.fibis.org/w/Jharia_Coalfield_Railways). Old pits there had steam engines that wound the cages up and down, as the house beside the frame has one ([a mine near Barakar](https://bcclweb.in/upload/T_95186BEGUNIA%20final%20mine%20profile.pdf)) |

## What is not as in life

- **There is no such place.** It is put together from what grows and stands in that region. The mine is no particular mine.
- **The nest.** A real one hides in thick leaves, and the leaves close around it. Here it hangs free and stands open, so that one can see what it is. It has seven stitches. A real one can have 150 to 200.
- **The bush** has leaves like those of a fig. It is no exact species. An observer in India noticed that the birds like plants with larger leaves ([Roundglass Sustain](https://roundglasssustain.com/species/common-tailorbird-nest)).
- **The bird** is larger than she would be beside these leaves, and has the simple shapes of [Taylor](../../design/README.md). She is not Taylor: no helmet, no hammer.
- **The colours** are fewer and softer than in life.

## How it is made

[`make/habitat.py`](../make/habitat.py) draws it from numbers: 3840 × 2400 points, and the same bytes each time.

| File | For |
|---|---|
| [`habitat-day.png`](habitat-day.png), [`habitat-night.png`](habitat-night.png) | the masters |
| [`day.jpg`](../../assets/wallpaper/day.jpg), [`night.jpg`](../../assets/wallpaper/night.jpg) | the system, on large screens |
| [`day-1920.jpg`](../../assets/wallpaper/day-1920.jpg), [`night-1920.jpg`](../../assets/wallpaper/night-1920.jpg) | the system, on screens up to 1920 points wide. They are read in a quarter of the time |

Cut it from the middle. The bird, the nest and the mine stay whole on screens from 4:3 to 21:9. The top and the middle are calm, because windows lie there. `python3 tests/habitat.py HALL.humboldt` looks whether all of this is so, and `--no-mine` draws the same place without the mine.

**Rights:** drawn for Tailorbird OS. No license was chosen yet for what is new in this repository. Nothing was taken from anybody else's picture.
