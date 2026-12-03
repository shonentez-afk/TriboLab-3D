"""Exercise the actual Win32 inventory on Windows, not mocked results."""
import os
from pathlib import Path
import sys
import pytest

pytestmark=pytest.mark.skipif(os.name!='nt',reason='Actual Win32 process inventory')

def test_process_inventory_matches_real_executable_and_pid(tmp_path):
    from scripts.native_process_inventory import installed_processes
    exe=Path(sys.executable).resolve()
    rows=installed_processes(exe.parent,(exe.name.upper(),))
    own=[r for r in rows if r['ProcessId']==os.getpid()]
    assert len(own)==1
    assert Path(own[0]['ExecutablePath']).resolve()==exe
    assert own[0]['ParentProcessId']==os.getppid()
    assert own[0]['Name']==exe.name.casefold()
    assert installed_processes(tmp_path,(exe.name,))==[]
    assert installed_processes(exe.parent,('tribolab-qa-no-such-process-4c3a7.exe',))==[]

def test_process_inventory_preserves_child_lifetime_and_parent(tmp_path):
    import subprocess
    from scripts.native_process_inventory import installed_processes
    exe=Path(sys.executable).resolve()
    child=subprocess.Popen([str(exe),'-c','import time; time.sleep(120)'])
    try:
        matches=[r for r in installed_processes(exe.parent,(exe.name,)) if r['ProcessId']==child.pid]
        assert len(matches)==1
        assert matches[0]['ParentProcessId']==os.getpid()
        assert Path(matches[0]['ExecutablePath']).resolve()==exe
        assert not any(r['ProcessId']==child.pid for r in installed_processes(tmp_path,(exe.name,)))
    finally:
        child.terminate()
        child.wait(timeout=10)
    assert not any(r['ProcessId']==child.pid for r in installed_processes(exe.parent,(exe.name,)))
