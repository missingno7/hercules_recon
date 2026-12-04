@echo off
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars32.bat"
if errorlevel 1 exit /b %errorlevel%
"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x86\cl.exe" /nologo /O2 /Gy /MT /W3 /FoD:\Prog\hercules_recon\work\campaign_s\pk01\wt\work\cmp1-01\fixtures-modern\ /FeD:\Prog\hercules_recon\work\campaign_s\pk01\wt\work\cmp1-01\fixtures-modern\oracle_diff.exe D:\Prog\hercules_recon\work\campaign_s\pk01\wt\tests\title_oracle_differential.c D:\Prog\hercules_recon\work\campaign_s\pk01\wt\work\cmp1-01\fixtures\decimal_digits_from_unit.c D:\Prog\hercules_recon\work\campaign_s\pk01\wt\src\title\pilot.c /link /INCREMENTAL:NO
if errorlevel 1 exit /b %errorlevel%
"D:\Prog\hercules_recon\work\campaign_s\pk01\wt\work\cmp1-01\fixtures-modern\oracle_diff.exe" "D:\Prog\hercules_recon\work\campaign_s\pk01\wt\assets\pc\HERCULES\TITLE.DLL"
exit /b %errorlevel%
