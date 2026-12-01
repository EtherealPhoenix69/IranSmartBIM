#ifndef MyAppVersion
  #define MyAppVersion "0.9.9"
#endif
[Setup]
AppId={{F0E165E7-111A-4ED2-8A19-679D320D0FD5}
AppName=IranSmartBIM Office Professional
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\IranSmartBIM
DefaultGroupName=IranSmartBIM
PrivilegesRequired=lowest
OutputDir=installer-dist
OutputBaseFilename=IranSmartBIM-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\IranSmartBIM.exe
[Files]
Source: "dist\IranSmartBIM.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\IranSmartBIM"; Filename: "{app}\IranSmartBIM.exe"
Name: "{autodesktop}\IranSmartBIM"; Filename: "{app}\IranSmartBIM.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Run]
Filename: "{app}\IranSmartBIM.exe"; Description: "Launch IranSmartBIM"; Flags: nowait postinstall skipifsilent
