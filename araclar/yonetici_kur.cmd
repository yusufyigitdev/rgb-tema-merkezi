@echo off
rem RGB Tema Merkezi - kurulumda yonetici izniyle bir kez calisir.
rem 1) PawnIO surucusunu kurar (RAM, bazi anakartlar gibi cihazlarin isiklari icin)
rem 2) Programla gelen OpenRGByi bir Windows hizmeti olarak kurar: bilgisayar acilinca
rem    yonetici yetkisiyle kendiliginden calisir, her seferinde onay penceresi cikmaz.
rem    Hizmet program klasorunun disina kopyalanir; boylece guncellemeler dosyalara takilmaz.
setlocal
set "LOG=%~dp0yonetici_kur.log"
echo %date% %time% basladi> "%LOG%"
if not "%~1"=="" if exist "%~1" (
  "%~1" -install -silent>> "%LOG%" 2>&1
  call echo PawnIO kurulum kodu %%errorlevel%%>> "%LOG%"
)
sc query OpenRGB >nul 2>&1
if not errorlevel 1 (
  echo Kullanicinin kendi OpenRGB hizmeti var; ayrica hizmet kurulmadi.>> "%LOG%"
  goto son
)
set "HEDEF=%ProgramData%\RGB Tema Merkezi\OpenRGB"
sc stop RGBTemaOpenRGB >nul 2>&1
ping -n 3 127.0.0.1 >nul
robocopy "%~dp0..\OpenRGB" "%HEDEF%" /MIR /R:2 /W:1 /NFL /NDL /NJH /NJS /NP>> "%LOG%" 2>&1
sc query RGBTemaOpenRGB >nul 2>&1
if errorlevel 1 sc create RGBTemaOpenRGB binPath= "\"%HEDEF%\OpenRGB.exe\"" start= auto DisplayName= "RGB Tema Merkezi - OpenRGB">> "%LOG%" 2>&1
sc description RGBTemaOpenRGB "RGB Tema Merkezi icin isik sunucusu (OpenRGB, GPL-2.0)" >nul 2>&1
sc start RGBTemaOpenRGB>> "%LOG%" 2>&1
:son
echo %date% %time% bitti>> "%LOG%"
exit /b 0
