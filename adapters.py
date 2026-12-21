import os, asyncio, re, shutil
from db import record_resource

def valid_name(name):
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_.-]{1,30}", name):
        raise ValueError("Name must be 2-31 safe characters and start with a letter.")

async def run(*args, timeout=180):
    p = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(p.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        p.kill(); await p.wait()
        raise RuntimeError("Operation timed out.")
    if p.returncode:
        raise RuntimeError(out.decode(errors="replace")[-1800:])
    return out.decode(errors="replace")

async def create_resource(kind, name, image, cpu, memory_mb, disk_gb, owner_id):
    valid_name(name)
    if kind == "docker":
        if os.getenv("ENABLE_DOCKER","true").lower() != "true" or not shutil.which("docker"):
            raise RuntimeError("Docker is disabled or not installed.")
        # Docker containers are not full VMs; disk_gb is not a hard quota here.
        out = await run("docker","run","-d","--name",name,"--cpus",str(cpu),"--memory",f"{memory_mb}m",image, "sleep","infinity")
        rid = out.strip().splitlines()[-1][:12]
    elif kind == "lxc":
        if os.getenv("ENABLE_LXC","true").lower() != "true" or not shutil.which("lxc-create"):
            raise RuntimeError("LXC tools are disabled or not installed.")
        if not os.path.exists(image):
            raise RuntimeError("For LXC, image must be an existing template path. Install/download templates separately.")
        await run("lxc-create","-n",name,"-t","download","--","--dist","ubuntu","--release","noble","--arch","amd64")
        await run("lxc-start","-n",name)
        rid = name
    elif kind == "kvm":
        if os.getenv("ENABLE_KVM","true").lower() != "true" or not shutil.which("virt-install"):
            raise RuntimeError("KVM/libvirt tools are disabled or not installed.")
        if not os.path.exists(image):
            raise RuntimeError("For KVM, image must be an existing ISO or disk image path.")
        await run("virt-install","--name",name,"--memory",str(memory_mb),"--vcpus",str(cpu),"--disk",f"path={image},size={disk_gb}","--import","--noautoconsole")
        rid = name
    else:
        raise ValueError("Unsupported virtualization type.")
    await record_resource(owner_id,kind,rid,name)
    return rid

async def power_resource(kind, rid, action):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", rid):
        raise ValueError("Invalid resource ID.")
    if action not in ("start","stop","restart"):
        raise ValueError("Invalid action.")
    if kind == "docker":
        return await run("docker", action, rid)
    if kind == "lxc":
        if action == "restart":
            await run("lxc-stop","-n",rid); return await run("lxc-start","-n",rid)
        return await run("lxc-start" if action=="start" else "lxc-stop","-n",rid)
    if kind == "kvm":
        return await run("virsh", "start" if action=="start" else ("destroy" if action=="stop" else "reboot"), rid)
    raise ValueError("Unsupported type.")

async def delete_resource(kind, rid):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", rid):
        raise ValueError("Invalid resource ID.")
    if kind == "docker":
        await run("docker","rm","-f",rid); return "Docker container removed."
    if kind == "lxc":
        await run("lxc-stop","-n",rid)
        await run("lxc-destroy","-n",rid); return "LXC container removed."
    if kind == "kvm":
        await run("virsh","destroy",rid)
        await run("virsh","undefine",rid,"--remove-all-storage"); return "KVM domain removed."
    raise ValueError("Unsupported type.")
