# تحویل D202
فایل mbox را در ریشهٔ مخزن بگذارید و اجرا کنید (PowerShell):

    git am XGPedia_D202.mbox
    python check_env.py
    python -m pytest tests/ -q --basetemp=.pytest_tmp_run

انتظار: ردیف `brand fonts` بدون پیام اضافه و 1642 passed.
بعد از اعمال، فایل mbox و این فایل را پاک کنید.
