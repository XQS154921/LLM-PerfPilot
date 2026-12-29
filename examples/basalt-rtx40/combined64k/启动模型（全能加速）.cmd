@echo off
setlocal
if not defined Q6_HOME set "Q6_HOME=%~dp0Tests\Q6Head"
if not exist "%Q6_HOME%\bin\basalt.exe" (
    echo Set Q6_HOME to the patched Basalt source tree containing bin\basalt.exe.
    exit /b 1
)
cd /d "%Q6_HOME%" || exit /b 1
if not defined BASALT_HOME set "BASALT_HOME=%CD%"
set "PATH=%~dp0..\runtime\nvidia\cu13\bin\x86_64;%PATH%"
set "PYTHONPATH=%CD%"
set "BASALT_Q6_TILE=1"
set "BASALT_ORIGINAL_NORM="
if /i "%~1"=="--check" goto check
echo Combined Q6_K + prefix cache + idle unload 300s ^| 1 x 65536 ^| http://127.0.0.1:18080/ ^| Ctrl+C to stop
"%CD%\bin\basalt.exe" serve --python "%BASALT_HOME%\.venv\Scripts\python.exe" --config "%~dp0config\Combined64K.json"
exit /b %errorlevel%
:check
"%CD%\bin\basalt.exe" config check "%~dp0config\Combined64K.json" --python "%BASALT_HOME%\.venv\Scripts\python.exe"
exit /b %errorlevel%
