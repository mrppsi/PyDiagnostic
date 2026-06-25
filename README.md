<p align="center">
  <img src="banner/pengu.png" alt="Pae Diagnostic" width="260">
</p>

# Pae Diagnostic

Pae Diagnostic es una herramienta de terminal para revisar el estado de un equipo y generar un reporte tecnico en PDF. Analiza sistema operativo, CPU, RAM, disco, red, servicios, logs y paquetes instalados para detectar alertas y proponer pasos concretos de correccion.

La aplicacion ahora funciona solo en modo CLI. No incluye interfaz web.

## Que revisa

- Sistema operativo, usuario, equipo y version de Python
- CPU, nucleos y carga actual
- Memoria RAM y swap
- Particiones de disco
- Red, interfaces y prueba DNS
- Servicios del sistema
- Logs recientes
- Paquetes instalados
- Hallazgos con evidencia, solucion y pasos para el usuario

## Requisitos

- Python 3.10 o superior
- Linux o Windows
- Dependencias del archivo `requirements.txt`

## Instalacion rapida

Entra al proyecto:

```bash
cd /home/mrpps/pydiagnostic
```

Crea el entorno virtual:

```bash
python -m venv .venv
```

Activalo en Linux:

```bash
source .venv/bin/activate
```

Activalo en Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instala dependencias:

```bash
pip install -r requirements.txt
```

## Uso en terminal

Ejecuta:

```bash
python run.py
```

Tambien puedes usar los alias antiguos; ambos abren el mismo menu CLI:

```bash
python run.py --cli
python run.py --terminal
```

Menu principal:

```text
Pae Diagnostic
1. Ejecutar diagnostico
2. Ver resumen
3. Generar reporte PDF
4. Salir
Selecciona una opcion:
```

## Reporte PDF

Los reportes se guardan en:

```text
reports/
```

Ejemplo:

```text
reports/diagnostico_sistema_0a20305495.pdf
```

El PDF incluye:

- Portada de presentacion con el pingüino de Pae Diagnostic.
- Errores o alertas detectadas, ordenadas por prioridad.
- Evidencia, solucion requerida y pasos exactos para el usuario.
- Recomendaciones preventivas.
- Diagnostico visual breve del computador y sus componentes.
- Detalles tecnicos de sistema, disco, servicios y logs.

## Problemas comunes

### PermissionError al crear reports

Si aparece un error parecido a este:

```text
PermissionError: [Errno 13] Permission denied: /home/mrpps/pydiagnostic/reports
```

Corrige el propietario del proyecto:

```bash
sudo chown -R "$USER:$USER" /home/mrpps/pydiagnostic
```

Despues ejecuta otra vez:

```bash
python run.py
```

### Faltan permisos para logs

En Linux, algunos datos de `journalctl` o `dmesg` pueden salir incompletos si no tienes permisos. El diagnostico continua y marca esos datos como no disponibles.

### Faltan dependencias

Asegurate de activar el entorno virtual antes de ejecutar:

```bash
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

## Comandos utiles

Probar que el codigo compila:

```bash
python -m compileall app run.py
```

Ejecutar Pae Diagnostic:

```bash
python run.py
```

Pae Diagnostic no cambia configuraciones del sistema. Solo lee informacion local y genera un PDF para ayudarte a decidir que revisar.
