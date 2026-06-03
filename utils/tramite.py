# Orden lógico de los requisitos en el trámite normal
# Cada paso tiene un nombre visible y los códigos de requisitos que lo componen
PASOS_TRAMITE = [
    {
        "nombre": "Inicio del expediente",
        "codigos": [
            "NOTA_JUSTIFICATIVA_PRESENTE",
            "COTIZACIONES_PRESENTES",
        ]
    },
    {
        "nombre": "Formulario F1",
        "codigos": [
            "F1_PRESENTE",
            "F1_ARCHIVOS_DE_TRABAJO_ADJUNTOS",
            "F1_TIPO_CONTRATACION_DIRECTA",
            "F1_GOBERNADOR_NO_MARCADO",
            "F1_PARTIDAS_SUMAN_COSTO_TOTAL",
            "F1_SUBTOTALES_SUMAN_TOTAL",
            "F1_AUTORIZANTE_SEGUN_MONTO",
            "F1_REVISOR_SEGUN_MONTO_Y_AREA",
        ]
    },
    {
        "nombre": "Afectación preventiva",
        "codigos": [
            "AFECTACION_PREVENTIVA_REMITIDA",
        ]
    },
    {
        "nombre": "Documentación del proveedor",
        "codigos": [
            "FACTURA_PRESENTE",
            "VERIFICACION_ARCA_PRESENTE",
            "CONSTANCIA_AFIP_PRESENTE",
            "CONDUCTA_FISCAL_PRESENTE",
            "RUPSE_DOC_PROVEEDOR_PRESENTE",
            "RUPSE_ACOMPANIA_COTIZACION",
            "RUPSE_UNIFICADO_EN_UN_ARCHIVO",
        ]
    },
    {
        "nombre": "Recepción de bienes o servicios",
        "codigos": [
            "RECEPCION_PRESENTE",
        ]
    },
    {
        "nombre": "Acto aprobatorio",
        "codigos": [
            "ACTO_ADMINISTRATIVO_FIRMANTE_SEGUN_MONTO",
        ]
    },
]

# Requisitos opcionales — solo aplican en casos especiales
REQUISITOS_OPCIONALES = [
    "BIENES_CAPITAL_PLANILLA_ABC",
    "AUTOMOTORES_PLANILLA_CGVA",
    "HECHOS_CONSUMADOS_INFORME_JUSTIFICATIVO",
    "EJERCICIO_VENCIDO_INFORMES_DCTO_133_2009",
]

# Requisitos que verifican el contenido INTERNO del F1
# Si el F1 está presente pero estos no se pueden verificar
# se muestra un recordatorio en vez de advertencias individuales
REQUISITOS_INTERNOS_F1 = [
    "F1_ARCHIVOS_DE_TRABAJO_ADJUNTOS",
    "F1_TIPO_CONTRATACION_DIRECTA",
    "F1_GOBERNADOR_NO_MARCADO",
    "F1_PARTIDAS_SUMAN_COSTO_TOTAL",
    "F1_SUBTOTALES_SUMAN_TOTAL",
    "F1_REVISOR_SEGUN_MONTO_Y_AREA",
]


def hay_f1_presente(resultados: list[dict]) -> bool:
    """
    Verifica si el F1 está incorporado al expediente.
    """
    resultado = obtener_resultado(resultados, "F1_PRESENTE")
    return resultado is not None and resultado.get("cumple") is True


def mostrar_recordatorio_f1(resultados: list[dict]) -> bool:
    """
    Devuelve True si el F1 está presente pero sus requisitos
    internos no se pueden verificar.
    Eso significa que los archivos están embebidos adentro del F1.
    """
    if not hay_f1_presente(resultados):
        return False

    # Si el F1 está presente y algún requisito interno no se cumple
    # mostramos el recordatorio en vez de las advertencias individuales
    for codigo in REQUISITOS_INTERNOS_F1:
        resultado = obtener_resultado(resultados, codigo)
        if resultado and resultado.get("cumple") is False:
            return True

    return False

# Código que identifica un Hecho Consumado
CODIGO_HECHO_CONSUMADO = "HECHOS_CONSUMADOS_INFORME_JUSTIFICATIVO"


def es_hecho_consumado(resultados: list[dict]) -> bool:
    """
    Detecta si el expediente es un Hecho Consumado.
    Lo es si el requisito de informe justificativo está cumplido.
    """
    for r in resultados:
        if r["codigo"] == CODIGO_HECHO_CONSUMADO and r.get("cumple"):
            return True
    return False


def obtener_resultado(resultados: list[dict], codigo: str) -> dict | None:
    """
    Busca el resultado de un requisito específico por su código.
    """
    for r in resultados:
        if r["codigo"] == codigo:
            return r
    return None


def analizar_tramite(resultados: list[dict]) -> dict:
    """
    Analiza los resultados y determina:
    - Qué pasos están completados
    - En qué paso está el trámite ahora
    - Qué falta para completarlo
    - Si es un Hecho Consumado
    """
    hecho_consumado = es_hecho_consumado(resultados)
    mostrar_recordatorio = mostrar_recordatorio_f1(resultados)

    completados = []
    en_curso = None
    falta = []
    requiere_atencion = []

    for paso in PASOS_TRAMITE:
        nombre = paso["nombre"]
        codigos = paso["codigos"]

        cumplidos_paso = []
        no_cumplidos_paso = []
        pendientes_paso = []

        for codigo in codigos:
            resultado = obtener_resultado(resultados, codigo)
            if not resultado:
                continue

            # Si el F1 está presente y este es un requisito interno
            # lo ignoramos — se va a mostrar como recordatorio
            if mostrar_recordatorio and codigo in REQUISITOS_INTERNOS_F1:
                continue

            if resultado.get("cumple") is True:
                cumplidos_paso.append(resultado)
            elif resultado.get("cumple") is False:
                no_cumplidos_paso.append(resultado)
            else:
                pendientes_paso.append(resultado)

        # Si todos los requisitos del paso están cumplidos → completado
        if no_cumplidos_paso == [] and pendientes_paso == [] and cumplidos_paso:
            completados.append(nombre)

        # Si hay algunos cumplidos y algunos no → en curso
        elif cumplidos_paso and (no_cumplidos_paso or pendientes_paso):
            if not en_curso:
                en_curso = {
                    "nombre": nombre,
                    "faltantes": [
                        r["observacion"] for r in no_cumplidos_paso
                    ]
                }

        # Si ninguno está cumplido y todavía no encontramos el paso en curso
        elif not cumplidos_paso and not en_curso:
            if completados:
                en_curso = {
                    "nombre": nombre,
                    "faltantes": [
                        r["observacion"] for r in no_cumplidos_paso
                    ]
                }

        # Los pasos después del en_curso van a "falta"
        elif en_curso:
            for r in no_cumplidos_paso:
                falta.append({
                    "paso": nombre,
                    "observacion": r["observacion"],
                    "codigo": r["codigo"]
                })

    # Verificar requisitos opcionales que no están cumplidos
    for codigo in REQUISITOS_OPCIONALES:
        if codigo == CODIGO_HECHO_CONSUMADO:
            continue
        resultado = obtener_resultado(resultados, codigo)
        if resultado and resultado.get("cumple") is False:
            requiere_atencion.append(resultado)

    todos_completados = len(completados) == len(PASOS_TRAMITE)

    return {
        "hecho_consumado": hecho_consumado,
        "completados": completados,
        "en_curso": en_curso,
        "falta": falta,
        "requiere_atencion": requiere_atencion,
        "todos_completados": todos_completados,
        "recordatorio_f1": mostrar_recordatorio_f1(resultados),
    }