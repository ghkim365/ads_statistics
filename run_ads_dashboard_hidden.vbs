Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' Get current folder path
strPath = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = strPath

' Run run_ads_dashboard_hidden.bat in hidden window mode (0)
If fso.FileExists("run_ads_dashboard_hidden.bat") Then
    ' Forward the first argument (e.g. /autostart from the logon scheduled task)
    strArg = ""
    If WScript.Arguments.Count > 0 Then strArg = " " & WScript.Arguments(0)
    WshShell.Run "cmd /c """ & strPath & "\run_ads_dashboard_hidden.bat""" & strArg, 0, False
Else
    MsgBox "File not found: " & strPath & "\run_ads_dashboard_hidden.bat"
End If

Set WshShell = Nothing
Set fso = Nothing
