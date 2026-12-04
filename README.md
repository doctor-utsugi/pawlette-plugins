# pawlette-plugins

Plugins for Pawlette, a drawing app. The app reads `catalog.json` from this repository and
downloads what the user picks.

To write one, see [docs/writing-plugins.md](docs/writing-plugins.md).

| Plugin | What it does | Licence |
|---|---|---|
| upscale-anime | Removes noise and enlarges drawings (Real-ESRGAN compact) | BSD-3-Clause |
| clean-scans | Cleans grain and blur from paper sketches (Real-ESRGAN general) | BSD-3-Clause |
| clean-scans-gentle | The same, keeping pencil and paper texture (Real-ESRGAN general, wdn) | BSD-3-Clause |
| upscale-anime-hq | Sharper upscaling for print, slower (Real-ESRGAN anime 6B) | BSD-3-Clause |

Each plugin keeps the licence of its own files in its folder.
