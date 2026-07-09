@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 正在安装打包依赖...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo 依赖安装失败，请检查 Python 和 pip 是否已正确安装。
    pause
    exit /b 1
)

echo.
echo 正在打包应用程序...
python -m PyInstaller --onefile --windowed --name "同济绩点计算器" main.py
if errorlevel 1 (
    echo 打包失败。
    pause
    exit /b 1
)

echo.
echo 正在复制到桌面...
copy /Y "dist\同济绩点计算器.exe" "%USERPROFILE%\Desktop\"
if errorlevel 1 (
    echo 复制到桌面失败。
    pause
    exit /b 1
)

echo.
echo 打包完成！桌面已生成：同济绩点计算器.exe
pause
