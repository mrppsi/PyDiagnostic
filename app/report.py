from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .paths import get_banner_path

try:
    from PIL import Image as PILImage
except ImportError:  # pragma: no cover - handled by skipping the image.
    PILImage = None

BRAND = colors.HexColor("#155e75")
INK = colors.HexColor("#17202e")
MUTED = colors.HexColor("#526071")
LINE = colors.HexColor("#d8e1ea")
SOFT = colors.HexColor("#eef6f8")
DANGER = colors.HexColor("#b42318")
WARNING = colors.HexColor("#a15c07")
OK = colors.HexColor("#147a4b")


def build_pdf_report(diagnostic, output_path):
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=0.62 * inch,
        leftMargin=0.62 * inch,
        topMargin=0.58 * inch,
        bottomMargin=0.58 * inch,
        title="PyDiagnostic - Reporte de sistema",
        author="PyDiagnostic",
    )
    styles = build_styles()
    story = []

    add_cover(story, styles, diagnostic)
    story.append(PageBreak())
    add_corrections(story, styles, diagnostic)
    add_recommendations(story, styles, diagnostic)
    add_computer_snapshot(story, styles, diagnostic)
    add_supporting_details(story, styles, diagnostic)

    doc.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)


def build_styles():
    base = getSampleStyleSheet()
    base.add(
        ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=31,
            leading=36,
            textColor=INK,
            alignment=TA_CENTER,
            spaceAfter=10,
        )
    )
    base.add(
        ParagraphStyle(
            "CoverSubtitle",
            parent=base["BodyText"],
            fontSize=12,
            leading=17,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=16,
        )
    )
    base.add(
        ParagraphStyle(
            "SectionTitle",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=BRAND,
            spaceBefore=15,
            spaceAfter=9,
        )
    )
    base.add(
        ParagraphStyle(
            "CardTitle",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11.5,
            leading=15,
            textColor=INK,
            spaceBefore=4,
            spaceAfter=4,
        )
    )
    base.add(
        ParagraphStyle(
            "BodySmall",
            parent=base["BodyText"],
            fontSize=9,
            leading=12,
            textColor=INK,
        )
    )
    base.add(
        ParagraphStyle(
            "Muted",
            parent=base["BodySmall"],
            textColor=MUTED,
        )
    )
    return base


def draw_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(doc.leftMargin, 0.42 * inch, letter[0] - doc.rightMargin, 0.42 * inch)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(doc.leftMargin, 0.25 * inch, "PyDiagnostic")
    canvas.drawRightString(letter[0] - doc.rightMargin, 0.25 * inch, f"Pagina {doc.page}")
    canvas.restoreState()


def add_cover(story, styles, diagnostic):
    story.append(Spacer(1, 0.15 * inch))
    logo = logo_image(width=2.35 * inch, height=1.65 * inch)
    if logo:
        logo.hAlign = "CENTER"
        story.append(logo)
        story.append(Spacer(1, 0.18 * inch))

    story.append(Paragraph("PyDiagnostic", styles["CoverTitle"]))
    story.append(
        Paragraph(
            "Reporte tecnico de estado del equipo, alertas detectadas y pasos de correccion.",
            styles["CoverSubtitle"],
        )
    )

    summary = [
        ["Generado", diagnostic["generated_at"]],
        ["Equipo", diagnostic["os"]["hostname"]],
        ["Sistema", f"{diagnostic['os']['system']} {diagnostic['os']['release']}"],
        ["Usuario", diagnostic["os"].get("user", "No disponible")],
    ]
    story.append(key_value_table(summary, [1.35 * inch, 4.15 * inch], styles))
    story.append(Spacer(1, 0.35 * inch))

    totals = severity_counts(diagnostic["findings"])
    story.append(
        Table(
            [[
                status_cell("Alertas altas", totals["alto"], DANGER, styles),
                status_cell("Alertas medias", totals["medio"], WARNING, styles),
                status_cell("Estado general", overall_status(totals), OK if totals["alto"] == 0 else DANGER, styles),
            ]],
            colWidths=[1.8 * inch, 1.8 * inch, 1.9 * inch],
            style=TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]),
        )
    )
    story.append(Spacer(1, 0.3 * inch))
    story.append(
        Paragraph(
            "Este informe no modifica configuraciones: solo lee informacion local y organiza acciones sugeridas para que el usuario revise el equipo con mas claridad.",
            styles["Muted"],
        )
    )


