# psd-tools Notes

Use this reference when `/psd` work needs concrete command schemas, library capability boundaries, or validation details.

## Primary library

Prefer [`psd-tools`](https://psd-tools.readthedocs.io/) for Python PSD/PSB work. The official docs show:

- Install: `python -m pip install "psd-tools[composite]" pillow`.
- Open: `PSDImage.open("file.psd")`.
- Export composite: `psd.composite().save("out.png")`.
- Iterate layers, inspect groups, and export individual layers with `layer.composite()` or raw pixels with `layer.topil()`.
- Save PSD/PSB changes with `psd.save("out.psd")`.
- Editable layer properties include `name`, `visible`, `opacity`, and `fill_opacity`.
- Creating a new pixel layer from a Pillow image is supported through `create_pixel_layer(...)`, then append/insert it into the PSD layer tree.

Official docs to check when behavior matters:

- Usage: https://psd-tools.readthedocs.io/en/stable/usage.html
- High-level API: https://psd-tools.readthedocs.io/en/latest/reference/psd_tools.api.html
- Layer API: https://psd-tools.readthedocs.io/en/latest/reference/psd_tools.api.layers.html

## Important limitations

- Photoshop rendering parity is not guaranteed. The official usage page notes that saved composite previews and exported composites can differ from Photoshop because rendering support is limited.
- Advanced compositing needs the `composite` extra; vector shapes, strokes, gradients, patterns, and layer effects may require optional dependencies.
- Most layer effects are unsupported, and adjustment-layer rendering support is limited.
- Writing back arbitrary edits into an existing layer's pixel data is not the safest default. Prefer adding a generated/modified PNG as a new pixel layer, hiding the original layer if requested, or exporting a flattened modified PNG when layered PSD preservation is not required.
- Always preserve the source PSD unless the user explicitly asks for overwrite. If overwrite is allowed, create a backup first.

## JSON adapter

Run from a shell with JSON on stdin or argv[1]:

```sh
python C:/Users/admin/AppData/Roaming/locus/skills/psd-tools/scripts/psd_tool.py '{"op":"check-deps"}'
```

Common operations:

```json
{"op":"inspect","input":"Assets/Art/source.psd"}
```

```json
{"op":"export-composite","input":"source.psd","output":"Library/Locus/tmp/source-preview.png","force":false}
```

```json
{"op":"export-layer","input":"source.psd","layerIndex":3,"output":"Library/Locus/tmp/layer-3.png"}
```

```json
{"op":"export-layers","input":"source.psd","outputDir":"Library/Locus/tmp/source-layers","visibleOnly":true}
```

```json
{"op":"edit-layer","input":"source.psd","output":"source.modified.psd","layerIndex":3,"newName":"Button_Normal","visible":true,"opacity":255}
```

```json
{"op":"edit-image","input":"Library/Locus/tmp/source-preview.png","output":"Library/Locus/tmp/source-preview-edited.png","operations":[{"op":"resize","width":1024,"height":1024}]}
```

```json
{"op":"add-pixel-layer","input":"source.psd","image":"Library/Locus/tmp/generated.png","output":"source.with-generated.psd","name":"Generated Patch","left":0,"top":0,"opacity":255}
```

```json
{"op":"create-psd","output":"generated.psd","size":[1024,1024],"layers":[{"path":"background.png","name":"Background"},{"path":"foreground.png","name":"Foreground","left":100,"top":40}]}
```

## Validation checklist

1. Run `check-deps` before the first PSD operation in a fresh environment.
2. For any PSD edit, reopen the output with `inspect` and verify layer count plus changed properties.
3. For image exports/edits, verify the output exists and the returned width/height/mode are expected.
4. For visual understanding, export PNG to `Library/Locus/tmp/`, then use `read` on the PNG.
5. If Photoshop-exact rendering matters, state that final visual approval must happen in Photoshop or another PSD-aware editor.
