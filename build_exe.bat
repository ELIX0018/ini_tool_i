@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
set "LOG_FILE=%SCRIPT_DIR%build_log.txt"
set "BUILD_DIR=%SCRIPT_DIR%build"
set "DIST_DIR=%SCRIPT_DIR%dist"
set "PYTHON_CMD="
set "PIP_CMD="

echo ======================================== > "%LOG_FILE%"
echo 配置文件编辑器打包脚本开始执行 >> "%LOG_FILE%"
echo 开始时间: %date% %time% >> "%LOG_FILE%"
echo ======================================== >> "%LOG_FILE%"
echo. >> "%LOG_FILE%"

echo ========================================
echo 配置文件编辑器打包脚本
echo ========================================
echo.
echo [INFO] 正在检查Python环境...
echo [INFO] 检查Python环境... >> "%LOG_FILE%"

set "PYTHON_FOUND=0"

echo [INFO] 尝试查找 Python 命令...
echo [INFO] 尝试查找 Python 命令... >> "%LOG_FILE%"

for /f "tokens=*" %%i in ('where python 2^>nul') do (
    set "PYTHON_CMD=%%i"
    set "PYTHON_FOUND=1"
    echo [INFO] 找到 Python: %%i
    echo [INFO] 找到 Python: %%i >> "%LOG_FILE%"
    goto :found_python
)

if %PYTHON_FOUND%==0 (
    echo [INFO] 尝试查找 Python Launcher (py.exe)...
    echo [INFO] 尝试查找 Python Launcher (py.exe)... >> "%LOG_FILE%"
    
    for /f "tokens=*" %%i in ('where py 2^>nul') do (
        set "PYTHON_CMD=py"
        set "PYTHON_FOUND=1"
        echo [INFO] 找到 Python Launcher: %%i
        echo [INFO] 找到 Python Launcher: %%i >> "%LOG_FILE%"
        goto :found_python
    )
)

if %PYTHON_FOUND%==0 (
    echo [INFO] 检查常见的Python安装路径...
    echo [INFO] 检查常见的Python安装路径... >> "%LOG_FILE%"
    
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
        set "PYTHON_CMD=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
        set "PYTHON_FOUND=1"
        echo [INFO] 找到 Python: !PYTHON_CMD!
        echo [INFO] 找到 Python: !PYTHON_CMD! >> "%LOG_FILE%"
    ) else if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
        set "PYTHON_CMD=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
        set "PYTHON_FOUND=1"
        echo [INFO] 找到 Python: !PYTHON_CMD!
        echo [INFO] 找到 Python: !PYTHON_CMD! >> "%LOG_FILE%"
    ) else if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" (
        set "PYTHON_CMD=%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
        set "PYTHON_FOUND=1"
        echo [INFO] 找到 Python: !PYTHON_CMD!
        echo [INFO] 找到 Python: !PYTHON_CMD! >> "%LOG_FILE%"
    ) else if exist "C:\Python312\python.exe" (
        set "PYTHON_CMD=C:\Python312\python.exe"
        set "PYTHON_FOUND=1"
        echo [INFO] 找到 Python: !PYTHON_CMD!
        echo [INFO] 找到 Python: !PYTHON_CMD! >> "%LOG_FILE%"
    ) else if exist "C:\Python311\python.exe" (
        set "PYTHON_CMD=C:\Python311\python.exe"
        set "PYTHON_FOUND=1"
        echo [INFO] 找到 Python: !PYTHON_CMD!
        echo [INFO] 找到 Python: !PYTHON_CMD! >> "%LOG_FILE%"
    ) else if exist "C:\Python310\python.exe" (
        set "PYTHON_CMD=C:\Python310\python.exe"
        set "PYTHON_FOUND=1"
        echo [INFO] 找到 Python: !PYTHON_CMD!
        echo [INFO] 找到 Python: !PYTHON_CMD! >> "%LOG_FILE%"
    )
)

:found_python

if %PYTHON_FOUND%==0 (
    echo.
    echo [ERROR] ============================================================
    echo [ERROR] 未找到Python环境！
    echo [ERROR] ============================================================
    echo [ERROR] 请按以下步骤操作：
    echo [ERROR] 1. 安装 Python 3.10 或更高版本
    echo [ERROR]    下载地址: https://www.python.org/downloads/
    echo [ERROR] 2. 安装时务必勾选 "Add Python to PATH" 选项
    echo [ERROR] 3. 安装完成后重新打开命令行窗口
    echo [ERROR] ============================================================
    echo.
    echo [ERROR] 未找到Python环境！ >> "%LOG_FILE%"
    echo [ERROR] 请安装Python 3.10+ 并添加到PATH >> "%LOG_FILE%"
    pause
    exit /b 1
)

echo.
echo [INFO] 检测Python版本...
echo [INFO] 检测Python版本... >> "%LOG_FILE%"

for /f "tokens=*" %%i in ('"%PYTHON_CMD%" --version 2^>^&1') do (
    set "PYTHON_VERSION=%%i"
)
echo [INFO] Python版本: %PYTHON_VERSION%
echo [INFO] Python版本: %PYTHON_VERSION% >> "%LOG_FILE%"

echo.
echo [INFO] 检查pip...
echo [INFO] 检查pip... >> "%LOG_FILE%"