def add_corrections(story, styles, diagnostic):
    story.append(Paragraph("1. Errores, correcciones y pasos", styles["SectionTitle"]))
    story.append(
        Paragraph(
            "Prioridad inicial: atender primero los hallazgos altos, despues los medios y al final las recomendaciones preventivas.",
            styles["Muted"],
        )
    )
    story.append(Spacer(1, 6))

    for index, item in enumerate(sorted_findings(diagnostic["findings"]), start=1):
        color = severity_color(item["severity"])
        steps = action_steps(item)
        block = [
            [
                Paragraph(f"{index}. [{item['severity'].upper()}] {item['title']}", styles["CardTitle"]),
            ],
            [Paragraph(f"<b>Evidencia:</b> {escape(item['evidence'])}", styles["BodySmall"])],
            [Paragraph(f"<b>Solucion requerida:</b> {escape(item['recommendation'])}", styles["BodySmall"])],
            [Paragraph("<b>Pasos para el usuario:</b>", styles["BodySmall"])],
        ]
        for step_index, step in enumerate(steps, start=1):
            block.append([Paragraph(f"{step_index}. {escape(step)}", styles["BodySmall"])])

        table = Table(block, colWidths=[7.05 * inch])
        table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f7fafc")),
                ("BOX", (0, 0), (-1, -1), 0.75, LINE),
                ("LINEBEFORE", (0, 0), (0, -1), 4, color),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ])
        )
        story.append(KeepTogether([table, Spacer(1, 9)]))


def add_recommendations(story, styles, diagnostic):
    story.append(Paragraph("2. Recomendaciones", styles["SectionTitle"]))
    recommendations = general_recommendations(diagnostic)
    rows = [[Paragraph("Recomendacion", styles["CardTitle"]), Paragraph("Motivo", styles["CardTitle"])] ]
    for title, reason in recommendations:
        rows.append([Paragraph(escape(title), styles["BodySmall"]), Paragraph(escape(reason), styles["BodySmall"])])
    table = Table(rows, colWidths=[2.35 * inch, 4.7 * inch], repeatRows=1)
    table.setStyle(table_style(header_bg=SOFT))
    story.append(table)


def add_computer_snapshot(story, styles, diagnostic):
    story.append(Paragraph("3. Diagnostico visual del computador", styles["SectionTitle"]))
    os_info = diagnostic["os"]
    hardware = diagnostic["hardware"]
    memory = diagnostic["memory"]["virtual"]
    swap = diagnostic["memory"]["swap"]
    cpu = diagnostic["cpu"]
    disk = primary_partition(diagnostic)
    dns = diagnostic["network"]["dns"]

    rows = [
        [Paragraph("Componente", styles["CardTitle"]), Paragraph("Estado", styles["CardTitle"]), Paragraph("Detalle", styles["CardTitle"])],
        [Paragraph("Sistema", styles["BodySmall"]), health_badge("OK", OK, styles), Paragraph(f"{os_info['system']} {os_info['release']} / {os_info['machine']}", styles["BodySmall"])],
        [Paragraph("CPU", styles["BodySmall"]), usage_bar(cpu["percent"], styles), Paragraph(f"{cpu['percent']}% en uso - {hardware['logical_cpu_cores']} nucleos logicos", styles["BodySmall"])],
        [Paragraph("RAM", styles["BodySmall"]), usage_bar(memory["percent"], styles), Paragraph(f"{memory['used_gb']} GB usados de {memory['total_gb']} GB", styles["BodySmall"])],
        [Paragraph("Swap", styles["BodySmall"]), usage_bar(swap["percent"], styles), Paragraph(f"{swap['used_gb']} GB usados de {swap['total_gb']} GB", styles["BodySmall"])],
        [Paragraph("Disco principal", styles["BodySmall"]), usage_bar(disk.get("percent", 0), styles), Paragraph(disk_detail(disk), styles["BodySmall"])],
        [Paragraph("Red / DNS", styles["BodySmall"]), health_badge("OK" if dns["ok"] else "Revisar", OK if dns["ok"] else WARNING, styles), Paragraph(dns["message"], styles["BodySmall"])],
    ]
    table = Table(rows, colWidths=[1.35 * inch, 1.65 * inch, 4.05 * inch], repeatRows=1)
    table.setStyle(table_style(header_bg=SOFT))
    story.append(table)


