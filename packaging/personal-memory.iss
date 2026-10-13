#define AppName "个人记忆助手"
#ifndef AppVersion
  #define AppVersion "1.0.14"
#endif
#define AppExe "PersonalMemory.exe"
#define AppIcon "app-icon-" + AppVersion + ".ico"

[Setup]
AppId={{EAD20AA9-2177-4C31-A6F1-01D5F2E29B40}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Personal Memory
DefaultDirName={localappdata}\Programs\PersonalMemory
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
UsePreviousAppDir=yes
WizardStyle=modern
WizardImageFile=assets\wizard-large.bmp
WizardSmallImageFile=assets\wizard-small.bmp
SetupIconFile=assets\app.ico
UninstallDisplayIcon={app}\{#AppIcon}
OutputDir=..\dist\installer
OutputBaseFilename=PersonalMemory-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
AppMutex=Local\PersonalMemorySingleton
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "在桌面创建快捷方式"; GroupDescription: "快捷方式："; Flags: checkedonce

[Files]
Source: "..\dist\PersonalMemory\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "assets\app.ico"; DestDir: "{app}"; DestName: "{#AppIcon}"; Flags: ignoreversion
Source: "repair_shortcuts.ps1"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\{#AppIcon}"; IconIndex: 0
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\{#AppIcon}"; IconIndex: 0; Tasks: desktopicon

[Run]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File ""{app}\repair_shortcuts.ps1"" -AppDirectory ""{app}"" -IconName ""{#AppIcon}"""; Flags: runhidden waituntilterminated
Filename: "{app}\{#AppExe}"; Description: "启动个人记忆助手"; Flags: nowait postinstall skipifsilent
