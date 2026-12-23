#ifndef AppVersion
#error AppVersion must be supplied
#endif
[Setup]
AppId={{3BB44328-E593-49B8-BC00-CE0C58DEBAA9}
AppName=Jilu
AppVersion={#AppVersion}
AppPublisher=test1122-1122
AppPublisherURL=https://github.com/test1122-1122/computeruse
DefaultDirName={localappdata}\Programs\Jilu
DefaultGroupName=Jilu
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=yes
WizardStyle=modern
UninstallDisplayIcon={app}\Jilu.exe
SetupIconFile=..\build\Jilu.ico
Compression=lzma2/fast
SolidCompression=yes
OutputDir=..\release
OutputBaseFilename=Jilu-{#AppVersion}-Windows-x64-Setup

[Files]
Source: "..\out\Jilu\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Jilu"; Filename: "{app}\Jilu.exe"
Name: "{autodesktop}\Jilu"; Filename: "{app}\Jilu.exe"

[Run]
Filename: "{app}\Jilu.exe"; Description: "Launch Jilu"; Flags: nowait postinstall skipifsilent
