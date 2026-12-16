"""Local render budgets and workstation observations."""

import ctypes
import os
from pathlib import Path
import shutil
import subprocess
import threading


def memory_status():
    if os.name == "nt":
        class Status(ctypes.Structure):
            _fields_ = [("length",ctypes.c_ulong),("load",ctypes.c_ulong),
                ("total_phys",ctypes.c_ulonglong),("avail_phys",ctypes.c_ulonglong),
                ("total_page",ctypes.c_ulonglong),("avail_page",ctypes.c_ulonglong),
                ("total_virtual",ctypes.c_ulonglong),("avail_virtual",ctypes.c_ulonglong),
                ("extended",ctypes.c_ulonglong)]
        status = Status()
        status.length = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return {"total_bytes":status.total_phys,"available_bytes":status.avail_phys}
    try:
        page = os.sysconf("SC_PAGE_SIZE")
        return {"total_bytes":page*os.sysconf("SC_PHYS_PAGES"),
                "available_bytes":page*os.sysconf("SC_AVPHYS_PAGES")}
    except (AttributeError, OSError, ValueError):
        return {"total_bytes":None,"available_bytes":None}


def gpu_status():
    executable = shutil.which("nvidia-smi")
    if not executable:
        return []
    try:
        result = subprocess.run([executable,
            "--query-gpu=name,memory.total,memory.free,driver_version",
            "--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=10)
        if result.returncode:
            return []
        rows = []
        for line in result.stdout.splitlines():
            name,total,free,driver = (x.strip() for x in line.split(",",3))
            rows.append({"name":name,"total_mib":int(total),"free_mib":int(free),"driver":driver})
        return rows
    except (OSError,ValueError,subprocess.TimeoutExpired):
        return []


def preflight(directory, profile, frame_count, *, max_output_gib=20, min_free_gib=2, min_free_vram_mib=512):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True,exist_ok=True)
    if max_output_gib <= 0 or min_free_gib < 0 or min_free_vram_mib < 0 or frame_count < 1:
        raise ValueError("invalid render resource budget")
    disk = shutil.disk_usage(directory)
    bytes_per_pixel = 12 if profile.get("master_exr") else 4
    # Conservative uncompressed pixel storage plus file overhead.
    estimate = int(profile["width"]*profile["height"]*frame_count*bytes_per_pixel*1.15)
    if estimate > max_output_gib*1024**3:
        raise ValueError("estimated render output exceeds the configured disk budget")
    if disk.free-estimate < min_free_gib*1024**3:
        raise ValueError("render would cross the configured free disk reserve")
    gpu = gpu_status()
    if profile.get("device") == "OPTIX" and not gpu:
        raise ValueError("OptiX requested but no NVIDIA GPU was reported")
    if profile.get("device") == "OPTIX" and max(row["free_mib"] for row in gpu) < min_free_vram_mib:
        raise ValueError("OptiX requested with less than the configured free VRAM reserve")
    return {"schema_version":1,"estimated_output_bytes":estimate,"free_disk_bytes":disk.free,
        "max_output_gib":max_output_gib,"min_free_gib":min_free_gib,"min_free_vram_mib":min_free_vram_mib,
        "memory":memory_status(),"nvidia_gpus":gpu,"logical_cpus":os.cpu_count()}


class GpuSampler:
    """Sample system wide NVIDIA usage; other processes contribute."""

    def __init__(self):
        self.samples, self.stop = [],threading.Event()
        self.thread = threading.Thread(target=self._sample,daemon=True)

    def _sample(self):
        while not self.stop.is_set():
            rows = gpu_status()
            if rows:
                self.samples.append(rows)
            self.stop.wait(1)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self,*_):
        self.stop.set()
        self.thread.join(timeout=12)

    def peaks(self):
        peaks = {}
        for sample in self.samples:
            for row in sample:
                peaks[row["name"]] = max(peaks.get(row["name"],0),row["total_mib"]-row["free_mib"])
        return peaks


class RenderBudget:
    """Check system headroom and the job's output while its worker is running."""

    def __init__(self, directory, profile, *, max_output_gib, min_free_gib,
                 min_free_ram_mib=512, min_runtime_vram_mib=128):
        if min_free_ram_mib < 0 or min_runtime_vram_mib < 0:
            raise ValueError("runtime resource limits must be nonnegative")
        self.directory = Path(directory)
        self.optix = profile.get("device") == "OPTIX"
        self.limits = {"max_output_gib":max_output_gib,"min_free_gib":min_free_gib,
                       "min_free_ram_mib":min_free_ram_mib,"min_runtime_vram_mib":min_runtime_vram_mib}
        self.samples = 0
        self.min_disk_bytes = self.min_ram_mib = self.min_vram_mib = self.max_output_bytes = None

    def check(self):
        disk = shutil.disk_usage(self.directory).free
        ram = memory_status()["available_bytes"]
        ram_mib = ram / 1024**2 if ram is not None else None
        gpu = gpu_status() if self.optix else []
        vram = max((row["free_mib"] for row in gpu),default=None)
        size = sum(p.stat().st_size for p in self.directory.iterdir() if p.is_file())
        self.samples += 1
        self.min_disk_bytes = disk if self.min_disk_bytes is None else min(self.min_disk_bytes,disk)
        self.max_output_bytes = size if self.max_output_bytes is None else max(self.max_output_bytes,size)
        if ram_mib is not None:
            self.min_ram_mib = ram_mib if self.min_ram_mib is None else min(self.min_ram_mib,ram_mib)
        if vram is not None:
            self.min_vram_mib = vram if self.min_vram_mib is None else min(self.min_vram_mib,vram)
        if disk < self.limits["min_free_gib"]*1024**3:
            raise RuntimeError("free disk fell below the configured reserve")
        if size > self.limits["max_output_gib"]*1024**3:
            raise RuntimeError("job output exceeded the configured limit")
        if ram_mib is not None and ram_mib < self.limits["min_free_ram_mib"]:
            raise RuntimeError("available RAM fell below the configured reserve")
        if self.optix and vram is None:
            raise RuntimeError("GPU telemetry became unavailable")
        if self.optix and vram < self.limits["min_runtime_vram_mib"]:
            raise RuntimeError("free GPU memory fell below the configured reserve")

    def report(self):
        return {"limits":self.limits,"samples":self.samples,"min_free_disk_bytes":self.min_disk_bytes,
                "min_available_ram_mib":self.min_ram_mib,"min_free_vram_mib":self.min_vram_mib,
                "max_output_bytes":self.max_output_bytes,"gpu_scope":"system wide; includes other processes"}


def process_usage():
    """Peak resident working set when available; CPU seconds for this process."""
    peak = None
    if os.name == "nt":
        class Counters(ctypes.Structure):
            _fields_ = [("cb",ctypes.c_ulong),("faults",ctypes.c_ulong),
                ("peak_working_set",ctypes.c_size_t),("working_set",ctypes.c_size_t),
                ("peak_paged",ctypes.c_size_t),("paged",ctypes.c_size_t),
                ("peak_nonpaged",ctypes.c_size_t),("nonpaged",ctypes.c_size_t),
                ("pagefile",ctypes.c_size_t),("peak_pagefile",ctypes.c_size_t)]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(kernel.GetCurrentProcess()),
                ctypes.byref(counters),counters.cb):
            peak = counters.peak_working_set
    return {"peak_working_set_bytes":peak,"cpu_seconds":__import__("time").process_time()}
