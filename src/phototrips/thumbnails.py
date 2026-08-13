from __future__ import annotations
import io
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError

PLACEHOLDER = b"<svg xmlns='http://www.w3.org/2000/svg' width='320' height='240'><rect width='100%' height='100%' fill='#17212b'/><path d='M70 175l55-65 40 45 30-32 55 52z' fill='#50657a'/><circle cx='210' cy='70' r='22' fill='#d9a441'/></svg>"

class ThumbnailCache:
    def __init__(self, root: Path, size=(320, 240)):
        self.root = root; self.size = size; self.root.mkdir(parents=True, exist_ok=True)
    def get_or_create(self, source: Path, sha256: str) -> tuple[bytes, str]:
        target = self.root / f"{sha256[:24]}.jpg"
        if target.exists(): return target.read_bytes(), "image/jpeg"
        try:
            with Image.open(source) as image:
                image = ImageOps.exif_transpose(image).convert("RGB"); image.thumbnail(self.size)
                canvas = Image.new("RGB", self.size, "#17212b"); canvas.paste(image, ((self.size[0]-image.width)//2, (self.size[1]-image.height)//2))
                buffer = io.BytesIO(); canvas.save(buffer, "JPEG", quality=82, optimize=True); data = buffer.getvalue(); target.write_bytes(data); return data, "image/jpeg"
        except (OSError, UnidentifiedImageError): return PLACEHOLDER, "image/svg+xml"
