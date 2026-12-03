# Writing a Pawlette plugin

A plugin is a folder with a manifest and data files. It carries no code: you pick one of the
engines the app has and give it what it needs.

```
plugins/my-plugin/
  plugin.json
  model.onnx
  LICENSE
```

## The manifest

```json
{
  "id": "my-plugin",
  "version": 1,
  "name": "My plugin",
  "summary": "One line about what it does",
  "licence": "BSD-3-Clause",
  "engine": "tiled_image",
  "model": {"file": "model.onnx", "scale": 4, "tile": 192, "overlap": 8},
  "files": ["plugin.json", "model.onnx", "LICENSE"],
  "actions": [
    {"id": "clean", "name": "Clean the picture", "icon": "sparkles",
     "input": "layer", "params": {"out_scale": 1}, "slots": ["menu", "toolbar"]}
  ]
}
```

| Field | Rule |
|---|---|
| `id` | Lowercase letters, digits and hyphens. The folder has the same name |
| `version` | A whole number. Raise it to offer an update |
| `files` | Every file of the plugin, by plain name, no subfolders |
| `actions[].input` | `layer`: the current layer, the result goes on a new layer above it. `page`: the whole picture, the result is saved as a PNG |
| `actions[].icon` | The name of an icon in the app. Unknown names show `sparkles` |
| `actions[].slots` | `menu` (Menu > PLUGINS), `toolbar` (offered when the user edits bars and quick access) |

## Engine: tiled_image

For models that take a picture and give a picture.

| Field | Meaning |
|---|---|
| `model.file` | ONNX, input `1x3xTxT` floats from 0 to 1 (RGB), output `1x3x(T*scale)x(T*scale)` |
| `model.tile` | T, from 32 to 1024. The input size is fixed when you export |
| `model.overlap` | Pixels of context on each side that are thrown away |
| `model.scale` | How much the model enlarges |
| `params.out_scale` | How much the result is enlarged. It has to divide `scale` |

Transparency does not go through the model; the app scales it apart. The app runs ONNX with
`tract`, which does not support every operator, so try your model in the app before
publishing. Convolutions, PReLU, pixel shuffle and nearest resize work.

`tools/convert_realesrgan.py` is a worked example of a conversion.

Size matters on a tablet. The bundled model (2.5 MB) takes about half a minute per megapixel.
The app takes at most 12 megapixels from a layer and 9 from a whole page.

## Trying it

On a desktop build: Menu > Plugins > Manage plugins > From folder, and choose your plugin's
folder. Errors are printed to the log with the `PENPLUGIN` prefix.

## Licences

Include the licence of the weights, not only of the code. Plugins whose weights forbid
commercial use are not accepted, since the app is sold.

## Publishing

1. Open a pull request adding your folder under `plugins/`, without the `.onnx`, and say where
   the model can be fetched and how it was converted.
2. A maintainer uploads the model as an asset of the release `<id>-v<version>`.
3. The maintainer runs `tools/build_catalog.py`, which records sizes and hashes and signs the
   catalog. The app refuses a catalog that is not signed with the project's key.
