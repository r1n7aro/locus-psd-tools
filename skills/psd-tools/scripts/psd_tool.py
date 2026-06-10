from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import psd_helper


def _read_request() -> dict:
    if len(sys.argv) > 1:
        return json.loads(sys.argv[1])
    text = sys.stdin.read().strip()
    if not text:
        raise psd_helper.PsdToolError("Expected a JSON request on stdin or argv[1].")
    return json.loads(text)


def _dispatch(request: dict) -> dict:
    op = str(request.get("op") or request.get("operation") or "").lower()
    if op in {"check", "check-deps", "dependencies"}:
        return psd_helper.check_dependencies()
    if op == "inspect":
        return psd_helper.inspect_psd(request["input"], bool(request.get("includeLayers", True)))
    if op in {"export-composite", "composite"}:
        return psd_helper.export_composite(request["input"], request["output"], bool(request.get("force", False)))
    if op == "export-layer":
        return psd_helper.export_layer(
            request["input"],
            request["output"],
            request.get("layerIndex"),
            request.get("layerPath"),
            request.get("layerName"),
            bool(request.get("rawPixels", False)),
            bool(request.get("force", False)),
        )
    if op == "export-layers":
        return psd_helper.export_layers(
            request["input"],
            request["outputDir"],
            bool(request.get("visibleOnly", True)),
            bool(request.get("includeGroups", False)),
            bool(request.get("rawPixels", False)),
            bool(request.get("force", False)),
        )
    if op in {"edit-layer", "edit-layer-properties"}:
        output = request.get("output") or request.get("outputPath") or psd_helper.default_output_path(request["input"], "-modified")
        return psd_helper.edit_layer_properties(
            request["input"],
            output,
            request.get("layerIndex"),
            request.get("layerPath"),
            request.get("layerName"),
            request.get("newName"),
            request.get("visible"),
            request.get("opacity"),
            request.get("fillOpacity"),
            bool(request.get("allowOverwrite", False)),
        )
    if op in {"add-pixel-layer", "add-layer"}:
        output = request.get("output") or request.get("outputPath") or psd_helper.default_output_path(request["input"], "-with-layer")
        return psd_helper.add_pixel_layer(
            request["input"],
            request["image"],
            output,
            str(request.get("name", "Generated Layer")),
            int(request.get("top", 0)),
            int(request.get("left", 0)),
            int(request.get("opacity", 255)),
            bool(request.get("visible", True)),
            bool(request.get("allowOverwrite", False)),
        )
    if op == "create-psd":
        return psd_helper.create_psd_from_images(request["output"], request["layers"], request.get("size"), str(request.get("mode", "RGB")))
    if op in {"edit-image", "modify-image"}:
        return psd_helper.edit_image(request["input"], request["output"], request.get("operations", []))
    raise psd_helper.PsdToolError(f"Unsupported operation: {op}")


def main() -> int:
    try:
        request = _read_request()
        result = _dispatch(request)
        result = {"ok": True, **result} if isinstance(result, dict) and "ok" not in result else result
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "errorType": type(exc).__name__, "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
