// stub.dll — native bootstrap injected into the activator process.
//
// Hosts the CLR through ICLRMetaHost / ICLRRuntimeHost and calls
// ExecuteInDefaultAppDomain on Dumper.dll, which sits next to this DLL.
//
// Deliberately needs no .NET Framework SDK: the interfaces are declared here
// and mscoree.dll is loaded at runtime, so a plain Visual Studio C++ install
// is enough to build it.

#include <windows.h>
#include <stdio.h>
#include <stdarg.h>

// ---------------------------------------------------------------- GUIDs ----
// {9280188D-0E8E-4867-B30C-7FA83884E8DE}
static const GUID kCLSID_CLRMetaHost =
    {0x9280188d, 0x0e8e, 0x4867, {0xb3, 0x0c, 0x7f, 0xa8, 0x38, 0x84, 0xe8, 0xde}};
// {D332DB9E-B9B3-4125-8207-A14884F53216}
static const GUID kIID_ICLRMetaHost =
    {0xd332db9e, 0xb9b3, 0x4125, {0x82, 0x07, 0xa1, 0x48, 0x84, 0xf5, 0x32, 0x16}};
// {BD39D1D2-BA2F-486A-89B0-B4B0CB466891}
static const GUID kIID_ICLRRuntimeInfo =
    {0xbd39d1d2, 0xba2f, 0x486a, {0x89, 0xb0, 0xb4, 0xb0, 0xcb, 0x46, 0x68, 0x91}};
// {90F1A06C-7712-4762-86B5-7A5EBA6BDB02}
static const GUID kIID_ICLRRuntimeHost =
    {0x90f1a06c, 0x7712, 0x4762, {0x86, 0xb5, 0x7a, 0x5e, 0xba, 0x6b, 0xdb, 0x02}};
// {90F1A06E-7712-4762-86B5-7A5EBA6BDB02}
static const GUID kCLSID_CLRRuntimeHost =
    {0x90f1a06e, 0x7712, 0x4762, {0x86, 0xb5, 0x7a, 0x5e, 0xba, 0x6b, 0xdb, 0x02}};

typedef HRESULT (STDAPICALLTYPE *PFN_CLRCreateInstance)(REFCLSID, REFIID, LPVOID*);

// vtable slots (IUnknown occupies 0..2 on every interface below)
enum {
    kMetaGetRuntime      = 3,   // ICLRMetaHost::GetRuntime
    kInfoGetInterface    = 9,   // ICLRRuntimeInfo::GetInterface
    kHostExecuteInDomain = 11,  // ICLRRuntimeHost::ExecuteInDefaultAppDomain
};

typedef HRESULT (STDMETHODCALLTYPE *FnGetRuntime)(void*, LPCWSTR, REFIID, LPVOID*);
typedef HRESULT (STDMETHODCALLTYPE *FnGetInterface)(void*, REFCLSID, REFIID, LPVOID*);
typedef HRESULT (STDMETHODCALLTYPE *FnExecuteInDefaultAppDomain)(
    void*, LPCWSTR, LPCWSTR, LPCWSTR, LPCWSTR, DWORD*);
typedef ULONG (STDMETHODCALLTYPE *FnRelease)(void*);

// ------------------------------------------------------------- helpers ----
static wchar_t g_dir[MAX_PATH];
static wchar_t g_dumper[MAX_PATH];
static wchar_t g_out[MAX_PATH];
static wchar_t g_log[MAX_PATH];

static void Join(wchar_t* dst, size_t n, const wchar_t* dir, const wchar_t* name)
{
    _snwprintf_s(dst, n, _TRUNCATE, L"%s\\%s", dir, name);
}

static void Log(const char* fmt, ...)
{
    FILE* f = NULL;
    if (_wfopen_s(&f, g_log, L"a") != 0 || !f) return;
    va_list ap;
    va_start(ap, fmt);
    vfprintf(f, fmt, ap);
    va_end(ap);
    fclose(f);
}

static void LogHr(const char* stage, HRESULT hr)
{
    Log("%s hr=0x%08lx\n", stage, (unsigned long)hr);
}

// ---------------------------------------------------------------- work ----
static DWORD WINAPI Work(LPVOID param)
{
    HMODULE self = (HMODULE)param;

    if (!GetModuleFileNameW(self, g_dir, MAX_PATH)) return 1;
    wchar_t* slash = wcsrchr(g_dir, L'\\');
    if (slash) *slash = 0;

    Join(g_dumper, MAX_PATH, g_dir, L"Dumper.dll");
    Join(g_out, MAX_PATH, g_dir, L"dump_out.txt");
    Join(g_log, MAX_PATH, g_dir, L"stub_hr.txt");

    Log("stub start, dumper=%ls\n", g_dumper);

    HMODULE mscoree = LoadLibraryW(L"mscoree.dll");
    if (!mscoree) { LogHr("LoadLibrary(mscoree)", HRESULT_FROM_WIN32(GetLastError())); return 2; }

    PFN_CLRCreateInstance create =
        (PFN_CLRCreateInstance)GetProcAddress(mscoree, "CLRCreateInstance");
    if (!create) { Log("no CLRCreateInstance export\n"); return 3; }

    void* meta = NULL;
    HRESULT hr = create(kCLSID_CLRMetaHost, kIID_ICLRMetaHost, &meta);
    LogHr("CLRCreateInstance", hr);
    if (FAILED(hr) || !meta) return 4;

    void* info = NULL;
    FnGetRuntime getRuntime = (FnGetRuntime)(*(void***)meta)[kMetaGetRuntime];
    hr = getRuntime(meta, L"v4.0.30319", kIID_ICLRRuntimeInfo, &info);
    LogHr("GetRuntime", hr);
    if (FAILED(hr) || !info) return 5;

    void* host = NULL;
    FnGetInterface getInterface = (FnGetInterface)(*(void***)info)[kInfoGetInterface];
    hr = getInterface(info, kCLSID_CLRRuntimeHost, kIID_ICLRRuntimeHost, &host);
    LogHr("GetInterface", hr);
    if (FAILED(hr) || !host) return 6;

    DWORD ret = 0;
    FnExecuteInDefaultAppDomain exec =
        (FnExecuteInDefaultAppDomain)(*(void***)host)[kHostExecuteInDomain];
    hr = exec(host, g_dumper, L"Dumper", L"Main", g_out, &ret);
    LogHr("ExecuteInDefaultAppDomain", hr);

    ((FnRelease)(*(void***)host)[2])(host);
    ((FnRelease)(*(void***)info)[2])(info);
    ((FnRelease)(*(void***)meta)[2])(meta);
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
