from __future__ import annotations

import json
import re
import shutil
import warnings
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


class PsdToolError(RuntimeError):
    pass


class DependencyMissingError(PsdToolError):
    pass


def require_psd_image():
    try:
        from psd_tools import PSDImage
    except ImportError as exc:
        raise DependencyMissingError(
            'Missing dependency: psd-tools. Install with: python -m pip install "psd-tools[composite]"'
        ) from exc
    return PSDImage


def require_pillow_image():
    try:
        from PIL import Image
    except ImportError as exc:
        raise DependencyMissingError(
            'Missing dependency: Pillow. Install with: python -m pip install pillow'
        ) from exc
    return Image


def check_dependencies() -> dict[str, Any]:
    result: dict[str, Any] = {"ok": True, "packages": {}}
    try:
        import psd_tools
        result["packages"]["psd_tools"] = getattr(psd_tools, "__version__", "unknown")
    except ImportError:
        result["ok"] = False
        result["packages"]["psd_tools"] = None
    try:
        import PIL
        result["packages"]["Pillow"] = getattr(PIL, "__version__", "unknown")
    except ImportError:
        result["ok"] = False
        result["packages"]["Pillow"] = None
    result["install"] = 'python -m pip install "psd-tools[composite]" pillow'
    return result


def _path(value: str | Path) -> Path:
    return Path(value).expanduser()


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _same_path(a: str | Path, b: str | Path) -> bool:
    return _path(a).resolve(strict=False) == _path(b).resolve(strict=False)


def backup_file(input_path: str | Path, backup_path: str | Path | None = None) -> str:
    source = _path(input_path)
    if backup_path is None:
        candidate = source.with_name(source.name + ".bak")
        counter = 1
        while candidate.exists():
            candidate = source.with_name(f"{source.name}.bak{counter}")
            counter += 1
    else:
        candidate = _path(backup_path)
    _ensure_parent(candidate)
    shutil.copy2(source, candidate)
    return str(candidate)


def default_output_path(input_path: str | Path, tag: str, suffix: str | None = None) -> str:
    source = _path(input_path)
    ext = suffix or source.suffix
    return str(source.with_name(f"{source.stem}{tag}{ext}"))


def _slug(text: str, max_length: int = 96) -> str:
    text = text.replace("/", "__")
    text = re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("._-")
    return (text or "layer")[:max_length]


def _safe_attr(obj: Any, name: str, default: Any = None) -> Any:
    try:
        return getattr(obj, name)
    except Exception:
        return default


def _safe_call(obj: Any, name: str, default: Any = None) -> Any:
    try:
        method = getattr(obj, name)
        return method()
    except Exception:
        return default


def _as_jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [_as_jsonable(item) for item in value]
    if hasattr(value, "name"):
        return value.name
    return str(value)


def _layer_entries(psd: Any) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    counter = 0

    def walk(container: Any, parent_path: str, depth: int) -> None:
        nonlocal counter
        children = list(container)
        totals = Counter(str(_safe_attr(layer, "name", "Layer")) for layer in children)
        ordinals: defaultdict[str, int] = defaultdict(int)
        for layer in children:
            name = str(_safe_attr(layer, "name", "Layer"))
            ordinals[name] += 1
            segment = name if totals[name] == 1 else f"{name}[{ordinals[name]}]"
            path_text = f"{parent_path}/{segment}" if parent_path else segment
            index = counter
            counter += 1
            entries.append({"index": index, "path": path_text, "depth": depth, "layer": layer})
            if bool(_safe_call(layer, "is_group", False)):
                walk(layer, path_text, depth + 1)

    walk(psd, "", 0)
    return entries


