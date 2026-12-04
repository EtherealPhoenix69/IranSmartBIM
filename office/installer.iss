#ifndef MyAppVersion
  #define MyAppVersion "0.9.9"
#endif
[Setup]
AppId={{F0E165E7-111A-4ED2-8A19-679D320D0FD5}
AppName=Project BIM Management System
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\Project BIM Management System
DefaultGroupName=Project BIM Management System
PrivilegesRequired=lowest
OutputDir=installer-dist
OutputBaseFilename=ProjectBIMManagementSystem-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\ProjectBIMManagementSystem.exe
[Files]
Source: "dist\ProjectBIMManagementSystem.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\Project BIM Management System"; Filename: "{app}\ProjectBIMManagementSystem.exe"
Name: "{autodesktop}\Project BIM Management System"; Filename: "{app}\ProjectBIMManagementSystem.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Run]
Filename: "{app}\ProjectBIMManagementSystem.exe"; Description: "Launch Project BIM Management System"; Flags: nowait postinstall skipifsilent
