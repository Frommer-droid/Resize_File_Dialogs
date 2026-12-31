# Build — Resize_File_Dialogs

## Требования

- Windows 10/11 x64
- Python 3.12+
- Git
- PyInstaller устанавливается из requirements

## Окружение

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Сборка

```powershell
.\.venv\Scripts\python.exe -m PyInstaller .\Build_Tools\Resize_File_Dialogs.spec --noconfirm --distpath .\Build_Tools\dist --workpath .\Build_Tools\build; .\.venv\Scripts\python.exe .\Build_Tools\post_build.py
```

Результат:

```text
.\Resize_File_Dialogs\Resize_File_Dialogs.exe
.\Resize_File_Dialogs\VERSION
```

## Проверка

```powershell
Get-Content .\Resize_File_Dialogs\VERSION
Test-Path .\Resize_File_Dialogs\Resize_File_Dialogs.exe
```

## Installer

Installer собирается отдельным проектным скриптом из чистой staging-копии.
Recovery build его не создаёт.

## Ограничения

- Clean clone не содержит `settings.json`, логи, кэш и историю.
- `post_build.py` не должен включать личные данные в сборку.

