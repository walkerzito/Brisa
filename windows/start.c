#define UNICODE
#include <windows.h>
#include <wchar.h>

int WINAPI wWinMain(HINSTANCE instance,HINSTANCE previous,PWSTR cmd,int show) {
    wchar_t dir[32768], path[32768], args[]=L"pythonw.exe -B windows_app.py";
    DWORD len=GetModuleFileNameW(NULL,dir,32768);
    if (!len || len>32700) return 1;
    *wcsrchr(dir,L'\\')=0;
    wcscat(dir,L"\\runtime");
    wcscpy(path,dir);
    wcscat(path,L"\\pythonw.exe");
    STARTUPINFOW si={0};
    PROCESS_INFORMATION pi={0};
    si.cb=sizeof(si);
    if(!CreateProcessW(path,args,NULL,NULL,FALSE,0,NULL,dir,&si,&pi)){
        MessageBoxW(NULL,L"Extraia a pasta inteira do ZIP antes de abrir o Brisa.",L"Brisa",MB_ICONERROR);
        return 1;
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
