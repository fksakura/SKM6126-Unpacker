@echo off
rem Build the SKM6126 unpacker: inject.exe, stub.dll, Dumper.dll
rem Requires Visual Studio 2022 with the C++ x86/x64 workload and .NET Framework 4.x.
setlocal enabledelayedexpansion

set "HERE=%~dp0"
set "SRC=%HERE%src"
set "BIN=%HERE%bin"
set "OBJ=%HERE%build"

if not exist "%BIN%" mkdir "%BIN%"
if not exist "%OBJ%" mkdir "%OBJ%"

set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%VSWHERE%" (
    echo [!] vswhere.exe not found. Is Visual Studio installed?
    exit /b 1
)

set "VSDIR="
for /f "usebackq tokens=*" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSDIR=%%i"

if not defined VSDIR (
    echo [!] Visual Studio with the C++ tools was not found.
    exit /b 1
)
echo [*] Visual Studio: !VSDIR!

call "!VSDIR!\VC\Auxiliary\Build\vcvars32.bat" >nul
if errorlevel 1 (
    echo [!] vcvars32.bat failed
    exit /b 1
)

echo [*] building inject.exe
cl /nologo /EHsc /O2 /MT /DUNICODE /D_UNICODE "%SRC%\inject.cpp" /Fo:"%OBJ%\\" /Fe:"%BIN%\inject.exe"
if errorlevel 1 exit /b 1

echo [*] building stub.dll
cl /nologo /EHsc /O2 /MT /LD /DUNICODE /D_UNICODE "%SRC%\stub.cpp" /Fo:"%OBJ%\\" /Fe:"%BIN%\stub.dll"
if errorlevel 1 exit /b 1

set "CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%CSC%" (
    echo [!] csc.exe not found: .NET Framework 4.x is required
    exit /b 1
)

echo [*] building Dumper.dll
"%CSC%" /nologo /target:library /optimize+ /out:"%BIN%\Dumper.dll" /r:System.Windows.Forms.dll "%SRC%\Dumper.cs"
if errorlevel 1 exit /b 1

echo [*] building Unpack.exe
"%CSC%" /nologo /target:exe /platform:x86 /optimize+ /out:"%BIN%\Unpack.exe" "%SRC%\Unpack.cs"
if errorlevel 1 exit /b 1

echo.
echo [+] done. output in "%BIN%"
dir /b "%BIN%"
endlocal
