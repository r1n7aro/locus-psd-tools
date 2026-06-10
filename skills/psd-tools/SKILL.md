# PSD Tools

## L1
Use when parsing, inspecting, exporting, modifying, or generating raster previews from Photoshop PSD/PSB files with Python. Ignore Unity-only texture import tasks unless they start from a PSD/PSB file.

## Instructions
1. Clarify the requested PSD operation before editing files: parse/inspect, export layers or composites, create generated images from PSD content, modify layer visibility/name/opacity, create a new PSD from generated images, or apply image edits to a layer/composite.
2. Prefer Python with `psd-tools` and Pillow-compatible raster operations. Use `python -m pip install "psd-tools[composite]" pillow` when dependency installation is approved; otherwise provide exact install commands and stop before destructive edits.
3. Before modifying a PSD, create a backup next to the source or write to an explicit output path. Never overwrite the source PSD unless the user explicitly asks.
4. Use package helper scripts in `scripts/` for repeatable operations:
   - `psd_helper.py` exposes importable helpers for layer tree inspection, composite export, per-layer export, visibility/opacity/name edits, adding generated PNGs as new pixel layers, creating PSDs from images, and Pillow-based raster edits.
   - `psd_tool.py` is a JSON-stdin adapter for deterministic command-line use from shell tasks.
5. For image understanding, first rasterize the PSD or target layer to PNG, then use `read` on the generated image so the model can inspect it. Keep generated preview files in `Library/Locus/tmp/` unless the user requests a durable export.
6. For image generation or image modification, generate or edit a PNG first. If writing changes back into PSD is requested, prefer adding that PNG as a new pixel layer and preserving the original layer; if a request cannot be represented safely in layered PSD form, export a modified raster/composite and state the limitation.
7. Validation path:
   - Run the adapter `check-deps` operation in a fresh environment.
   - Reopen the produced PSD/PSB or PNG with Python/Pillow.
   - For exports, check output file existence, image size, and mode.
   - For PSD edits, reopen with `psd-tools` and inspect changed layer properties.
   - For visual edits, provide the PNG path and use `read` when useful for image inspection.
8. Final report should include source path, output paths, whether the original PSD was preserved, dependency status, and any unsupported PSD features encountered.

Read [psd-tools notes](references/psd-tools.md) when the task needs details on supported operations, limitations, source links, or helper command schemas.
