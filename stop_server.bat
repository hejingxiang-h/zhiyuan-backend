@echo off
chcp 65001 >nul
setlocal

REM ========================================
REM 停止智愿App后端服务
REM ========================================

echo 正在停止后端服务...

REM 查找占用8000端口的进程
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" 2^>nul') do (
    echo 停止进程 PID: %%a
    taskkill /f /pid %%a >nul 2>&1
)

REM  also try to kill uvicorn processes
taskkill /f /im uvicorn.exe >nul 2>&1
taskkill /f /im python.exe /fi "WINDOWTITLE eq uvicorn*" >nul 2>&1

echo 后端服务已停止
pause
