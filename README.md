# pawlette-plugins

Plugins for Pawlette, a drawing app. The app reads `catalog.json` from this repository and
downloads what the user picks.

To write one, see [docs/writing-plugins.md](docs/writing-plugins.md).

| Plugin | What it does | Licence |
|---|---|---|
| upscale-anime | Removes noise and enlarges drawings, quick (Real-ESRGAN compact) or in high quality for print (Real-ESRGAN anime 6B) | BSD-3-Clause |
| clean-scans | Cleans grain and blur from paper sketches, or gently, keeping pencil and paper texture (Real-ESRGAN general and its wdn version) | BSD-3-Clause |
| flat-colours | Fills each area of your line art with its own color, ready to repaint | CC0-1.0 |
| remove-background | Cuts out the subject of a drawing or photo and leaves the background clear | Apache-2.0 |
| remove-background-anime | Cleaner cut-outs of anime characters and drawings, for computers | Apache-2.0 |
| ai-improve | Redraws your picture cleaner using an AI service and account you choose. Brings its own code | CC0-1.0 |
| advanced-models | 4 more figures and 21 more hairstyles for the 3D figures | CC-BY-4.0 |
| brushes-ink | An "Ink" tab: bristle ink, dry sumi, splatter, a soft 6B pencil and stipple | CC0-1.0 |
| brushes-nature | A "Nature" tab: fur, hair strands, foliage, tall grass, smoke and snow | CC0-1.0 |
| line-art | Extract line art reads the lines with a drawing model (informative-drawings) | MIT |
| local-ai-tools | Erases what you select and fills the gap from what surrounds it, on your device | MIT |

Each plugin keeps the licence of its own files in its folder.

The app shows a plugin's `how` steps and its `preview` pictures (`before.png` and `after.png`)
before it is downloaded. `tools/make_previews.py` makes those pictures from abstract shapes, run
through each plugin's own model; `tools/build_catalog.py` puts both in the catalog.
