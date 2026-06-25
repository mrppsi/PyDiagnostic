from datetime import datetime
from uuid import uuid4

from .diagnostics import run_full_diagnostic
from .paths import ensure_report_dir, get_report_dir
from .report import build_pdf_report


def run_cli():
    diagnostic = None

    while True:
        print_menu()
        option = input("Selecciona una opcion: ").strip()

        if option == "1":
            diagnostic = execute_diagnostic()
        elif option == "2":
            diagnostic = diagnostic or execute_diagnostic()
            print_summary(diagnostic)
        elif option == "3":
            diagnostic = diagnostic or execute_diagnostic()
            report_path = save_report(diagnostic)
            print(f"\nReporte guardado en: {report_path}\n")
        elif option == "4":
            print("\nSaliendo.\n")
            return
        else:
            print("\nOpcion no valida.\n")


def print_menu():
    print("""
 ____        ____  _                             _   _      
|  _ \ _   _|  _ \(_) __ _  __ _ _ __   ___  ___| |_(_) ___ 
| |_) | | | | | | | |/ _` |/ _` | '_ \ / _ \/ __| __| |/ __|
|  __/| |_| | |_| | | (_| | (_| | | | | (_) \__ \ |_| | (__ 
|_|    \__, |____/|_|\__,_|\__, |_| |_|\___/|___/\__|_|\___|
       |___/               |___/                              
""")    
    print("                                                       \033[1;94mby mrpps :)\033[0m")   
    print("1. Ejecutar diagnostico")
    print("2. Ver resumen")
    print("3. Generar reporte PDF")
    print("4. Salir")


def execute_diagnostic():
    print("\nEjecutando diagnostico, esto puede tardar unos segundos...\n")
    diagnostic = run_full_diagnostic()
    print_summary(diagnostic)
    return diagnostic


def print_summary(diagnostic):
    os_info = diagnostic["os"]
    memory = diagnostic["memory"]["virtual"]
    cpu = diagnostic["cpu"]
    disk_partitions = diagnostic["disk"]["partitions"]
    generated_at = diagnostic["generated_at"]

    print("\nResumen")
    print(f"Generado: {format_datetime(generated_at)}")
    print(f"Equipo: {os_info['hostname']}")
    print(f"Sistema: {os_info['system']} {os_info['release']}")
    print(f"CPU: {cpu['percent']}%")
    print(
        f"RAM: {memory['percent']}% usada "
        f"({memory['used_gb']} GB de {memory['total_gb']} GB)"
    )

    if disk_partitions:
        print("Discos:")
        for partition in disk_partitions:
            print(
                f"  {partition['mountpoint']}: {partition['percent']}% usado "
                f"({partition['free_gb']} GB libres)"
            )

    print("\nHallazgos:")
    for item in diagnostic["findings"]:
        print(f"- [{item['severity'].upper()}] {item['title']}")
        print(f"  Evidencia: {item['evidence']}")
        print(f"  Solucion: {item['recommendation']}")
    print()


def save_report(diagnostic):
    report_dir = get_report_dir()
    ensure_report_dir(report_dir)
    report_name = f"diagnostico_sistema_{uuid4().hex[:10]}.pdf"
    report_path = report_dir / report_name
    build_pdf_report(diagnostic, report_path)
    return report_path


def format_datetime(value):
    try:
        return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return value
