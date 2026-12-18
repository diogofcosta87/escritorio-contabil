@echo off
setlocal
cd /d "%~dp0"
echo ============================================================
echo  Definir INTEGRACAO GLOBAL de IA (sistema/oficina) - NVIDIA
echo  A API precisa estar no ar em http://localhost:8000
echo  Modelo: selecionado automaticamente (melhor disponivel na NVIDIA)
echo ============================================================
echo.
where py >nul 2>nul
if %errorlevel%==0 (
    py set_chave_sistema.py
) else (
    python set_chave_sistema.py
)
echo.
echo ============================================================
echo  Fim. Pressione qualquer tecla para fechar.
echo ============================================================
pause >nul
endlocal
