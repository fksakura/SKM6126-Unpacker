#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

int wmain(int argc, wchar_t** argv)
{
    if (argc < 3)
    {
        wprintf(L"usage: inject.exe <pid> <dllpath>\n");
        return 1;
    }
    DWORD pid = (DWORD)_wtoi(argv[1]);
    const wchar_t* dll = argv[2];

    HANDLE hProc = OpenProcess(PROCESS_CREATE_THREAD | PROCESS_QUERY_INFORMATION |
                               PROCESS_VM_OPERATION | PROCESS_VM_WRITE | PROCESS_VM_READ,
                               FALSE, pid);
    if (!hProc)
    {
        wprintf(L"OpenProcess failed: %lu\n", GetLastError());
        return 2;
    }

    size_t bytes = (wcslen(dll) + 1) * sizeof(wchar_t);
    LPVOID remote = VirtualAllocEx(hProc, NULL, bytes, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!remote)
    {
        wprintf(L"VirtualAllocEx failed: %lu\n", GetLastError());
        return 3;
    }
    if (!WriteProcessMemory(hProc, remote, dll, bytes, NULL))
    {
        wprintf(L"WriteProcessMemory failed: %lu\n", GetLastError());
        return 4;
    }

    HMODULE k32 = GetModuleHandleW(L"kernel32.dll");
    FARPROC loadLib = GetProcAddress(k32, "LoadLibraryW");

    HANDLE th = CreateRemoteThread(hProc, NULL, 0, (LPTHREAD_START_ROUTINE)loadLib, remote, 0, NULL);
    if (!th)
    {
        wprintf(L"CreateRemoteThread failed: %lu\n", GetLastError());
        return 5;
    }
    WaitForSingleObject(th, 20000);
    DWORD code = 0;
    GetExitCodeThread(th, &code);
    wprintf(L"LoadLibrary remote returned 0x%08lx\n", code);
    CloseHandle(th);
    CloseHandle(hProc);
    return 0;
}
