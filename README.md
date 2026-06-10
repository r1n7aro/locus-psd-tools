# PSD Tools

Locus Skill plugin for inspecting, exporting, modifying, rasterizing, and creating Photoshop PSD/PSB assets with Python.

## Usage

Install the plugin in Locus, then invoke the Skill with `/psd <psd-path> [operation]`.

The Skill uses Python with `psd-tools[composite]` and Pillow for PSD/PSB parsing, layer export, composite rasterization, safe layer property edits, and generated PNG/PSD workflows.
