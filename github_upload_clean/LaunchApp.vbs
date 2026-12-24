Set WshShell = CreateObject("WScript.Shell")
WshShell.Run "taskkill /F /IM python.exe /T", 0, True
WshShell.Run "cmd /c cd /d C:\Users\myluc\code && ""C:\Users\myluc\AppData\Local\Programs\Python\Python313\python.exe"" appl.py", 0, False
