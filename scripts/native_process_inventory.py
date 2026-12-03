"""Win32 process snapshot for the installed-app E2E gate.

Avoid starting PowerShell/WMI to enumerate every process on a hosted runner.
Preserve executable-path filtering and parent/PID evidence. Never turn a
failed query into an empty successful result. No production app dependency.
"""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path

TH32CS_SNAPPROCESS=0x00000002
PROCESS_QUERY_LIMITED_INFORMATION=0x1000
ERROR_NO_MORE_FILES=18
ERROR_INVALID_PARAMETER=87
INVALID_HANDLE_VALUE=ctypes.c_void_p(-1).value

class PROCESSENTRY32W(ctypes.Structure):
    _fields_=[
        ('dwSize',wintypes.DWORD),
        ('cntUsage',wintypes.DWORD),
        ('th32ProcessID',wintypes.DWORD),
        ('th32DefaultHeapID',ctypes.c_size_t),
        ('th32ModuleID',wintypes.DWORD),
        ('cntThreads',wintypes.DWORD),
        ('th32ParentProcessID',wintypes.DWORD),
        ('pcPriClassBase',wintypes.LONG),
        ('dwFlags',wintypes.DWORD),
        ('szExeFile',wintypes.WCHAR*260),
    ]

def installed_processes(directory,names):
    if os.name!='nt':
        raise RuntimeError('Win32 process inventory requires Windows')
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateToolhelp32Snapshot.argtypes=[wintypes.DWORD,wintypes.DWORD]
    k.CreateToolhelp32Snapshot.restype=wintypes.HANDLE
    for f in (k.Process32FirstW,k.Process32NextW):
        f.argtypes=[wintypes.HANDLE,ctypes.POINTER(PROCESSENTRY32W)]
        f.restype=wintypes.BOOL
    k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    k.OpenProcess.restype=wintypes.HANDLE
    k.QueryFullProcessImageNameW.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
    k.QueryFullProcessImageNameW.restype=wintypes.BOOL
    k.CloseHandle.argtypes=[wintypes.HANDLE]
    k.CloseHandle.restype=wintypes.BOOL
    wanted={name.casefold() for name in names}
    root=os.path.normcase(os.path.normpath(str(Path(directory).resolve())))
    prefix=root.rstrip(os.sep)+os.sep
    snapshot=k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS,0)
    if snapshot in (None,INVALID_HANDLE_VALUE):
        raise ctypes.WinError(ctypes.get_last_error())
    rows=[]
    try:
        entry=PROCESSENTRY32W()
        entry.dwSize=ctypes.sizeof(entry)
        ok=k.Process32FirstW(snapshot,ctypes.byref(entry))
        # A failed first call is not a successful empty inventory.
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())
        while ok:
            name=entry.szExeFile.casefold()
            if name in wanted:
                pid=entry.th32ProcessID
                h=k.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,False,pid)
                if not h:
                    # A process can exit between enumeration and OpenProcess.
                    # ERROR_INVALID_PARAMETER for this nonzero PID means gone;
                    # access-denied and other errors must fail the acceptance.
                    err=ctypes.get_last_error()
                    if err!=ERROR_INVALID_PARAMETER or pid==0:
                        raise ctypes.WinError(err)
                else:
                    try:
                        path=ctypes.create_unicode_buffer(32768)
                        size=wintypes.DWORD(len(path))
                        if not k.QueryFullProcessImageNameW(h,0,path,ctypes.byref(size)):
                            raise ctypes.WinError(ctypes.get_last_error())
                        full=path.value
                        if os.path.normcase(os.path.normpath(full)).startswith(prefix):
                            rows.append(dict(ProcessId=pid,ParentProcessId=entry.th32ParentProcessID,
                                             ExecutablePath=full,Name=name))
                    finally:
                        k.CloseHandle(h)
            ok=k.Process32NextW(snapshot,ctypes.byref(entry))
        err=ctypes.get_last_error()
        if err!=ERROR_NO_MORE_FILES:
            raise ctypes.WinError(err)
        return rows
    finally:
        k.CloseHandle(snapshot)
