@echo off
setlocal
title Doptesk - taalmodel (GPU)
REM ============================================================
REM  Taalmodel voor Doptesk (zoeken in gewone taal, later: velden
REM  automatisch invullen en gesprek naar ticket).
REM  Draait op de GPU. Het embedding-model draait apart op de CPU,
REM  zie start-embedding.bat.
REM ============================================================

REM --- Pas aan voor je eigen pc ---
set "LLAMA=C:\llama.cpp\llama-server.exe"
set "MODEL=C:\models\llm\Qwen3.8-27B-ISTA-IQ3_S\Qwen3.8-27B-GSQ-RCO-IQ3_S-mtp.gguf"

REM Doptesk zoekt het taalmodel op deze poort (zie LLM_URL in app\zoeken.py)
set "PORT=8080"

REM Context in tokens. Doptesk stuurt korte verzoeken; 16384 is ruim genoeg
REM (ook voor een uitgeschreven telefoongesprek straks) en laat VRAM over.
set "CTX=16384"

REM KV-cache: q8_0 = half zo groot als f16, nauwelijks kwaliteitsverlies
set "KV=q8_0"

if not exist "%LLAMA%" (echo [FOUT] Niet gevonden: %LLAMA% & pause & exit /b 1)
if not exist "%MODEL%" (echo [FOUT] Niet gevonden: %MODEL% & pause & exit /b 1)

echo Taalmodel start op http://127.0.0.1:%PORT% ...
echo (Venster open laten zolang je Doptesk gebruikt)
echo.

REM Geen --mmproj: Doptesk heeft geen beeldherkenning nodig, dat scheelt VRAM.
REM Thinking hoeft hier niet uit: Doptesk zet dat per verzoek zelf uit.
"%LLAMA%" ^
  -m "%MODEL%" ^
  --host 127.0.0.1 ^
  --port %PORT% ^
  -ngl 99 ^
  -c %CTX% ^
  -np 1 ^
  -b 2048 ^
  -ub 1024 ^
  --cache-type-k %KV% ^
  --cache-type-v %KV% ^
  -fa on

echo.
echo Server is gestopt.
pause
