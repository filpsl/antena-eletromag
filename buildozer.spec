[app]
title = Medidor Wi-Fi
package.name = medidorwifi
package.domain = org.filpsl
source.dir = .
source.include_exts = py,kv,png
source.exclude_dirs = tests,bin,docs,.github,.buildozer
version = 1.0

# filetype: o Kivy 2.3.1 importa esse módulo ao iniciar, mas a receita do Kivy
# no p4a v2024.01.21 (fixado abaixo) não o inclui. Sem ele o app fecha ao abrir
# com "ModuleNotFoundError: No module named 'filetype'".
requirements = python3,kivy==2.3.1,pyjnius,android,filetype==1.2.0

orientation = portrait
fullscreen = 0

# Wi-Fi: ler estado e pedir scans. Localização/dispositivos próximos:
# exigidas pelo Android para ver SSIDs e resultados de scan.
android.permissions = ACCESS_WIFI_STATE,CHANGE_WIFI_STATE,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION,NEARBY_WIFI_DEVICES

android.api = 34
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.ndk = 25b
# Versão estável do python-for-android (Python 3.11). A de 2026 usa Python
# 3.14 e quebra ao instalar o charset_normalizer.
p4a.branch = v2024.01.21
# Mantém a tela ligada durante a medição.
android.wakelock = True

[buildozer]
log_level = 2
warn_on_root = 0
