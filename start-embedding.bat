@echo off
title Doptesk - embedding server (CPU)
REM ============================================================
REM  Embedding-server voor Doptesk (vergelijkbare meldingen)
REM  Draait volledig op CPU/RAM, zodat de GPU vrij blijft voor Qwen 27B.
REM ============================================================

REM --- Pad naar llama-server ---
REM set "LLAMA=llama-server"
set "LLAMA=C:\llama.cpp\llama-server.exe"

set "MODEL=C:\models\embedding\Qwen3-Embedding-0.6B-Q8_0.gguf"
set "PORT=8081"

REM Extra zekerheid: CUDA-build mag geen GPU zien
set "CUDA_VISIBLE_DEVICES=-1"

if not exist "%MODEL%" (
    echo [FOUT] Model niet gevonden: %MODEL%
    pause
    exit /b 1
)

echo Embedding-server start op http://127.0.0.1:%PORT% ...
echo (Venster open laten zolang je Doptesk gebruikt)
echo.

"%LLAMA%" ^
  -m "%MODEL%" ^
  --embedding ^
  --pooling last ^
  --host 127.0.0.1 ^
  --port %PORT% ^
  -ngl 0 ^
  --device none ^
  -c 8192 ^
  -b 8192 ^
  -ub 8192

echo.
echo Server is gestopt.
pause
