import base64
from pathlib import Path

TINY_JPEG = base64.b64decode("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////2wBDAf//////////////////////////////////////////////////////////////////////////////////////wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAX/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIQAxAAAAEf/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABBQJ//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAwEBPwF//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAgEBPwF//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQAGPwJ//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPyF//9oADAMBAAIAAwAAABAf/8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAwEBPxB//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAgEBPxB//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxB//9k=")

def generate_sample_library(destination: Path) -> list[Path]:
    destination.mkdir(parents=True, exist_ok=True); created = []
    for relative in ["phone/20260702_090000.jpg", "phone/20260702_090100_copy.jpg", "camera/20260703_101500.jpg"]:
        path = destination / relative; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(TINY_JPEG); created.append(path)
    video = destination / "phone/20260704_120000.mp4"; video.write_bytes(b"synthetic-not-a-real-video"); created.append(video)
    note = destination / "README.txt"; note.write_text("Synthetic fixture only; no personal media.\n", encoding="utf-8"); created.append(note); return created
