"""BUG-17 — فایل تصویر پس از بارگذاری بسته می‌شود و خروجی تغییر نمی‌کند."""
from PIL import Image

from src.xgpedia.media import beat_sync_engine as engine


def _spy_open(monkeypatch):
    opened = []
    real_open = Image.open

    def spy(*a, **k):
        im = real_open(*a, **k)
        opened.append(im)
        return im

    monkeypatch.setattr(Image, "open", spy)
    return opened


def test_loader_returns_the_same_pixels(tmp_path):
    path = tmp_path / "p.png"
    Image.new("RGB", (4, 4), (10, 20, 30)).save(path)
    out = engine._safe_open_rgba(path)
    assert out.mode == "RGBA" and out.getpixel((0, 0)) == (10, 20, 30, 255)


def test_loader_closes_a_damaged_file(tmp_path, monkeypatch):
    """تصویر سالم را خود Pillow می‌بندد؛ نشتی وقتی است که decode وسط کار خطا بدهد."""
    path = tmp_path / "broken.png"
    Image.effect_noise((64, 64), 90).save(path)
    data = path.read_bytes()
    path.write_bytes(data[: len(data) // 2])
    opened = _spy_open(monkeypatch)
    assert engine._safe_open_rgba(path) is None
    assert opened and opened[0].fp is None
