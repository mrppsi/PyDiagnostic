import os
import platform
import shutil
import socket
import subprocess
from datetime import datetime
from pathlib import Path

import psutil


COMMAND_TIMEOUT = 8


def run_full_diagnostic():
    data = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "os": collect_os_info(),
        "hardware": collect_hardware_info(),
        "disk": collect_disk_info(),
        "memory": collect_memory_info(),
        "cpu": collect_cpu_info(),
        "services": collect_services_info(),
        "logs": collect_logs_info(),
        "network": collect_network_info(),
        "packages": collect_packages_info(),
        "errors": [],
    }
    data["findings"] = analyze_findings(data)
    return data


def collect_os_info():
    return {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "hostname": socket.gethostname(),
        "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "user": os.environ.get("USERNAME") or os.environ.get("USER") or "desconocido",
    }


def collect_hardware_info():
    battery = psutil.sensors_battery()
    temperatures = {}

    if hasattr(psutil, "sensors_temperatures"):
        try:
            for name, entries in psutil.sensors_temperatures().items():
                temperatures[name] = [
                    {
                        "label": item.label or name,
                        "current": item.current,
                        "high": item.high,
                        "critical": item.critical,
                    }
                    for item in entries[:5]
                ]
        except (OSError, RuntimeError):
            temperatures = {}

    return {
        "physical_cpu_cores": psutil.cpu_count(logical=False),
        "logical_cpu_cores": psutil.cpu_count(logical=True),
        "battery": None
        if battery is None
        else {
            "percent": battery.percent,
            "plugged": battery.power_plugged,
            "seconds_left": battery.secsleft,
        },
        "temperatures": temperatures,
    }


def collect_disk_info():
    partitions = []
    for partition in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(partition.mountpoint)
        except (PermissionError, OSError):
            continue

        partitions.append(
            {
                "device": partition.device,
                "mountpoint": partition.mountpoint,
                "filesystem": partition.fstype,
                "total_gb": bytes_to_gb(usage.total),
                "used_gb": bytes_to_gb(usage.used),
                "free_gb": bytes_to_gb(usage.free),
                "percent": usage.percent,
            }
        )

    io_counters = psutil.disk_io_counters()
    return {
        "partitions": partitions,
        "io": None
        if io_counters is None
        else {
            "read_gb": bytes_to_gb(io_counters.read_bytes),
            "write_gb": bytes_to_gb(io_counters.write_bytes),
        },
    }


def collect_memory_info():
    virtual = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        "virtual": {
            "total_gb": bytes_to_gb(virtual.total),
            "available_gb": bytes_to_gb(virtual.available),
            "used_gb": bytes_to_gb(virtual.used),
            "percent": virtual.percent,
        },
        "swap": {
            "total_gb": bytes_to_gb(swap.total),
            "used_gb": bytes_to_gb(swap.used),
            "free_gb": bytes_to_gb(swap.free),
            "percent": swap.percent,
        },
    }


def collect_cpu_info():
    load_average = None
    if hasattr(os, "getloadavg"):
        try:
            load_average = os.getloadavg()
        except OSError:
            load_average = None

    return {
        "percent": psutil.cpu_percent(interval=1),
        "per_core_percent": psutil.cpu_percent(interval=1, percpu=True),
        "frequency": frequency_to_dict(psutil.cpu_freq()),
        "load_average": load_average,
    }


def collect_services_info():
    system = platform.system().lower()

    if system == "linux":
        failed = run_command(["systemctl", "--failed", "--no-pager", "--plain"], fallback="")
        running = run_command(
            ["systemctl", "list-units", "--type=service", "--state=running", "--no-pager", "--plain"],
            fallback="",
        )
        return {
            "manager": "systemd" if shutil.which("systemctl") else "desconocido",
            "failed": trim_lines(failed, 25),
            "running_sample": trim_lines(running, 35),
        }

    if system == "windows":
        stopped_auto = run_command(
            ["powershell", "-NoProfile", "-Command", "Get-Service | Where-Object {$_.StartType -eq 'Automatic' -and $_.Status -ne 'Running'} | Select-Object -First 30 Name,Status,StartType | Format-Table -AutoSize"],
            fallback="",
        )
        running = run_command(
            ["powershell", "-NoProfile", "-Command", "Get-Service | Where-Object {$_.Status -eq 'Running'} | Select-Object -First 40 Name,Status | Format-Table -AutoSize"],
            fallback="",
        )
        return {
            "manager": "Windows Service Control Manager",
            "failed": trim_lines(stopped_auto, 35),
            "running_sample": trim_lines(running, 45),
        }

    return {"manager": "no soportado", "failed": [], "running_sample": []}