def _layer_info(entry: dict[str, Any]) -> dict[str, Any]:
    layer = entry["layer"]
    bbox = _safe_attr(layer, "bbox")
    return {
        "index": entry["index"],
        "path": entry["path"],
        "depth": entry["depth"],
        "name": _safe_attr(layer, "name"),
        "kind": _safe_attr(layer, "kind"),
        "visible": _safe_attr(layer, "visible"),
        "effectiveVisible": _safe_call(layer, "is_visible"),
        "opacity": _safe_attr(layer, "opacity"),
        "fillOpacity": _safe_attr(layer, "fill_opacity"),
        "blendMode": _as_jsonable(_safe_attr(layer, "blend_mode")),
        "bbox": _as_jsonable(bbox),
        "width": _safe_attr(layer, "width"),
        "height": _safe_attr(layer, "height"),
        "layerId": _safe_attr(layer, "layer_id"),
        "isGroup": _safe_call(layer, "is_group", False),
        "hasPixels": _safe_call(layer, "has_pixels"),
        "hasMask": _safe_call(layer, "has_mask"),
        "hasVectorMask": _safe_call(layer, "has_vector_mask"),
        "hasEffects": _safe_call(layer, "has_effects"),
    }


def inspect_psd(input_path: str | Path, include_layers: bool = True) -> dict[str, Any]:
    PSDImage = require_psd_image()
    psd = PSDImage.open(str(_path(input_path)))
    result: dict[str, Any] = {
        "path": str(_path(input_path)),
        "width": _safe_attr(psd, "width"),
        "height": _safe_attr(psd, "height"),
        "size": _as_jsonable(_safe_attr(psd, "size")),
        "colorMode": _as_jsonable(_safe_attr(psd, "color_mode")),
        "depth": _safe_attr(psd, "depth"),
        "channels": _safe_attr(psd, "channels"),
    }
    if include_layers:
        entries = _layer_entries(psd)
        result["layerCount"] = len(entries)
        result["layers"] = [_layer_info(entry) for entry in entries]
    return result


def _resolve_layer(psd: Any, layer_index: int | None = None, layer_path: str | None = None, layer_name: str | None = None) -> dict[str, Any]:
    entries = _layer_entries(psd)
    matches: list[dict[str, Any]] = []
    if layer_index is not None:
        matches = [entry for entry in entries if entry["index"] == int(layer_index)]
    elif layer_path is not None:
        matches = [entry for entry in entries if entry["path"] == layer_path]
    elif layer_name is not None:
        matches = [entry for entry in entries if str(_safe_attr(entry["layer"], "name", "")) == layer_name]
    else:
        raise PsdToolError("Specify layer_index, layer_path, or layer_name.")
    if not matches:
        raise PsdToolError("Layer not found. Run inspect_psd first and use a returned index/path.")
    if len(matches) > 1:
        indexes = [entry["index"] for entry in matches]
        raise PsdToolError(f"Layer selector is ambiguous. Use layer_index. Matches: {indexes}")
    return matches[0]


def _save_image(image: Any, output_path: str | Path) -> str:
    target = _path(output_path)
    _ensure_parent(target)
    ext = target.suffix.lower()
    if ext in {".jpg", ".jpeg"} and image.mode in {"RGBA", "LA"}:
        background = require_pillow_image().new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.getchannel("A"))
        image = background
    image.save(str(target))
    return str(target)


def export_composite(input_path: str | Path, output_path: str | Path, force: bool = False) -> dict[str, Any]:
    PSDImage = require_psd_image()
    psd = PSDImage.open(str(_path(input_path)))
    image = psd.composite(force=force)
    if image is None:
        raise PsdToolError("PSD composite returned no image.")
    saved = _save_image(image, output_path)
    return {"output": saved, "width": image.width, "height": image.height, "mode": image.mode}