"%PYTHON_CMD%" -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip不可用，请确保Python安装完整
    echo [ERROR] pip不可用 >> "%LOG_FILE%"
    pause
    exit /b 1
)

set "PIP_CMD=%PYTHON_CMD% -m pip"

for /f "tokens=*" %%i in ('%PIP_CMD% --version 2^>^&1') do (
    set "PIP_VERSION=%%i"
)
echo [INFO] pip版本: %PIP_VERSION%
echo [INFO] pip版本: %PIP_VERSION% >> "%LOG_FILE%"

echo.
echo [INFO] 正在安装/更新必要的依赖...
echo [INFO] 安装/更新必要的依赖... >> "%LOG_FILE%"
echo.

echo [INFO] 升级pip...
echo [INFO] 升级pip... >> "%LOG_FILE%"
%PIP_CMD% install --upgrade pip >> "%LOG_FILE%" 2>>&1

echo.
echo [INFO] 安装PyInstaller...
echo [INFO] 安装PyInstaller... >> "%LOG_FILE%"
%PIP_CMD% install pyinstaller >> "%LOG_FILE%" 2>>&1
if errorlevel 1 (
    echo [ERROR] PyInstaller安装失败
    echo [ERROR] PyInstaller安装失败 >> "%LOG_FILE%"
    pause
    exit /b 1
)

echo [INFO] 安装项目依赖...
echo [INFO] 安装项目依赖... >> "%LOG_FILE%"
if exist "%SCRIPT_DIR%requirements.txt" (
    %PIP_CMD% install -r "%SCRIPT_DIR%requirements.txt" >> "%LOG_FILE%" 2>>&1
    if errorlevel 1 (
        echo [ERROR] 项目依赖安装失败
        echo [ERROR] 项目依赖安装失败 >> "%LOG_FILE%"
        pause
        exit /b 1
    )
) else (
    echo [WARNING] 未找到requirements.txt，尝试直接安装PyQt6
    echo [WARNING] 未找到requirements.txt，尝试直接安装PyQt6 >> "%LOG_FILE%"
    %PIP_CMD% install PyQt6 >> "%LOG_FILE%" 2>>&1
)

echo.
echo [INFO] 清理旧的构建文件...
echo [INFO] 清理旧的构建文件... >> "%LOG_FILE%"

if exist "%BUILD_DIR%" (
    rd /s /q "%BUILD_DIR%" >> "%LOG_FILE%" 2>>&1
)
if exist "%DIST_DIR%" (
    rd /s /q "%DIST_DIR%" >> "%LOG_FILE%" 2>>&1
)

if exist "%SCRIPT_DIR%main.spec" (
    del /f "%SCRIPT_DIR%main.spec" >> "%LOG_FILE%" 2>>&1
)

echo.
echo [INFO] 开始使用PyInstaller打包...
echo [INFO] 开始使用PyInstaller打包... >> "%LOG_FILE%"
echo [INFO] Python命令: %PYTHON_CMD%
echo [INFO] Python命令: %PYTHON_CMD% >> "%LOG_FILE%"
echo [INFO] 这可能需要几分钟，请耐心等待...
echo.

cd /d "%SCRIPT_DIR%"

"%PYTHON_CMD%" -m PyInstaller --onefile ^
    --windowed ^
    --name "配置文件编辑器" ^
    --clean ^
    --runtime-hook "%SCRIPT_DIR%runtime_hook.py" ^
    --hidden-import=PyQt6 ^
    --hidden-import=PyQt6.QtCore ^
    --hidden-import=PyQt6.QtGui ^
    --hidden-import=PyQt6.QtWidgets ^
    --collect-all PyQt6 ^
    --icon=NONE ^
    "%SCRIPT_DIR%main.py" >> "%LOG_FILE%" 2>>&1

if errorlevel 1 (
    echo.
    echo [ERROR] ============================================================
    echo [ERROR] 打包失败！
    echo [ERROR] ============================================================
    echo [ERROR] 请查看日志文件了解详细错误:
    echo [ERROR] %LOG_FILE%
    echo [ERROR] ============================================================
    echo.
    echo [ERROR] 打包失败，请查看日志了解详细错误信息 >> "%LOG_FILE%"
    pause
    exit /b 1
)

echo.
echo ========================================
echo [SUCCESS] 打包完成！
echo ========================================
echo.
echo [INFO] 可执行文件位置: %DIST_DIR%\配置文件编辑器.exe
echo [INFO] 构建目录: %BUILD_DIR%
echo [INFO] 日志文件: %LOG_FILE%
echo.
echo [INFO] 您可以:
echo [INFO] 1. 直接运行 %DIST_DIR%\配置文件编辑器.exe
echo [INFO] 2. 将该exe文件复制到任何位置使用
echo [INFO] 3. 该exe文件不依赖Python环境
echo.

echo ======================================== >> "%LOG_FILE%"
echo [SUCCESS] 打包完成！ >> "%LOG_FILE%"
echo 结束时间: %date% %time% >> "%LOG_FILE%"
echo 可执行文件位置: %DIST_DIR%\配置文件编辑器.exe >> "%LOG_FILE%"
echo ======================================== >> "%LOG_FILE%"

echo [INFO] 是否现在打开输出目录？(Y/N)
set /p OPEN_DIR=
if /i "%OPEN_DIR%"=="Y" (
    explorer "%DIST_DIR%"
)

echo.
echo [INFO] 按任意键退出...
pause >nul