def collect_logs_info():
    system = platform.system().lower()

    if system == "linux":
        journal_errors = run_command(
            ["journalctl", "-p", "3", "-n", "80", "--no-pager"],
            fallback="journalctl no disponible o sin permisos",
        )
        dmesg_errors = run_command(
            ["dmesg", "--level=err,crit,alert,emerg", "--ctime"],
            fallback="dmesg no disponible o sin permisos",
        )
        return {
            "system_errors": trim_lines(journal_errors, 80),
            "kernel_errors": trim_lines(dmesg_errors, 80),
        }

    if system == "windows":
        system_errors = run_command(
            ["wevtutil", "qe", "System", "/q:*[System[(Level=1 or Level=2)]]", "/c:60", "/rd:true", "/f:text"],
            fallback="wevtutil no disponible o sin permisos",
        )
        app_errors = run_command(
            ["wevtutil", "qe", "Application", "/q:*[System[(Level=1 or Level=2)]]", "/c:60", "/rd:true", "/f:text"],
            fallback="wevtutil no disponible o sin permisos",
        )
        return {
            "system_errors": trim_lines(system_errors, 120),
            "application_errors": trim_lines(app_errors, 120),
        }

    return {"system_errors": ["Sistema no soportado"], "kernel_errors": []}


def collect_network_info():
    interfaces = []
    for name, addresses in psutil.net_if_addrs().items():
        stats = psutil.net_if_stats().get(name)
        interfaces.append(
            {
                "name": name,
                "is_up": None if stats is None else stats.isup,
                "speed_mbps": None if stats is None else stats.speed,
                "addresses": [addr.address for addr in addresses if addr.address],
            }
        )

    connections = []
    try:
        for connection in psutil.net_connections(kind="inet")[:80]:
            connections.append(
                {
                    "local": address_to_string(connection.laddr),
                    "remote": address_to_string(connection.raddr),
                    "status": connection.status,
                    "pid": connection.pid,
                }
            )
    except (psutil.AccessDenied, PermissionError):
        connections.append({"error": "Sin permisos para listar conexiones"})

    dns_result = test_dns()
    return {
        "interfaces": interfaces,
        "connections_sample": connections,
        "dns": dns_result,
    }


def collect_packages_info():
    system = platform.system().lower()

    if system == "linux":
        if shutil.which("dpkg-query"):
            count = run_command(["dpkg-query", "-f", "${binary:Package}\n", "-W"], fallback="")
            recent = run_command(
                ["sh", "-c", "grep ' install ' /var/log/dpkg.log 2>/dev/null | tail -30"],
                fallback="Historial dpkg no disponible",
            )
            return {
                "manager": "dpkg",
                "installed_count": len([line for line in count.splitlines() if line.strip()]),
                "recent_changes": trim_lines(recent, 30),
            }
        if shutil.which("rpm"):
            count = run_command(["rpm", "-qa"], fallback="")
            return {
                "manager": "rpm",
                "installed_count": len([line for line in count.splitlines() if line.strip()]),
                "recent_changes": [],
            }
        if shutil.which("pacman"):
            count = run_command(["pacman", "-Q"], fallback="")
            return {
                "manager": "pacman",
                "installed_count": len([line for line in count.splitlines() if line.strip()]),
                "recent_changes": [],
            }

    if system == "windows":
        packages = run_command(
            ["powershell", "-NoProfile", "-Command", "Get-Package | Select-Object -First 80 Name,Version,ProviderName | Format-Table -AutoSize"],
            fallback="Get-Package no disponible o sin permisos",
        )
        return {
            "manager": "Windows PackageManagement",
            "installed_count": None,
            "recent_changes": trim_lines(packages, 90),
        }

    return {"manager": "desconocido", "installed_count": None, "recent_changes": []}


