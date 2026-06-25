<p align="center">
  <img src="banner/pengu.png" alt="PyDiagnostic Banner" width="260">
</p>

<h1 align="center">PyDiagnostic</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue" alt="Python">
  <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-green" alt="Platform">
  <img src="https://img.shields.io/badge/Interface-CLI-orange" alt="CLI">
  <img src="https://img.shields.io/badge/Status-Active-success" alt="Status">
</p>

<p align="center">
  A lightweight command-line diagnostic tool that analyzes your computer and generates professional PDF reports with detected issues, system information, and actionable recommendations.
</p>

---

## Overview

PyDiagnostic helps users quickly identify common system problems related to hardware resources, storage, networking, services, and system logs without modifying any configuration on the machine.

Whether you're a student, home user, technician, or system administrator, PyDiagnostic provides a clear overview of system health and highlights potential issues before they become major problems.

---

## Features

* Operating system and environment inspection
* CPU information and usage analysis
* Memory (RAM and Swap) monitoring
* Disk and partition overview
* Network interface and DNS checks
* System service inspection
* Recent log analysis
* Installed package inventory
* Automatic issue detection
* PDF report generation with recommendations

---

## What Does It Check?

| Category | Information                                        |
| -------- | -------------------------------------------------- |
| System   | OS version, hostname, current user, Python version |
| CPU      | Model, cores, threads, and current load            |
| Memory   | RAM and swap usage                                 |
| Storage  | Partitions, disk usage, and available space        |
| Network  | Interfaces, connectivity, and DNS resolution       |
| Services | Running and failed services                        |
| Logs     | Recent system events and warnings                  |
| Packages | Installed software inventory                       |

---

## Use Cases

PyDiagnostic can be useful for:

* Troubleshooting slow computers
* Performing preventive maintenance
* Generating technical reports
* Assisting IT support tasks
* Collecting diagnostic information before requesting help
* Auditing system health on personal or work machines
* Diagnosing workstation or server environments
* Creating reports for clients or technical documentation

---

## Requirements

* Python 3.10 or newer
* Linux or Windows
* Dependencies listed in `requirements.txt`

---

## Installation

Clone the repository:

```bash
git clone https://github.com/mrppsi/PyDiagnostic.git
cd PyDiagnostic
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Linux:

```bash
source .venv/bin/activate
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Usage

Run the application:

```bash
python run.py
```

Legacy aliases are also supported:

```bash
python run.py --cli
python run.py --terminal
```

Example menu:

```text
PyDiagnostic
1. Run Diagnostic
2. View Summary
3. Generate PDF Report
4. Exit
```

---

## Example Workflow

```bash
python run.py
```

1. Run a full system diagnostic.
2. Review the findings and detected warnings.
3. Generate a PDF report.
4. Save or share the report for troubleshooting and documentation.

---

## PDF Reports

Generated reports are stored in:

```text
reports/
```

Example:

```text
reports/system_diagnostic_0a20305495.pdf
```

Each report includes:

* Cover page
* System overview
* Detected issues ordered by priority
* Technical evidence
* Recommended solutions
* Step-by-step corrective actions
* Preventive recommendations
* Hardware and software summary
* Service analysis
* Log analysis

---

## Common Issues

### PermissionError When Creating Reports

Example:

```text
PermissionError: [Errno 13] Permission denied
```

Linux fix:

```bash
sudo chown -R "$USER:$USER" .
```

Then run:

```bash
python run.py
```

### Missing Log Permissions

Some Linux distributions restrict access to commands such as:

```bash
journalctl
dmesg
```

If access is limited, PyDiagnostic continues running and marks unavailable information accordingly.

### Missing Dependencies

Ensure the virtual environment is activated before installing packages:

```bash
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

---

## Useful Commands

Verify that the source code compiles:

```bash
python -m compileall app run.py
```

Run the application:

```bash
python run.py
```

---

## Privacy & Safety

PyDiagnostic does not modify system settings.

The application only reads local system information and generates diagnostic reports to help users make informed maintenance and troubleshooting decisions.

---

## License

This project is distributed under the license specified in this repository.

---

<p align="center">
  Made with mrpps using Python
</p>
