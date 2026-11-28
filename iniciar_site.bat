@echo off
REM Sobe o site de apresentacao em http://localhost:3000
REM Para parar: feche esta janela (ou Ctrl+C).
cd /d "%~dp0"
echo.
echo  Site do projeto rodando em: http://localhost:3000
echo  Para parar, feche esta janela.
echo.
start "" http://localhost:3000
python -m http.server 3000 --bind 127.0.0.1 --directory site
pause
