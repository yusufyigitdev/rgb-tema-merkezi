; RGB Tema Merkezi - Inno Setup kurulum betigi
; Derleme: derle.py otomatik calistirir (ya da: ISCC /DSurum=1.0.0 kurulum.iss)

#ifndef Surum
  #define Surum "1.0.0"
#endif
; Ad: klasor ve dosya adi (degistirme: eski kurulumlar guncellenemez). Gorunen: kullanicinin gordugu ad
#define Ad "RGB Tema Merkezi"
#define Gorunen "RGB Theme Center"
#define Exe "RGB Tema Merkezi.exe"

[Setup]
AppId={{6F3B9C2E-4A71-4D8B-9E2F-52C1A7D0B3E4}
AppName={#Gorunen}
AppVersion={#Surum}
AppVerName={#Gorunen} {#Surum}
AppPublisher=Yusuf Yiğit
DefaultDirName={autopf}\{#Ad}
DefaultGroupName={#Gorunen}
UsePreviousGroup=no
DisableProgramGroupPage=yes
; Yonetici izni istemeden kullanicinin kendi klasorune kurar
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist
OutputBaseFilename=RGB-Tema-Merkezi-{#Surum}-kurulum
SetupIconFile=rgb_tema_merkezi.ico
UninstallDisplayIcon={app}\{#Exe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Lisans onay sayfasi yok: GPL-3.0 programi kullanmak icin kabul gerektirmez (lisansin 9. maddesi).
; Lisans metni program klasorune LICENSE.txt olarak kopyalanir.
ArchitecturesInstallIn64BitMode=x64compatible
; Guncellemede calisan pencere ve arka plan yardimcisi kapatilir (penceresiz surec de dahil)
CloseApplications=force
RestartApplications=no

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "masaustu"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Kısayollar:"
Name: "surucu"; Description: "Anakart, RAM ve fan ışıkları için PawnIO sürücüsünü kur (Windows bir kez onay ister, internetten indirilir)"; GroupDescription: "Işıklar:"

[Files]
Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "dist\{#Ad}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; eski adli kisayollar guncellemede kalmasin
Type: files; Name: "{userprograms}\{#Ad}\{#Ad}.lnk"
Type: dirifempty; Name: "{userprograms}\{#Ad}"
Type: files; Name: "{autodesktop}\{#Ad}.lnk"; Tasks: masaustu

[Icons]
Name: "{group}\{#Gorunen}"; Filename: "{app}\{#Exe}"
Name: "{autodesktop}\{#Gorunen}"; Filename: "{app}\{#Exe}"; Tasks: masaustu

[Run]
; arka plan yardimcisini (kisayollar, erteleme) hemen baslat; sessiz guncellemede de calisir
Filename: "{app}\{#Exe}"; Parameters: "--arkaplan"; Flags: nowait runasoriginaluser
Filename: "{app}\{#Exe}"; Description: "{#Gorunen}'ı şimdi aç"; Flags: nowait postinstall skipifsilent
; otomatik guncelleme pencere acikken yapildiysa pencereyi yeniden ac
Filename: "{app}\{#Exe}"; Flags: nowait runasoriginaluser; Check: PencereyiAc

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im ""{#Exe}"""; Flags: runhidden waituntilterminated; RunOnceId: "Kapat"
; Windows acilis kaydini ve zamanlanmis gorevleri temizler (ayarlar silinmez)
Filename: "{app}\{#Exe}"; Parameters: "--kaldir"; Flags: runhidden waituntilterminated; RunOnceId: "Temizlik"

[Code]
var
  DownloadPage: TDownloadWizardPage;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing), SetupMessage(msgPreparingDesc), nil);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  { Guncellemeden once programin kendi sureclerini kapat: penceresiz arka plan yardimcisi
    Restart Manager ile kapatilamiyor ve kurulum yarida kaliyordu }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/f /im "{#Exe}"', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Sleep(500);
  Result := '';
end;

function PencereyiAc: Boolean;
begin
  Result := ExpandConstant('{param:GUIAC|0}') = '1';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
begin
  { Yonetici adimi: PawnIO + OpenRGB hizmeti. Windows bir kez onay ister. }
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('surucu') then
  begin
    WizardForm.StatusLabel.Caption := 'Işık sürücüsü ve OpenRGB hizmeti kuruluyor...';
    if not ShellExec('runas', ExpandConstant('{cmd}'),
        '/c ""' + ExpandConstant('{app}\araclar\yonetici_kur.cmd') + '" "' + ExpandConstant('{tmp}\PawnIO_setup.exe') + '""',
        '', SW_HIDE, ewWaitUntilTerminated, Code) then
      Log('Yonetici adimi calistirilamadi (onay verilmedi?): ' + SysErrorMessage(Code))
    else
      Log('Yonetici adimi bitti, kod ' + IntToStr(Code));
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Code: Integer;
begin
  { Programin kurdugu OpenRGB hizmeti varsa onu da kaldir (yonetici onayi ister) }
  if CurUninstallStep = usUninstall then
    if Exec(ExpandConstant('{sys}\sc.exe'), 'query RGBTemaOpenRGB', '', SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0) then
      ShellExec('runas', ExpandConstant('{cmd}'), '/c ""' + ExpandConstant('{app}\araclar\yonetici_kaldir.cmd') + '""',
        '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpReady) and WizardIsTaskSelected('surucu') then
  begin
    DownloadPage.Clear;
    { PawnIO resmi sayfasindan indirilir; indirilemezse kurulum surucusuz devam eder }
    DownloadPage.Add('https://github.com/namazso/PawnIO.Setup/releases/latest/download/PawnIO_setup.exe', 'PawnIO_setup.exe', '');
    DownloadPage.Show;
    try
      try
        DownloadPage.Download;
      except
        Log('PawnIO indirilemedi: ' + GetExceptionMessage);
      end;
    finally
      DownloadPage.Hide;
    end;
  end;
end;
