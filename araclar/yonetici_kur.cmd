@echo off
rem RGB Tema Merkezi - kurulumda yonetici olarak bir kez calisir.
rem 1) PawnIO surucusunu kurar (anakart, RAM gibi cihazlarin isiklari icin)
rem 2) Programla gelen OpenRGB icin yonetici yetkili bir gorev olusturur;
rem    program bu gorevi her seferinde onay penceresi cikarmadan baslatir.
if not "%~1"=="" if exist "%~1" "%~1" -install -silent
schtasks /create /tn RGBTema_OpenRGB /sc once /st 00:00 /rl highest /f /tr "\"%~dp0..\OpenRGB\OpenRGB.exe\" --server --server-host 127.0.0.1"
exit /b 0
