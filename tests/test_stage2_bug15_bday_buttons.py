"""BUG-15 — دکمه‌های قالب تولد handler دارند."""
import re
from pathlib import Path


def test_every_birthday_button_prefix_has_a_handler():
    src = Path("src/xgpedia/publishers/bot_studio_bday_transfer_tot.py").read_text(encoding="utf-8")
    sent = set(re.findall(r'callback_data=f?"([a-z]+):', src))
    handled = set(re.findall(r'F\.data(?:\.startswith\(| == )"([a-z]+):', src))
    assert sent - handled <= {"noop", "cz", "menu", "nav", "studio"}, sent - handled
    assert 'callback_data=f"bdayc:tpl_use:{idx}"' in src
