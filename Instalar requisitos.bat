@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Verificar e instalar requisitos - Agente de comprovantes
echo.
echo ============================================================
echo   Agente de comprovantes - verificar e instalar requisitos
echo ============================================================
echo.

rem ---------------------------------------------------------------- 1. Python 3.11+
echo [1/6] Python 3.11 ou mais novo...
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
if not errorlevel 1 goto python_ok
echo      Nao encontrei o Python 3.11+ (ou a versao instalada e antiga).
where winget >nul 2>nul
if errorlevel 1 goto python_manual
choice /c SN /m "      Instalar o Python 3.12 agora pelo winget"
if errorlevel 2 goto python_manual
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
echo.
echo      Python instalado. FECHE esta janela e rode o script de novo
echo      (o Windows so reconhece o Python numa janela nova).
goto fim
:python_manual
echo      Instale pelo site https://www.python.org/downloads/
echo      e marque "Add python.exe to PATH" na primeira tela da instalacao.
goto fim
:python_ok
for /f "delims=" %%v in ('python -c "import platform; print(platform.python_version())"') do echo      OK - Python %%v
echo.

rem ---------------------------------------------------------------- 2. Git (opcional)
echo [2/6] Git (opcional, para baixar e subir o repositorio)...
where git >nul 2>nul
if errorlevel 1 (
    echo      Git nao encontrado. Para instalar: winget install -e --id Git.Git
) else (
    for /f "delims=" %%v in ('git --version') do echo      OK - %%v
)
echo.

rem ---------------------------------------------------------------- 3. versao minima do Streamlit
echo [3/6] Conferindo o requirements.txt...
if not exist requirements.txt (
    echo      requirements.txt nao encontrado. Rode este script dentro da pasta do projeto.
    goto fim
)
powershell -NoProfile -Command "if (Select-String -Path requirements.txt -Pattern '^streamlit>=1\.([0-3][0-9]|4[0-7])\s*$' -Quiet) { (Get-Content requirements.txt) -replace '^streamlit>=.*$','streamlit>=1.48' | Set-Content requirements.txt -Encoding ascii; Write-Host '      Ajustado: streamlit>=1.48 (o chat precisa dessa versao)' } else { Write-Host '      OK' }"
echo.

rem ---------------------------------------------------------------- 4. bibliotecas
echo [4/6] Instalando as bibliotecas (pandas, openpyxl, streamlit, pytest)...
python -m pip install --upgrade pip -q
python -m pip install -r requirements.txt -q
if errorlevel 1 (
    echo      Erro ao instalar as bibliotecas. Veja a mensagem acima.
    goto fim
)
python -c "import importlib.metadata as m; [print(f'      OK - {p} {m.version(p)}') for p in ('pandas','openpyxl','streamlit','pytest')]"
python -c "import streamlit as s, sys; v=tuple(int(x) for x in s.__version__.split('.')[:2]); sys.exit(0 if v >= (1, 48) else 1)"
if errorlevel 1 (
    echo      O Streamlit instalado e anterior a 1.48. Rode: python -m pip install -U "streamlit>=1.48"
    goto fim
)
echo.

rem ---------------------------------------------------------------- 5. base do case
echo [5/6] Base do case em data\base_candidato...
if exist "data\base_candidato\centros_de_custo.xlsx" (
    echo      OK - base encontrada
) else (
    echo      Base nao encontrada. Descompacte base_candidato.zip dentro de data\
    echo      ou envie o .zip na primeira tela do chat.
    echo      Os testes precisam da base, entao vou parar aqui.
    goto fim
)
echo.

rem ---------------------------------------------------------------- 6. testes
echo [6/6] Rodando os testes automatizados...
python -m pytest -q -p no:cacheprovider
if errorlevel 1 (
    echo      Algum teste falhou. Veja a mensagem acima.
    goto fim
)
echo.
echo ============================================================
echo   Tudo pronto! Para abrir o chat: dois cliques em "Abrir agente.bat"
echo ============================================================

:fim
echo.
pause
