Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' Get current folder path
strPath = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = strPath

' Run run_ads_dashboard_hidden.bat in hidden window mode (0)
If fso.FileExists("run_ads_dashboard_hidden.bat") Then
    WshShell.Run "cmd /c """ & strPath & "\run_ads_dashboard_hidden.bat""", 0, False
Else
    MsgBox "File not found: " & strPath & "\run_ads_dashboard_hidden.bat"
End If

Set WshShell = Nothing
Set fso = Nothing