def add_supporting_details(story, styles, diagnostic):
    story.append(Paragraph("Detalles tecnicos", styles["SectionTitle"]))
    story.append(Paragraph("Sistema operativo", styles["CardTitle"]))
    story.append(key_value_table(dict_rows(diagnostic["os"]), [1.75 * inch, 5.3 * inch], styles))

    story.append(Spacer(1, 8))
    story.append(Paragraph("Particiones de disco", styles["CardTitle"]))
    disk_rows = [["Dispositivo", "Montaje", "FS", "Total GB", "Libre GB", "Uso %"]]
    for p in diagnostic["disk"]["partitions"][:12]:
        disk_rows.append([p["device"], p["mountpoint"], p["filesystem"], p["total_gb"], p["free_gb"], p["percent"]])
    story.append(simple_table(disk_rows, styles))

    story.append(Spacer(1, 8))
    story.append(Paragraph("Servicios y logs relevantes", styles["CardTitle"]))
    service_lines = diagnostic["services"].get("failed", [])[:8] or ["Sin servicios fallidos detectados."]
    log_lines = []
    for lines in diagnostic["logs"].values():
        log_lines.extend(lines[:6])
    detail_rows = [["Servicios", "Logs"]]
    detail_rows.append(["\n".join(service_lines), "\n".join(log_lines[:10] or ["Sin errores relevantes."])])
    story.append(simple_table(detail_rows, styles))


def logo_image(width, height):
    logo_path = get_banner_path()
    if not logo_path.exists() or PILImage is None:
        return None
    try:
        with PILImage.open(logo_path) as image:
            image = image.convert("RGBA")
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            buffer.seek(0)
            return Image(buffer, width=width, height=height, kind="proportional")
    except OSError:
        return None


def status_cell(label, value, color, styles):
    return Table(
        [[Paragraph(label, styles["Muted"])], [Paragraph(f"<font color='{color.hexval()}'><b>{value}</b></font>", styles["CardTitle"])]],
        colWidths=[1.65 * inch],
        style=TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.75, LINE),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fbfdfe")),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]),
    )


def usage_bar(percent, styles):
    percent = max(0, min(float(percent or 0), 100))
    color = OK if percent < 70 else WARNING if percent < 85 else DANGER
    filled = 1.15 * inch * (percent / 100)
    empty = 1.15 * inch - filled
    bar = Table(
        [["", "", Paragraph(f"{percent:.1f}%", styles["BodySmall"])]],
        colWidths=[filled, empty, 0.42 * inch],
        rowHeights=[0.16 * inch],
    )
    bar.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), color),
            ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#e5e7eb")),
            ("BOX", (0, 0), (1, 0), 0.25, LINE),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ])
    )
    return bar


def health_badge(text, color, styles):
    return Table(
        [[Paragraph(f"<font color='white'><b>{escape(text)}</b></font>", styles["BodySmall"])]],
        colWidths=[0.9 * inch],
        style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), color),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]),
    )


def key_value_table(rows, col_widths, styles):
    table_rows = [[Paragraph(f"<b>{escape(key)}</b>", styles["BodySmall"]), Paragraph(escape(value), styles["BodySmall"])] for key, value in rows]
    table = Table(table_rows, colWidths=col_widths)
    table.setStyle(
        TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.75, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, LINE),
            ("BACKGROUND", (0, 0), (0, -1), SOFT),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    return table


def simple_table(rows, styles):
    formatted = []
    for row in rows:
        formatted.append([Paragraph(escape(cell), styles["BodySmall"]) for cell in row])
    table = Table(formatted, repeatRows=1)
    table.setStyle(table_style(header_bg=SOFT))
    return table


def table_style(header_bg):
    return TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.75, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, LINE),
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ])


def sorted_findings(findings):
    priority = {"alto": 0, "medio": 1, "bajo": 2}
    return sorted(findings, key=lambda item: priority.get(item["severity"], 3))


def severity_counts(findings):
    counts = {"alto": 0, "medio": 0, "bajo": 0}
    for item in findings:
        counts[item.get("severity", "bajo")] = counts.get(item.get("severity", "bajo"), 0) + 1
    return counts


def overall_status(counts):
    if counts["alto"]:
        return "Requiere atencion"
    if counts["medio"]:
        return "Revisar pronto"
    return "Estable"


