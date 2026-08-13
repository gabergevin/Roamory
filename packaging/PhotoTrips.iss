#define MyAppName "PhotoTrips"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "PhotoTrips"
#define MyAppExeName "PhotoTrips.exe"

[Setup]
AppId={{9A2F49C0-1107-4C06-959B-DCFE55B5B88A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\PhotoTrips
DefaultGroupName=PhotoTrips
PrivilegesRequired=lowest
OutputDir=..\dist\installer
OutputBaseFilename=PhotoTrips-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
CloseApplications=yes

[Files]
Source: "..\dist\PhotoTrips\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\PhotoTrips"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\PhotoTrips"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch PhotoTrips"; Flags: nowait postinstall skipifsilent
