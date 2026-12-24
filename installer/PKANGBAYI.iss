#define MyAppName "PKANGBAYI"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "PKANGBAYI"
#define MyAppExeName "PKANGBAYI.exe"

[Setup]
AppId={{8C2C3D9E-ACB6-4DA5-AF0B-72B0B6D6F8E1}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\PKANGBAYI
DefaultGroupName=PKANGBAYI
DisableProgramGroupPage=yes
OutputDir=..\dist-installer
OutputBaseFilename=PKANGBAYI-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
Uninstallable=yes

[Files]
Source: "..\dist\PKANGBAYI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "vc_redist.x64.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall

[Icons]
Name: "{autoprograms}\PKANGBAYI"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\PKANGBAYI"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Créer un raccourci sur le bureau"; GroupDescription: "Raccourcis :"

[Run]
Filename: "{tmp}\vc_redist.x64.exe"; Parameters: "/install /quiet /norestart"; StatusMsg: "Installation des composants Microsoft Visual C++..."; Flags: waituntilterminated
Filename: "{app}\{#MyAppExeName}"; Description: "Lancer PKANGBAYI"; Flags: postinstall nowait skipifsilent
