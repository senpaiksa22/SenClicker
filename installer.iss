; =============================================================================
; SenClicker — Inno Setup 6 Dark Mode Installer Script (11 Languages)
; Matches the exact Kairos / ClipTap modern dark Windows 11 installer standard.
; =============================================================================

#ifndef AppVersion
  #define AppVersion "1.1.0"
#endif

#define AppName "SenClicker"
#define AppPublisher "senpaiksa22"
#define AppURL "https://github.com/senpaiksa22/SenClicker"
#define AppExeName "SenClicker.exe"

[Setup]
AppId={{8E74D9B2-3F61-4C58-B9A1-5E8C3A7F2D10}
AppMutex=Local\SenClicker_SingleInstance_Mutex
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases
DefaultDirName={localappdata}\{#AppName}
DefaultGroupName={#AppName}
DisableDirPage=no
DisableWelcomePage=no
DisableProgramGroupPage=yes
AllowNoIcons=yes
PrivilegesRequired=lowest
MinVersion=10.0
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=installer_output
OutputBaseFilename=SenClicker-{#AppVersion}-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName={#AppName}
Compression=lzma2/ultra64
SolidCompression=yes

; Native Inno Setup 6.6+ Dark Mode Wizard + Branded Catppuccin Mocha Banners
WizardStyle=modern dark
WizardImageFile=installer\banner.bmp
WizardSmallImageFile=installer\small.bmp
WizardImageStretch=yes

; Show language selector dialog on launch
ShowLanguageDialog=yes

[Languages]
Name: "english";    MessagesFile: "compiler:Default.isl"
Name: "arabic";     MessagesFile: "compiler:Languages\Arabic.isl"
Name: "spanish";    MessagesFile: "compiler:Languages\Spanish.isl"
Name: "french";     MessagesFile: "compiler:Languages\French.isl"
Name: "german";     MessagesFile: "compiler:Languages\German.isl"
Name: "turkish";    MessagesFile: "compiler:Languages\Turkish.isl"
Name: "russian";    MessagesFile: "compiler:Languages\Russian.isl"
Name: "portuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "italian";    MessagesFile: "compiler:Languages\Italian.isl"
Name: "japanese";   MessagesFile: "compiler:Languages\Japanese.isl"
Name: "korean";     MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\SenClicker\*"; DestDir: "{app}"; Excludes: "config.json,macro.json,settings.json,*.log,*.bak,__pycache__\*"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
