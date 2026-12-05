// stub.dll — native bootstrap injected into the activator process.
//
// It finds the CLR already loaded in the host process, takes ICLRRuntimeHost and
// calls ExecuteInDefaultAppDomain on Dumper.dll, which sits next to this DLL.
// No paths are baked in: everything is resolved from this module's own folder.

#include <windows.h>
#include <metahost.h>
#include <stdio.h>

#pragma comment(lib, "mscoree.lib")

static wchar_t g_dir[MAX_PATH];
static wchar_t g_dumper[MAX_PATH];
static wchar_t g_out[MAX_PATH];
static wchar_t g_log[MAX_PATH];

static void Join(wchar_t* dst, DWORD n, const wchar_t* dir, const wchar_t* name)
{
    _snwprintf_s(dst, n, _TRUNCATE, L"%s\\%s", dir, name);
}

static void LogResult(HRESULT hr, const char* stage)
{
    FILE* f = _wfopen(g_log, L"a");
    if (f)
    {
        fprintf(f, "%s hr=0x%08lx\n", stage, (unsigned long)hr);
        fclose(f);
    }
}

static DWORD WINAPI Work(LPVOID param)
{
    HMODULE self = (HMODULE)param;

    if (!GetModuleFileNameW(self, g_dir, MAX_PATH))
        return 1;
    wchar_t* slash = wcsrchr(g_dir, L'\\');
    if (slash) *slash = 0;

    Join(g_dumper, MAX_PATH, g_dir, L"Dumper.dll");
    Join(g_out, MAX_PATH, g_dir, L"dump_out.txt");
    Join(g_log, MAX_PATH, g_dir, L"stub_hr.txt");

    ICLRMetaHost* pHost = NULL;
    ICLRRuntimeInfo* pInfo = NULL;
    ICLRRuntimeHost* pClr = NULL;

    HRESULT hr = CLRCreateInstance(CLSID_CLRMetaHost, IID_ICLRMetaHost, (LPVOID*)&pHost);
    LogResult(hr, "CLRCreateInstance");
    if (FAILED(hr)) return 2;

    hr = pHost->GetRuntime(L"v4.0.30319", IID_ICLRRuntimeInfo, (LPVOID*)&pInfo);
    LogResult(hr, "GetRuntime");
    if (FAILED(hr)) return 3;

    hr = pInfo->GetInterface(CLSID_CLRRuntimeHost, IID_ICLRRuntimeHost, (LPVOID*)&pClr);
    LogResult(hr, "GetInterface");
    if (FAILED(hr)) return 4;

    DWORD ret = 0;
    hr = pClr->ExecuteInDefaultAppDomain(g_dumper, L"Dumper", L"Main", g_out, &ret);
    LogResult(hr, "ExecuteInDefaultAppDomain");
    return 0;
}

BOOL WINAPI DllMain(HMODULE hModule, DWORD reason, LPVOID)
{
    if (reason == DLL_PROCESS_ATTACH)
    {
        DisableThreadLibraryCalls(hModule);
        HANDLE h = CreateThread(NULL, 0, Work, hModule, 0, NULL);
        if (h) CloseHandle(h);
    }
    return TRUE;
}
