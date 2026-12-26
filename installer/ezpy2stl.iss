; Inno Setup script for the Windows installer.
; Built by build_windows.ps1 (passes /DAppVersion=x.y.z) after PyInstaller has
; produced dist\EZPy2STL\.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6B0E3C1E-5F0B-4C34-9E7B-7A0B2A5D4E11}
AppName=EZPy2STL
AppVersion={#AppVersion}
AppPublisher=Eli Nussbaum
DefaultDirName={autopf}\EZPy2STL
DefaultGroupName=EZPy2STL
UninstallDisplayIcon={app}\EZPy2STL.exe
SetupIconFile=..\resources\AppIcon.ico
OutputDir=..\dist
OutputBaseFilename=EZPy2STL-{#AppVersion}-windows-setup
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Installs for the current user by default (no admin prompt); the user can
; choose "all users" in the dialog.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
WizardStyle=modern
LicenseFile=..\LICENSE

[Files]
Source: "..\dist\EZPy2STL\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\EZPy2STL"; Filename: "{app}\EZPy2STL.exe"
Name: "{autodesktop}\EZPy2STL"; Filename: "{app}\EZPy2STL.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Run]
Filename: "{app}\EZPy2STL.exe"; Description: "Launch EZPy2STL"; Flags: nowait postinstall skipifsilent
