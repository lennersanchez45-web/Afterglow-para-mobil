# Project primer

How Afterglow is built, from the road to the loudspeaker. No knowledge of game engines is needed; the special words are explained [at the end](#words).

1. [The whole project on one map](#the-whole-project-on-one-map)
2. [Technologies](#technologies)
3. [What happens in one frame](#what-happens-in-one-frame)
4. [How a picture is built](#how-a-picture-is-built)
5. [The endless road](#the-endless-road)
6. [Drifting](#drifting)
7. [Sound](#sound)
8. [Models and textures](#models-and-textures)
9. [Staying at 60 frames a second](#staying-at-60-frames-a-second)
10. [Other platforms](#other-platforms)
11. [Where to start reading](#where-to-start-reading)

## The whole project on one map

![Map of the project](primer/map.svg)

There is no ready-made game engine such as Unity or Unreal underneath. The engine is our own, written in Rust, and it has three parts:

- **Core** is the game itself: the car, the road, traffic, weather and score. It knows nothing about screens, keys or loudspeakers. Keys go in, the state of the world comes out.
- **Renderer** turns that state into a picture.
- **Sound** turns 26 numbers about the car and its surroundings, plus events such as a crash or a finished drift, into music and noise.

Around them sit thin shells, one for each place the game runs. The browser game and the recorder that makes our films share the same engine, so a film shows what the game really draws.

## Technologies

| Technology | What it does here | Why |
|---|---|---|
| [Rust](https://www.rust-lang.org) | The engine | Fast and predictable, and the same code runs in the browser and on a Mac |
| [WebAssembly](https://webassembly.org) | Carries the Rust code into the browser | Close to the speed of a native program |
| [WebGPU](https://www.w3.org/TR/webgpu/) | The browser's way to the graphics chip | Allows modern techniques the older WebGL does not, such as general computing on the chip |
| [wgpu](https://wgpu.rs) | Rust library that speaks to the graphics chip | One set of commands for WebGPU in the browser and Metal on a Mac |
| [WGSL](https://www.w3.org/TR/WGSL/) | Language of the shaders, the small programs that run on the graphics chip | Works unchanged in both places |
| AudioWorklet | The browser's own thread for sound | A slow picture cannot make the sound stutter |
| JavaScript, HTML, CSS | Page, menus, meters, Photo Mode controls | Sharp text and easy layout. No framework |
| [Blender](https://www.blender.org) with Python | Builds the models | Every model is a script, so it can be changed and rebuilt |

The core uses two small helper libraries, for vectors and for memory layout. The sound part uses none at all.

## What happens in one frame

![One frame of the game](primer/frame.svg)

The world always moves in steps of exactly 1/120 second, however fast the screen is. That makes driving feel the same on every computer. It also makes a run repeatable: the replay stores only which keys were pressed at each step and drives the run again.

## How a picture is built

![Five stages of a picture](primer/picture.svg)

This is called *deferred* rendering: first find out what is visible in each pixel, then light only that. Here is one real frame of the game, taken apart:

<table>
<tr>
<td width="50%" valign="top"><img src="primer/layer-colour.jpg" alt="Own colour"><br><b>Own colour.</b> Paint, asphalt and signs before any light falls on them</td>
<td width="50%" valign="top"><img src="primer/layer-direction.jpg" alt="Direction"><br><b>Direction.</b> Which way each surface faces, written as a colour</td>
</tr>
<tr>
<td width="50%" valign="top"><img src="primer/layer-corners.jpg" alt="Dark corners"><br><b>Dark corners.</b> Where light has trouble getting in. This is what sets the car firmly on the road</td>
<td width="50%" valign="top"><img src="primer/layer-bounced.jpg" alt="Bounced light"><br><b>Bounced light.</b> Neon and sky that reach a surface by way of another one</td>
</tr>
<tr>
<td width="50%" valign="top"><img src="primer/layer-reflections.jpg" alt="Road reflections"><br><b>Road reflections.</b> Rays followed across the picture. What the picture does not show comes from a view of the surroundings kept around the car</td>
<td width="50%" valign="top"><img src="primer/layer-finished.jpg" alt="Finished"><br><b>Finished.</b> Everything together, with lamps, rain, spray, glow and film</td>
</tr>
</table>

The bounced light and the reflections are brightened here so they can be seen.

The sky is calculated from how air scatters sunlight, so sunset colours, haze and the light on the car always belong together.

## The endless road

![The endless road](primer/road.svg)

A run starts from one number, the *seed*. The same seed gives the same road, and a new one gives a new run. The four areas come in shuffled order, and never the same one twice in a row.

Nothing may pop into view, so land is made in two layers. The coarse landscape is there first, far away in the haze. The detailed one melts into it as you come closer. Only a little is built in each frame, which keeps the ride smooth.

## Drifting

![Forces in a drift](primer/drift.svg)

In a drift the car travels one way and points another. The engine spins the rear tyres past their grip, and the front wheels steer against the slide to hold it.

The balance is unstable on purpose. For every bend and speed there is one angle that fits, and the car falls away from it to either side unless you correct it. Grip, weight on the wheels, wheelspin, tyre heat and rain all take part. The six cars differ in these values and not only in looks.

## Sound

![How sound is made](primer/sound.svg)

There are no recordings. Each engine's sound is built from single ignitions, in patterns measured from real engines of these kinds. The tyres howl because their rubber sticks and slips about nine hundred times a second. The music picks its key, chords and tunes from the seed and adds layers as the driving gets better.

## Models and textures

Cars are modelled by our own Blender scripts from measurements taken in photographs of real ones, without badges or names. Heavy models also get a lighter version for the distance.

The scripts pack everything into files of our own: `.agp` for models and `.agt` for textures. They are laid out the way the graphics chip wants them. For the way to the player they are put in an order that zips well and then zipped, 31 MB instead of 78; the browser unpacks them while they arrive, and they come out exactly as they were. Plants, rocks and ground surfaces start from free scans by [Poly Haven](https://polyhaven.com).

## Staying at 60 frames a second

A frame may take 16.7 thousandths of a second. The game reads off the graphics chip's own clock how long each frame kept it busy, and aims for about 12.4, which leaves some room. When a scene gets heavy, *Auto* draws the picture at a lower resolution, in eight steps from full size down to 39 % of width and height. The last stage then rebuilds the full size from several frames in a row, which hides most of it.

*Full* stays at full size and only gives way, to two thirds at the least, for as long as a scene does not fit.

Other savings: shadows, sky and surroundings are only partly redrawn each frame, smoke is worked out at half size, reflections at a half to a third and fog smaller still, and each lamp is counted only where its light arrives. While the menu is showing, the next course is already being built and sent to the chip, so *Drive* starts almost at once. Only starting again in the middle of a run still takes about a third of a second.

## Other platforms

The engine already runs in two places: in the browser on WebGPU, and in the recorder on a Mac, directly on Metal. An iPhone and Mac app is planned. It would use the same core, renderer and sound, and needs a new shell for the window, touch controls, the sound output and saved progress.

## Where to start reading

| If you want to know | Look at |
|---|---|
| how the car drives | [`crates/core/src/car.rs`](../crates/core/src/car.rs) |
| the rules, score and nitro | [`crates/core/src/game.rs`](../crates/core/src/game.rs) |
| how the road is planned | [`crates/core/src/track.rs`](../crates/core/src/track.rs) |
| how land and city are built | [`crates/core/src/world.rs`](../crates/core/src/world.rs) |
| the order of a frame on the graphics chip | [`crates/render/src/lib.rs`](../crates/render/src/lib.rs), function `render` |
| light, glow and lens | [`crates/render/shaders`](../crates/render/shaders), first `light.wgsl` and `post.wgsl` |
| engine and tyre sound, music | [`crates/audio/src`](../crates/audio/src) |
| how the page talks to the engine | [`crates/web/src/lib.rs`](../crates/web/src/lib.rs) and [`web/game.js`](../web/game.js) |
| how the cars are modelled | [`tools/blender/cars.py`](../tools/blender/cars.py) |
| how the driver is modelled | [`tools/blender/dparts.py`](../tools/blender/dparts.py) |
| how the driver moves | [`crates/render/src/driver.rs`](../crates/render/src/driver.rs) |

## Words

- **Frame**: one picture of the moving image. The game aims for 60 a second.
- **Shader**: a small program that runs on the graphics chip, often once for every pixel.
- **HDR**: light is calculated in its real range, from a dark alley to the sun, and only fitted to the screen at the end.
- **Global illumination**: light that has bounced off something before it arrives.
- **Metal**: Apple's way to the graphics chip.
- **Crate**: Rust's word for a package of code. Each folder in `crates` is one.

The diagrams are drawn by [`tools/docs/diagrams.py`](../tools/docs/diagrams.py).
