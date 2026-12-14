@echo off
rem RGB Tema Merkezi kaldirilirken programin kurdugu OpenRGB hizmetini kaldirir.
sc stop RGBTemaOpenRGB >nul 2>&1
ping -n 3 127.0.0.1 >nul
sc delete RGBTemaOpenRGB >nul 2>&1
rmdir /s /q "%ProgramData%\RGB Tema Merkezi\OpenRGB" >nul 2>&1
exit /b 0
