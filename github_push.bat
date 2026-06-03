@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

echo ===================================================
echo             GITHUB OTOMATİK YÜKLEME ARACI
echo ===================================================
echo.

:: 1. Git Kurulum Kontrolü ve Yol Tanımlama
set "GIT_CMD=git"
where git >nul 2>nul
if %errorlevel% neq 0 (
    if exist "%ProgramFiles%\Git\cmd\git.exe" (
        set "GIT_CMD=%ProgramFiles%\Git\cmd\git.exe"
    ) else if exist "%ProgramFiles(x86)%\Git\cmd\git.exe" (
        set "GIT_CMD=%ProgramFiles(x86)%\Git\cmd\git.exe"
    ) else if exist "%LocalAppData%\Programs\Git\cmd\git.exe" (
        set "GIT_CMD=%LocalAppData%\Programs\Git\cmd\git.exe"
    ) else (
        echo [HATA] Bilgisayarınızda Git yüklü değil veya PATH ortam değişkenine eklenmemiş.
        echo Lütfen Git'i indirip kurun: https://git-scm.com/download/win
        echo Git kurulumu tamamlandıktan sonra bu ekranı kapatıp dosyayı yeniden çalıştırın.
        echo.
        echo İndirme sayfası açılıyor...
        start https://git-scm.com/download/win
        pause
        exit /b
    )
)

:: 2. Repository URL Belirleme
set "REPO_URL="
:: Eğer remote zaten tanımlıysa onu al
"!GIT_CMD!" remote get-url origin >nul 2>nul
if %errorlevel% equ 0 (
    for /f "tokens=*" %%i in ('"!GIT_CMD!" remote get-url origin') do set "REPO_URL=%%i"
)

if "%REPO_URL%"=="" (
    echo [BİLGİ] Henüz bir GitHub deposu (repository) bağlanmamış.
    echo Lütfen GitHub deposunun URL'sini girin (Örn: https://github.com/kullanici/depo.git):
    set /p REPO_URL="Depo URL: "
)

if "%REPO_URL%"=="" (
    echo [HATA] Depo URL'si boş bırakılamaz.
    pause
    exit /b
)

:: 3. Git Deposunu Hazırlama
if not exist .git (
    echo.
    echo [*] Git deposu başlatılıyor...
    "!GIT_CMD!" init
)

:: Remote ayarla veya güncelle
"!GIT_CMD!" remote remove origin >nul 2>nul
"!GIT_CMD!" remote add origin !REPO_URL!

:: 4. Değişiklikleri Ekleme ve Commit
echo.
echo [*] Dosyalar yüklemeye hazırlanıyor (git add)...
"!GIT_CMD!" add .

echo.
echo [*] Değişiklikler kaydediliyor (git commit)...
set /p COMMIT_MSG="Commit mesajı girin (Boş bırakırsanız 'Güncelleme' yazılacaktır): "
if "!COMMIT_MSG!"=="" set "COMMIT_MSG=Guncelleme"

"!GIT_CMD!" commit -m "!COMMIT_MSG!"

:: 5. GitHub'a Push
echo.
echo [*] Kodlar GitHub'a gönderiliyor (git push)...
"!GIT_CMD!" branch -M main
"!GIT_CMD!" push -u origin main

echo.
if %errorlevel% equ 0 (
    echo ===================================================
    echo [BAŞARILI] Kodlar başarıyla GitHub'a yüklendi!
    echo ===================================================
) else (
    echo ===================================================
    echo [HATA] Kodlar GitHub'a gönderilemedi.
    echo Olası nedenler:
    echo 1. GitHub kullanıcı adı/parola veya Token bilginiz hatalı.
    echo 2. Belirttiğiniz depo (Repository) GitHub üzerinde mevcut değil.
    echo 3. İnternet bağlantınızda bir sorun var.
    echo ===================================================
)

echo.
pause
