@echo off
setlocal
title U1 Dungeon Mapper
cd /d "%~dp0"

rem Find a Python interpreter (py launcher, then python, then python3).
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY ( where python >nul 2>nul && set "PY=python" )
if not defined PY ( where python3 >nul 2>nul && set "PY=python3" )

if not defined PY (
  echo.
  echo   Could not find Python on this PC.
  echo   Install it from https://www.python.org/downloads/  ^(tick "Add to PATH"^)
  echo   then double-click this file again.
  echo.
  pause
  exit /b 1
)

"%PY%" "%~dp0u1_mapper_server.py"

rem If the server ever stops or errors, keep the window open so you can read it.
echo.
pause