def export_layer(
    input_path: str | Path,
    output_path: str | Path,
    layer_index: int | None = None,
    layer_path: str | None = None,
    layer_name: str | None = None,
    raw_pixels: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    PSDImage = require_psd_image()
    psd = PSDImage.open(str(_path(input_path)))
    entry = _resolve_layer(psd, layer_index, layer_path, layer_name)
    layer = entry["layer"]
    image = layer.topil() if raw_pixels else layer.composite(force=force)
    if image is None:
        raise PsdToolError("Selected layer produced no image.")
    saved = _save_image(image, output_path)
    info = _layer_info(entry)
    info.update({"output": saved, "imageMode": image.mode, "imageSize": [image.width, image.height]})
    return info


def export_layers(
    input_path: str | Path,
    output_dir: str | Path,
    visible_only: bool = True,
    include_groups: bool = False,
    raw_pixels: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    PSDImage = require_psd_image()
    psd = PSDImage.open(str(_path(input_path)))
    target_dir = _path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for entry in _layer_entries(psd):
        layer = entry["layer"]
        info = _layer_info(entry)
        if info["isGroup"] and not include_groups:
            skipped.append({"index": info["index"], "path": info["path"], "reason": "group"})
            continue
        if visible_only and not bool(_safe_call(layer, "is_visible", False)):
            skipped.append({"index": info["index"], "path": info["path"], "reason": "hidden"})
            continue
        image = layer.topil() if raw_pixels else layer.composite(force=force)
        if image is None:
            skipped.append({"index": info["index"], "path": info["path"], "reason": "no_image"})
            continue
        filename = f"{info['index']:04d}_{_slug(info['path'])}.png"
        output_path = target_dir / filename
        saved = _save_image(image, output_path)
        outputs.append({**info, "output": saved, "imageMode": image.mode, "imageSize": [image.width, image.height]})
    return {"outputDir": str(target_dir), "outputs": outputs, "skipped": skipped}


def edit_layer_properties(
    input_path: str | Path,
    output_path: str | Path,
    layer_index: int | None = None,
    layer_path: str | None = None,
    layer_name: str | None = None,
    new_name: str | None = None,
    visible: bool | None = None,
    opacity: int | None = None,
    fill_opacity: int | None = None,
    allow_overwrite: bool = False,
) -> dict[str, Any]:
    if _same_path(input_path, output_path) and not allow_overwrite:
        raise PsdToolError("Refusing to overwrite the source PSD. Provide a different output_path or allow_overwrite=True.")
    PSDImage = require_psd_image()
    backup_path = None
    if _same_path(input_path, output_path):
        backup_path = backup_file(input_path)
    psd = PSDImage.open(str(_path(input_path)))
    entry = _resolve_layer(psd, layer_index, layer_path, layer_name)
    layer = entry["layer"]
    if new_name is not None:
        layer.name = str(new_name)
    if visible is not None:
        layer.visible = bool(visible)
    if opacity is not None:
        opacity = int(opacity)
        if not 0 <= opacity <= 255:
            raise PsdToolError("opacity must be in the 0..255 range.")
        layer.opacity = opacity
    if fill_opacity is not None:
        fill_opacity = int(fill_opacity)
        if not 0 <= fill_opacity <= 255:
            raise PsdToolError("fill_opacity must be in the 0..255 range.")
        layer.fill_opacity = fill_opacity
    target = _path(output_path)
    _ensure_parent(target)
    psd.save(str(target))
    return {"output": str(target), "backup": backup_path, "layer": inspect_psd(target)["layers"][entry["index"]]}


def _validate_pixel_layer_support(psd: Any) -> None:
    if not callable(_safe_attr(psd, "create_pixel_layer")):
        raise PsdToolError("This psd-tools version does not expose PSDImage.create_pixel_layer; export a PNG or upgrade psd-tools.")


def _append_layer(psd: Any, layer: Any) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        psd.append(layer)


def add_pixel_layer(
    input_path: str | Path,
    image_path: str | Path,
    output_path: str | Path,
    name: str = "Generated Layer",
    top: int = 0,
    left: int = 0,
    opacity: int = 255,
    visible: bool = True,
    allow_overwrite: bool = False,
) -> dict[str, Any]:
    if _same_path(input_path, output_path) and not allow_overwrite:
        raise PsdToolError("Refusing to overwrite the source PSD. Provide a different output_path or allow_overwrite=True.")
    PSDImage = require_psd_image()
    Image = require_pillow_image()
    backup_path = None
    if _same_path(input_path, output_path):
        backup_path = backup_file(input_path)
    psd = PSDImage.open(str(_path(input_path)))
    _validate_pixel_layer_support(psd)
    image = Image.open(str(_path(image_path))).convert("RGBA")
    layer = psd.create_pixel_layer(image, name=name, top=int(top), left=int(left), opacity=int(opacity))
    layer.visible = bool(visible)
    _append_layer(psd, layer)
    target = _path(output_path)
    _ensure_parent(target)
    psd.save(str(target))
    info = inspect_psd(target)
    return {"output": str(target), "backup": backup_path, "addedLayerName": name, "layers": info.get("layers", [])}


def create_psd_from_images(output_path: str | Path, layers: list[dict[str, Any]], size: list[int] | tuple[int, int] | None = None, mode: str = "RGB") -> dict[str, Any]:
    if not layers:
        raise PsdToolError("layers must contain at least one image layer.")
    PSDImage = require_psd_image()
    Image = require_pillow_image()
    opened = []
    try:
        for item in layers:
            opened.append(Image.open(str(_path(item["path"]))).convert("RGBA"))
        if size is None:
            size = [opened[0].width, opened[0].height]
        psd = PSDImage.new(mode=mode, size=(int(size[0]), int(size[1])), depth=8)
        _validate_pixel_layer_support(psd)
        for image, item in zip(opened, layers):
            layer = psd.create_pixel_layer(
                image,
                name=str(item.get("name") or Path(item["path"]).stem),
                top=int(item.get("top", 0)),
                left=int(item.get("left", 0)),
                opacity=int(item.get("opacity", 255)),
            )
            layer.visible = bool(item.get("visible", True))
            _append_layer(psd, layer)
        target = _path(output_path)
        _ensure_parent(target)
        psd.save(str(target))
        return inspect_psd(target)
    finally:
        for image in opened:
            image.close()


def _resample_filter(Image: Any, name: str | None) -> Any:
    key = (name or "lanczos").lower()
    resampling = getattr(Image, "Resampling", Image)
    return {
        "nearest": getattr(resampling, "NEAREST"),
        "bilinear": getattr(resampling, "BILINEAR"),
        "bicubic": getattr(resampling, "BICUBIC"),
        "lanczos": getattr(resampling, "LANCZOS"),
    }.get(key, getattr(resampling, "LANCZOS"))


def edit_image(input_path: str | Path, output_path: str | Path, operations: list[dict[str, Any]]) -> dict[str, Any]:
    Image = require_pillow_image()
    from PIL import ImageEnhance, ImageOps

    image = Image.open(str(_path(input_path))).convert("RGBA")
    try:
        for operation in operations:
            op = str(operation.get("op") or operation.get("type") or "").lower()
            if op == "resize":
                image = image.resize((int(operation["width"]), int(operation["height"])), _resample_filter(Image, operation.get("resample")))
            elif op == "crop":
                box = (int(operation["left"]), int(operation["top"]), int(operation["right"]), int(operation["bottom"]))
                image = image.crop(box)
            elif op == "rotate":
                image = image.rotate(float(operation.get("degrees", 0)), expand=bool(operation.get("expand", True)), resample=_resample_filter(Image, operation.get("resample")))
            elif op == "flip-horizontal":
                image = ImageOps.mirror(image)
            elif op == "flip-vertical":
                image = ImageOps.flip(image)
            elif op == "brightness":
                image = ImageEnhance.Brightness(image).enhance(float(operation.get("factor", 1)))
            elif op == "contrast":
                image = ImageEnhance.Contrast(image).enhance(float(operation.get("factor", 1)))
            elif op == "opacity":
                factor = float(operation.get("factor", 1))
                alpha = image.getchannel("A").point(lambda value: max(0, min(255, int(value * factor))))
                image.putalpha(alpha)
            elif op == "paste":
                overlay = Image.open(str(_path(operation["path"]))).convert("RGBA")
                try:
                    position = (int(operation.get("left", 0)), int(operation.get("top", 0)))
                    image.alpha_composite(overlay, position)
                finally:
                    overlay.close()
            else:
                raise PsdToolError(f"Unsupported image edit operation: {op}")
        saved = _save_image(image, output_path)
        return {"output": saved, "width": image.width, "height": image.height, "mode": image.mode, "operations": operations}
    finally:
        image.close()
