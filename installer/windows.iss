[Setup]
AppId={{BA76CBB0-A929-48F8-B78C-310CB47BFDAA}
AppName=OES Toolbox
AppVersion={#AppVersion}
AppPublisher=OES Toolbox contributors
AppPublisherURL=https://github.com/Morichill/OES-toolbox-ARM
AppSupportURL=https://github.com/Morichill/OES-toolbox-ARM/issues
AppUpdatesURL=https://github.com/Morichill/OES-toolbox-ARM/releases/latest
UninstallDisplayIcon={app}\icon.ico
DefaultDirName={localappdata}\Programs\OES Toolbox
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
MinVersion=10.0.22000
ArchitecturesAllowed={#InnoArch}
ArchitecturesInstallIn64BitMode={#InnoArch}
LicenseFile={#Payload}\LICENSE
SetupIconFile=..\icon.ico
WizardStyle=modern
Compression=lzma2/fast
SolidCompression=yes
OutputBaseFilename=OES-Toolbox-Windows-{#Architecture}-Setup
VersionInfoVersion={#AppVersion}.0
VersionInfoDescription=OES Toolbox Setup for Windows 11 {#Architecture}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "chinesesimplified"; MessagesFile: "{#Languages}\ChineseSimplified.isl"
Name: "chinesetraditional"; MessagesFile: "{#Languages}\ChineseTraditional.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[CustomMessages]
english.ToolboxHelp=OES Toolbox Help
russian.ToolboxHelp=Справка OES Toolbox
german.ToolboxHelp=OES Toolbox Hilfe
french.ToolboxHelp=Aide OES Toolbox
japanese.ToolboxHelp=OES Toolbox ヘルプ
chinesesimplified.ToolboxHelp=OES Toolbox 帮助
chinesetraditional.ToolboxHelp=OES Toolbox 說明

[Files]
Source: "{#Payload}\runtime\*"; DestDir: "{app}\runtime"; Excludes: "\Lib\site-packages\Scripts\*,\Lib\site-packages\bin\*"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#Payload}\OES-toolbox.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\icon.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\OES Toolbox"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\OES-toolbox.py"""; WorkingDir: "{app}"; IconFilename: "{app}\icon.ico"
Name: "{userprograms}\{cm:ToolboxHelp}"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\OES-toolbox.py"" --show-help"; WorkingDir: "{app}"; IconFilename: "{app}\icon.ico"
Name: "{userdesktop}\OES Toolbox"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\OES-toolbox.py"""; WorkingDir: "{app}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\OES-toolbox.py"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,OES Toolbox}"; Flags: postinstall nowait skipifsilent
