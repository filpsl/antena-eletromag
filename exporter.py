"""Salva arquivos na pasta Download do celular (via MediaStore).

No Android 10+ os apps não podem escrever direto em /sdcard/Download; o jeito
oficial é pedir ao MediaStore para criar o arquivo. No PC, salva na pasta do
usuário.
"""
from __future__ import annotations

import os

from kivy.utils import platform


def save_to_downloads(filename: str, data: bytes, mime: str) -> str:
    """Grava `data` em Download/filename. Retorna onde o arquivo ficou."""
    if platform != "android":
        path = os.path.join(os.path.expanduser("~"), filename)
        with open(path, "wb") as f:
            f.write(data)
        return path

    from jnius import autoclass
    activity = autoclass("org.kivy.android.PythonActivity").mActivity
    resolver = activity.getContentResolver()
    ContentValues = autoclass("android.content.ContentValues")
    Downloads = autoclass("android.provider.MediaStore$Downloads")

    values = ContentValues()
    values.put("_display_name", filename)
    values.put("mime_type", mime)
    values.put("relative_path", "Download/")
    uri = resolver.insert(Downloads.EXTERNAL_CONTENT_URI, values)
    if uri is None:
        raise OSError("o Android não deixou criar o arquivo em Download")
    out = resolver.openOutputStream(uri)
    try:
        out.write(data)
    finally:
        out.close()
    return f"Download/{filename}"
