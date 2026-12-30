"""از ریشهٔ مخزن اجرا شود: python <پوشه>/apply_d198.py"""

import subprocess
from pathlib import Path

here = Path(__file__).resolve().parent
doc = Path("docs/decisions.md")
text = doc.read_bytes().decode("utf-8")
if "| D198 |" in text or "| D197 |" not in text:
    raise SystemExit("توقف: D198 از قبل هست یا D197 نیست؛ چیزی تغییر نکرد.")
# اگر patch ننشیند، git هیچ فایلی را تغییر نمی‌دهد
subprocess.run(["git", "apply", "--ignore-whitespace", str(here / "D198.patch")], check=True)
row = (here / "D198_row.md").read_text(encoding="utf-8").strip()
start = text.index("| D197 |")
end = text.find("\n", start)
nl = "\r\n" if "\r\n" in text else "\n"
if end < 0:
    text, end = text + nl, len(text + nl) - 1
doc.write_bytes((text[: end + 1] + row + nl + text[end + 1 :]).encode("utf-8"))
print("D198 اعمال شد.")
