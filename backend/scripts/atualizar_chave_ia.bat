@echo off
setlocal
cd /d "%~dp0"
echo ============================================================
echo  Atualizar chave de IA (Gemini/NVIDIA) - duplo clique
echo  A API precisa estar no ar em http://localhost:8000
echo ============================================================
echo.
where py >nul 2>nul
if %errorlevel%==0 (
    py atualizar_chave_ia.py
) else (
    python atualizar_chave_ia.py
)
echo.
echo ============================================================
echo  Fim. Pressione qualquer tecla para fechar esta janela.
echo ============================================================
pause >nul
endlocal
