Set objShell = CreateObject("Wscript.Shell")
projectPath = "C:\Users\bhupe\OneDrive\Desktop\online seating management\online seating management"
command = "cmd /c cd /d """ & projectPath & """ && if exist ""backend\.venv\Scripts\pythonw.exe"" (""backend\.venv\Scripts\pythonw.exe"" ""desktop_app_entry.pyw"") else (pyw -3 ""desktop_app_entry.pyw"")"
objShell.Run command, 0, False
