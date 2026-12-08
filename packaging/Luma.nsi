Unicode true
!include "MUI2.nsh"
!include "nsDialogs.nsh"
!include "LogicLib.nsh"

!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\com.luma.desktop"
!define RUN_KEY "Software\Microsoft\Windows\CurrentVersion\Run"
!define APP_FOLDER "luma-desktop-wellness"

Name "Luma ${VERSION}"
OutFile "${SETUP}"
InstallDir "$LOCALAPPDATA\Programs\${APP_FOLDER}"
InstallDirRegKey HKCU "${UNINSTALL_KEY}" "InstallLocation"
RequestExecutionLevel user

!define MUI_ICON "${ICON_FILE}"
!define MUI_UNICON "${ICON_FILE}"
!define MUI_FINISHPAGE_RUN "$INSTDIR\Luma.exe"
!define MUI_FINISHPAGE_RUN_TEXT "立即启动 Luma"

Var InstallField

Page custom DirectoryPageCreate DirectoryPageLeave
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=2052 "FileDescription" "Luma Desktop Wellness Setup"
VIAddVersionKey /LANG=2052 "ProductName" "Luma Desktop Wellness"
VIAddVersionKey /LANG=2052 "ProductVersion" "${VERSION}"
VIAddVersionKey /LANG=2052 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=2052 "LegalCopyright" "Apache-2.0"

# Silent installs pass /D explicitly, so their path is never rewritten.
# Adds the fixed folder name to $INSTDIR unless it is already there.
Function EnsureAppFolder
    ${Do}
        StrCpy $1 $INSTDIR 1 -1
        ${If} $1 == "\"
        ${OrIf} $1 == " "
            StrCpy $INSTDIR $INSTDIR -1
        ${Else}
            ${ExitDo}
        ${EndIf}
    ${Loop}
    StrCpy $2 $INSTDIR "" -22
    ${If} $2 != "\${APP_FOLDER}"
        StrCpy $INSTDIR "$INSTDIR\${APP_FOLDER}"
    ${EndIf}
FunctionEnd

Function DirectoryPageCreate
    !insertmacro MUI_HEADER_TEXT "选择安装位置" "Luma 会安装在所选目录下的 ${APP_FOLDER} 文件夹里。"

    nsDialogs::Create 1018
    Pop $0
    ${If} $0 == error
        Abort
    ${EndIf}

    ${NSD_CreateLabel} 0 0 100% 28u "请选择安装位置。安装器会自动在所选目录下创建 ${APP_FOLDER} 文件夹，下方路径就是最终安装目录。"
    Pop $0

    ${NSD_CreateText} 0 36u 100% 14u "$INSTDIR"
    Pop $InstallField

    ${NSD_CreateButton} 0 58u 60u 14u "浏览…"
    Pop $0
    ${NSD_OnClick} $0 DirectoryBrowse

    nsDialogs::Show
FunctionEnd

Function DirectoryBrowse
    nsDialogs::SelectFolderDialog "选择安装位置" "$LOCALAPPDATA\Programs"
    Pop $0
    ${If} $0 == error
        Return
    ${EndIf}
    StrCpy $INSTDIR "$0"
    Call EnsureAppFolder
    ${NSD_SetText} $InstallField "$INSTDIR"
FunctionEnd

Function DirectoryPageLeave
    ${NSD_GetText} $InstallField $INSTDIR
    ${If} $INSTDIR == ""
        MessageBox MB_ICONEXCLAMATION|MB_OK "请选择安装位置。"
        Abort
    ${EndIf}
    # An existing install keeps its own folder; a fresh choice gets the fixed one.
    ReadRegStr $3 HKCU "${UNINSTALL_KEY}" "InstallLocation"
    ${If} $3 == ""
    ${OrIf} $INSTDIR != $3
        Call EnsureAppFolder
    ${EndIf}
    ${If} ${FileExists} "$INSTDIR\Luma.exe"
    ${AndIf} ${FileExists} "$INSTDIR\Uninstall.exe"
        MessageBox MB_OK|MB_ICONINFORMATION "将把已安装的 Luma 更新到这个位置：$\r$\n$INSTDIR"
    ${EndIf}
FunctionEnd

Section
    SetOutPath "$INSTDIR"
    File /r "${PAYLOAD}\*"
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    CreateShortcut "$SMPROGRAMS\Luma.lnk" "$INSTDIR\Luma.exe"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "Luma"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${VERSION}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\Luma.exe"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "Luma"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
    ReadRegStr $0 HKCU "${RUN_KEY}" "Luma"
    StrCmp $0 '$\"$INSTDIR\Luma.exe$\"' 0 +2
        DeleteRegValue HKCU "${RUN_KEY}" "Luma"
    DeleteRegKey HKCU "${UNINSTALL_KEY}"
    Delete "$SMPROGRAMS\Luma.lnk"
    RMDir /r "$INSTDIR\_internal"
    RMDir /r "$INSTDIR\licenses"
    Delete "$INSTDIR\Luma.exe"
    Delete "$INSTDIR\LICENSE"
    Delete "$INSTDIR\THIRD_PARTY_NOTICES.md"
    Delete "$INSTDIR\INSTALL.md"
    Delete "$INSTDIR\CHANGELOG.md"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
SectionEnd
