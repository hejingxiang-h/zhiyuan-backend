@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

REM ========================================
REM 智愿App后端服务启动脚本
REM 双击此文件即可启动服务器
REM ========================================

echo ========================================
echo 智愿App后端服务启动程序
echo ========================================
echo.

REM 设置后端目录
set BACKEND_DIR=%~dp0
cd /d "%BACKEND_DIR%"

REM 设置Python路径（使用WorkBuddy管理的Python）
set PYTHON_EXE=C:\Users\小ran\.workbuddy\binaries\python\versions\3.13.12\python.exe

REM 检查Python是否存在
if not exist "%PYTHON_EXE%" (
    echo [错误] 未找到Python: %PYTHON_EXE%
    echo 请确认WorkBuddy已正确安装
    pause
    exit /b 1
)

echo [1/4] 正在检查虚拟环境...

REM 设置虚拟环境路径
set VENV_DIR=%BACKEND_DIR%venv

if not exist "%VENV_DIR%\" (
    echo 创建虚拟环境...
    "%PYTHON_EXE%" -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败
        pause
        exit /b 1
    )
    echo 虚拟环境创建成功
) else (
    echo 虚拟环境已存在
)

REM 激活虚拟环境
set VENV_PYTHON=%VENV_DIR%\Scripts\python.exe
set VENV_PIP=%VENV_DIR%\Scripts\pip.exe

echo.
echo [2/4] 正在安装/更新依赖...

REM 升级pip
"%VENV_PIP%" install --upgrade pip >nul 2>&1

REM 安装依赖
"%VENV_PIP%" install -r requirements.txt
if errorlevel 1 (
    echo [警告] 部分依赖安装失败，尝试继续...
)

echo.
echo [3/4] 正在检查端口占用...

REM 检查8000端口是否被占用
netstat -ano | findstr ":8000" >nul 2>&1
if %errorlevel% equ 0 (
    echo [警告] 端口8000已被占用
    echo 尝试关闭占用进程...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000"') do (
        taskkill /f /pid %%a >nul 2>&1
    )
    timeout /t 2 >nul
)

echo.
echo [4/4] 启动后端服务器...
echo ========================================
echo 服务器地址: http://localhost:8000
echo API文档: http://localhost:8000/docs
echo 健康检查: http://localhost:8000/health
echo ========================================
echo.
echo [提示] 关闭此窗口即可停止服务器
echo [提示] 请勿关闭此窗口，保持运行状态
echo ========================================
echo.

REM 启动FastAPI服务器
"%VENV_PYTHON%" -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

REM 如果服务器停止，保持窗口打开
echo.
echo 服务器已停止
pause
