Set objShell = CreateObject("WScript.Shell")
strDir = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
objShell.CurrentDirectory = strDir
objShell.Run """" & strDir & "\venv\Scripts\python.exe"" """ & strDir & "\backend\app.py""", 0, False
