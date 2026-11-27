"""Bound untrusted PDF/OCR subprocess memory and terminate child processes."""
import os

_job=None


def constrain():
    global _job
    if os.name!='nt':
        import resource
        resource.setrlimit(resource.RLIMIT_AS,(1536*1024*1024,1536*1024*1024))
        return True
    import ctypes as c
    from ctypes import wintypes as w
    class Basic(c.Structure):
        _fields_=[('process_time',c.c_longlong),('job_time',c.c_longlong),('flags',w.DWORD),('min_ws',c.c_size_t),('max_ws',c.c_size_t),('active',w.DWORD),('affinity',c.c_size_t),('priority',w.DWORD),('scheduling',w.DWORD)]
    class IO(c.Structure):
        _fields_=[(name,c.c_ulonglong) for name in ('read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes')]
    class Limits(c.Structure):
        _fields_=[('basic',Basic),('io',IO),('process_memory',c.c_size_t),('job_memory',c.c_size_t),('peak_process',c.c_size_t),('peak_job',c.c_size_t)]
    kernel=c.WinDLL('kernel32',use_last_error=True)
    kernel.CreateJobObjectW.restype=w.HANDLE
    kernel.GetCurrentProcess.restype=w.HANDLE
    kernel.SetInformationJobObject.argtypes=[w.HANDLE,c.c_int,c.c_void_p,w.DWORD]
    kernel.AssignProcessToJobObject.argtypes=[w.HANDLE,w.HANDLE]
    _job=kernel.CreateJobObjectW(None,None)
    limits=Limits(); limits.basic.flags=0x100|0x200|0x2000
    limits.process_memory=1536*1024*1024; limits.job_memory=2048*1024*1024
    if not kernel.SetInformationJobObject(_job,9,c.byref(limits),c.sizeof(limits)):
        return False
    return bool(kernel.AssignProcessToJobObject(_job,kernel.GetCurrentProcess()))