def severity_color(severity):
    return {"alto": DANGER, "medio": WARNING, "bajo": OK}.get(severity, BRAND)


def action_steps(item):
    title = item["title"].lower()
    if "ram" in title:
        return [
            "Cierra aplicaciones que no estes usando y vuelve a ejecutar el diagnostico.",
            "Revisa el administrador de tareas o monitor del sistema para encontrar procesos con mayor consumo.",
            "Desactiva programas de inicio innecesarios; si el consumo se repite, considera ampliar la RAM.",
        ]
    if "cpu" in title:
        return [
            "Ordena los procesos por uso de CPU y anota los que se mantienen arriba durante varios minutos.",
            "Finaliza solo tareas que reconozcas o reinicia el servicio relacionado si sabes cual es.",
            "Actualiza controladores y revisa antivirus, indexadores o procesos en segundo plano.",
        ]
    if "particion" in title or "disco" in title:
        return [
            "Elimina temporales, descargas duplicadas y archivos grandes que ya no necesites.",
            "Mueve respaldos, videos o instaladores a otra unidad antes de instalar actualizaciones.",
            "Reinicia y repite el diagnostico para confirmar que el porcentaje bajo.",
        ]
    if "servicio" in title:
        return [
            "Identifica el nombre exacto del servicio en la seccion tecnica del reporte.",
            "Intenta reiniciarlo desde Servicios de Windows o con systemctl en Linux.",
            "Si vuelve a fallar, revisa sus logs especificos antes de reinstalar o deshabilitar componentes.",
        ]
    if "log" in title or "errores" in title:
        return [
            "Busca mensajes repetidos y la hora exacta en la seccion de logs.",
            "Relaciona el error con el componente afectado: disco, red, controlador, servicio o aplicacion.",
            "Aplica la correccion del componente y vuelve a generar el PDF para comparar resultados.",
        ]
    if "dns" in title or "resolucion" in title:
        return [
            "Comprueba que el equipo tenga internet y que no dependa de una VPN o proxy desconectado.",
            "Cambia temporalmente a DNS conocidos o reinicia el router si otros sitios tampoco resuelven.",
            "Repite el diagnostico y confirma que el estado de DNS aparezca correcto.",
        ]
    return [
        "Conserva este reporte como linea base del estado actual.",
        "Mantente atento a cambios de rendimiento, errores de arranque o fallos repetidos.",
        "Ejecuta un nuevo diagnostico despues de instalar actualizaciones o hacer mantenimiento.",
    ]


def general_recommendations(diagnostic):
    recommendations = [
        ("Mantener respaldos recientes", "Reduce el riesgo ante fallos de disco, errores de sistema o cambios accidentales."),
        ("Instalar actualizaciones pendientes", "Corrige fallos conocidos de seguridad, controladores y estabilidad."),
        ("Revisar programas de inicio", "Mejora el arranque y reduce consumo constante de RAM y CPU."),
        ("Limpiar temporales cada mes", "Evita que el disco llegue a niveles que bloqueen actualizaciones o apps."),
    ]
    if not diagnostic["network"]["dns"]["ok"]:
        recommendations.insert(0, ("Validar red antes de actualizar", "Sin DNS confiable pueden fallar descargas, licencias y repositorios."))
    if diagnostic["memory"]["virtual"]["percent"] >= 70:
        recommendations.insert(0, ("Monitorear memoria durante uso real", "La RAM esta elevada y puede causar lentitud si el patron se repite."))
    return recommendations[:6]


def primary_partition(diagnostic):
    partitions = diagnostic["disk"].get("partitions", [])
    if not partitions:
        return {"mountpoint": "No disponible", "total_gb": 0, "free_gb": 0, "percent": 0}
    return max(partitions, key=lambda item: item.get("total_gb") or 0)


def disk_detail(partition):
    return f"{partition.get('mountpoint')} - {partition.get('free_gb')} GB libres de {partition.get('total_gb')} GB"


def dict_rows(data):
    return [(key, format_value(value)) for key, value in data.items()]


def format_value(value):
    if isinstance(value, (list, tuple)):
        return ", ".join(format_value(item) for item in value)
    if isinstance(value, dict):
        return ", ".join(f"{key}={format_value(item)}" for key, item in value.items())
    if value is None:
        return "No disponible"
    return str(value)


def escape(value):
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
