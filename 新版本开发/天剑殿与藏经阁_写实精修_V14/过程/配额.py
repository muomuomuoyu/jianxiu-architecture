"""对单次 Blender 子进程单独限制提交内存，绝不改变系统页文件或别的进程。"""
import ctypes as c
from ctypes import wintypes as w
class Limits(c.Structure):
    _fields_=[('UserTime',c.c_longlong),('JobTime',c.c_longlong),('Flags',w.DWORD),('WorkingSet',c.c_size_t*2),
              ('Active',w.DWORD),('Affinity',c.c_size_t),('Priority',w.DWORD),('Scheduling',w.DWORD),
              ('Io',c.c_ulonglong*6),('ProcessMemoryLimit',c.c_size_t),('JobMemoryLimit',c.c_size_t),('Peaks',c.c_size_t*2)]
assert c.sizeof(Limits)==144 and Limits.ProcessMemoryLimit.offset==112
dll=c.WinDLL('kernel32',use_last_error=True)
dll.CreateJobObjectW.argtypes=[w.LPVOID,w.LPCWSTR]
dll.CreateJobObjectW.restype=w.HANDLE
dll.SetInformationJobObject.argtypes=[w.HANDLE,c.c_int,w.LPVOID,w.DWORD]
dll.AssignProcessToJobObject.argtypes=[w.HANDLE,w.HANDLE]
dll.CloseHandle.argtypes=[w.HANDLE]
def limit(proc,amount):
    h=dll.CreateJobObjectW(None,None)
    if not h: raise c.WinError(c.get_last_error())
    limits=Limits()
    limits.Flags=0x100|0x2000
    limits.ProcessMemoryLimit=int(amount*2**30)
    if not dll.SetInformationJobObject(h,9,c.byref(limits),c.sizeof(limits)) or not dll.AssignProcessToJobObject(h,int(proc._handle)):
        err=c.get_last_error()
        dll.CloseHandle(h)
        raise c.WinError(err)
    print('Private commit ceiling',round(amount,2),'GiB',flush=True)
    return h
def close(h):
    if h:dll.CloseHandle(h)