def analyze_findings(data):
    findings = []

    memory_percent = data["memory"]["virtual"]["percent"]
    if memory_percent >= 85:
        findings.append(
            finding(
                "Uso de RAM alto",
                "alto",
                f"La memoria esta al {memory_percent}%.",
                "Cerrar procesos pesados, revisar aplicaciones de inicio y considerar ampliar RAM si la carga es habitual.",
            )
        )
    elif memory_percent >= 70:
        findings.append(
            finding(
                "Uso de RAM moderado",
                "medio",
                f"La memoria esta al {memory_percent}%.",
                "Revisar procesos residentes y consumo durante el trabajo normal.",
            )
        )

    cpu_percent = data["cpu"]["percent"]
    if cpu_percent >= 85:
        findings.append(
            finding(
                "Uso de CPU alto",
                "alto",
                f"La CPU esta al {cpu_percent}%.",
                "Identificar procesos de alto consumo y revisar tareas en segundo plano, antivirus o servicios bloqueados.",
            )
        )

    for partition in data["disk"]["partitions"]:
        if partition["percent"] >= 90:
            findings.append(
                finding(
                    "Particion casi llena",
                    "alto",
                    f"{partition['mountpoint']} usa {partition['percent']}% del espacio.",
                    "Liberar espacio, mover archivos grandes y revisar logs/cache antes de instalar actualizaciones.",
                )
            )
        elif partition["percent"] >= 80:
            findings.append(
                finding(
                    "Particion con poco margen",
                    "medio",
                    f"{partition['mountpoint']} usa {partition['percent']}% del espacio.",
                    "Planificar limpieza de archivos temporales, descargas y paquetes antiguos.",
                )
            )

    failed_services = "\n".join(data["services"].get("failed", []))
    if failed_services and "0 loaded units listed" not in failed_services.lower():
        findings.append(
            finding(
                "Servicios con fallos o detenidos",
                "alto",
                "Se detectaron servicios fallidos o automaticos detenidos.",
                "Revisar la seccion de servicios, reiniciar los componentes necesarios y consultar sus logs especificos.",
            )
        )

    log_errors = []
    for lines in data["logs"].values():
        log_errors.extend(lines)
    if meaningful_log_errors(log_errors):
        findings.append(
            finding(
                "Errores recientes en logs",
                "medio",
                "Hay eventos de error recientes en los logs del sistema.",
                "Priorizar errores repetidos, controladores, disco, red y servicios criticos.",
            )
        )

    dns = data["network"]["dns"]
    if not dns["ok"]:
        findings.append(
            finding(
                "Problema de resolucion DNS",
                "medio",
                dns["message"],
                "Verificar DNS configurado, conectividad del gateway, VPN/proxy y firewall.",
            )
        )

    if not findings:
        findings.append(
            finding(
                "Sin alertas criticas",
                "bajo",
                "No se detectaron condiciones criticas con las reglas actuales.",
                "Mantener actualizaciones, respaldos y monitoreo periodico.",
            )
        )

    return findings


def finding(title, severity, evidence, recommendation):
    return {
        "title": title,
        "severity": severity,
        "evidence": evidence,
        "recommendation": recommendation,
    }


def run_command(command, fallback):
    if isinstance(command, list) and not shutil.which(command[0]):
        return fallback

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return fallback

    output = "\n".join(part for part in [completed.stdout, completed.stderr] if part)
    return output.strip() or fallback


def test_dns():
    try:
        socket.gethostbyname("openai.com")
    except OSError as exc:
        return {"ok": False, "message": f"No se pudo resolver DNS: {exc}"}
    return {"ok": True, "message": "Resolucion DNS correcta"}


def trim_lines(text, limit):
    return [line.strip() for line in text.splitlines() if line.strip()][:limit]


def bytes_to_gb(value):
    return round(value / (1024**3), 2)


def frequency_to_dict(freq):
    if freq is None:
        return None
    return {"current_mhz": freq.current, "min_mhz": freq.min, "max_mhz": freq.max}


def address_to_string(address):
    if not address:
        return ""
    if isinstance(address, tuple):
        return ":".join(str(part) for part in address)
    return str(address)


def meaningful_log_errors(lines):
    if not lines:
        return False

    ignored = [
        "no disponible",
        "sin permisos",
        "no entries",
        "no se encontraron",
    ]
    normalized = "\n".join(lines).lower()
    return not any(item in normalized for item in ignored)
