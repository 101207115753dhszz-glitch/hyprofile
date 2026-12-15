#!/usr/bin/env python3
"""Create smaller web previews; never modify original files or their links."""
from pathlib import Path
from io import BytesIO
from html import unescape
from urllib.request import Request, urlopen
from urllib.parse import urlparse, parse_qs
import re
import json
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "optimized"
OUT.mkdir(exist_ok=True)
IMG = re.compile(r'<img\b[^>]*>', re.I)
SRC = re.compile(r'(\bsrc\s*=\s*)(["\'])([^"\']+)\2', re.I)
pages = [ROOT / "index.html"] + [ROOT / f"work{i}.html" for i in range(1, 10)]
cache = {}
report = []
def preview(src):
    if src in cache:
        return cache[src]
    result = src
    try:
        parsed = urlparse(src)
        remote = parsed.scheme in ("http", "https")
        if remote:
            if parsed.netloc != "drive.google.com" or parsed.path != "/thumbnail":
                return src
            file_id = parse_qs(parsed.query).get("id", [""])[0]
            if not re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
                return src
            target = OUT / f"calendar-{file_id}.webp"
            req = Request(src, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(req, timeout=20) as response:
                original = response.read(15_000_001)
            if len(original) > 15_000_000:
                raise ValueError("remote image too large")
        else:
            path = ROOT / src
            if path.suffix.lower() not in (".png", ".jpg", ".jpeg") or not path.is_file():
                return src
            target = OUT / path.relative_to(ROOT).with_suffix(".webp")
            target.parent.mkdir(parents=True, exist_ok=True)
            original = path.read_bytes()
        with Image.open(BytesIO(original)) as im:
            if getattr(im, "is_animated", False):
                return src
            im = ImageOps.exif_transpose(im)
            im.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
            im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
            buf = BytesIO()
            im.save(buf, "WEBP", quality=90, method=6)
            data = buf.getvalue()
        if remote or len(data) < len(original):
            with Image.open(BytesIO(data)) as check:
                check.verify()
            target.write_bytes(data)
            result = target.relative_to(ROOT).as_posix()
            report.append({"source": src, "preview": result, "original_bytes": len(original), "preview_bytes": len(data)})
    except Exception as exc:
        print(f"Kept original {src}: {exc}")
    cache[src] = result
    return result

for page in pages:
    old = page.read_text(encoding="utf-8")
    def replace_tag(match):
        tag = match.group(0)
        m = SRC.search(tag)
        if not m:
            return tag
        src = unescape(m.group(3))
        new = preview(src)
        if new == src:
            return tag
        return tag[:m.start(3)] + new + tag[m.end(3):]
    new = IMG.sub(replace_tag, old)
    if new != old:
        page.write_text(new, encoding="utf-8")
if report:
    report_path = OUT / "report.json"
    previous = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else []
    merged = {item["source"]: item for item in previous + report}
    report_path.write_text(json.dumps(list(merged.values()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Generated {len(report)} previews; {sum(x['original_bytes'] for x in report):,} -> {sum(x['preview_bytes'] for x in report):,} bytes")
