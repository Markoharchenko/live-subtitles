#define AppName "Live Subtitles"
#ifndef MyAppVersion
  #define MyAppVersion "0.1.0"
#endif
#ifndef AppSourceDir
  #define AppSourceDir "..\dist\LiveSubtitles"
#endif

[Setup]
AppId={{8E6388C0-84D3-47C5-8C25-0951E8FDCB26}
AppName={#AppName}
AppVersion={#MyAppVersion}
AppPublisher=Markoharchenko
DefaultDirName={localappdata}\Programs\LiveSubtitles
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist\installer
OutputBaseFilename=LiveSubtitles-Setup
SetupLogging=yes
UninstallDisplayIcon={app}\LiveSubtitles.exe
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "{#AppSourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\LiveSubtitles.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\LiveSubtitles.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\LiveSubtitles.exe"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent
