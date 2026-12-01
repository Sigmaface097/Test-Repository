@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."

echo === Проверка Python ===
where python >nul 2>nul
if errorlevel 1 (
  echo Python не найден.
  echo Поставь его с https://python.org ^(при установке отметь "Add python.exe to PATH"^).
  pause
  exit /b 1
)
python --version

echo.
echo === Установка зависимостей ===
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo Не удалось поставить зависимости. Попробуй вручную:
  echo   python -m pip install --break-system-packages -r requirements.txt
  pause
  exit /b 1
)

echo.
echo === Проверка окружения ===
python tools\bp_assets.py doctor

echo.
echo === Самопроверка тулчейна ^(на синтетических файлах^) ===
python tests\test_bp_assets.py

echo.
echo Готово. Дальше:
echo   python tools\bp_assets.py scan "путь\к\папке\игры\*_Data"
pause
