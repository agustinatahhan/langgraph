# Mapa de códigos de tipo_documento de la API del GDE
# a tipos canónicos del sistema
TIPOS_DOCUMENTO = {
    "CAREX": {"tipo": "PV",    "subtipo": "caratula"},
    "F1":    {"tipo": "DOCFI", "subtipo": "f1"},
    "AF":    {"tipo": "DOCFI", "subtipo": "afectacion_preventiva"},
    "CF":    {"tipo": "CE",    "subtipo": "conducta_fiscal"},
    "RUPSE": {"tipo": "CE",    "subtipo": "rupse"},
    "FAC":   {"tipo": "DOCFI", "subtipo": "factura"},
    "DISPO": {"tipo": "DI",    "subtipo": "disposicion"},
    "COPRE": {"tipo": "DOCFI", "subtipo": "presupuesto"},
    "COMPR": {"tipo": "DOCFI", "subtipo": "comprobante"},
    "COPDI": {"tipo": "DOCFI", "subtipo": "copia_digitalizada"},
    "F931":  {"tipo": "DOCFI", "subtipo": "f931"},
    "ORPAR": {"tipo": "DOCFI", "subtipo": "orden_de_pago"},
    "NONC":  {"tipo": "NO",    "subtipo": "nota_no_comunicable"},
    "PV":    {"tipo": "PV",    "subtipo": "pase_vista"},
    "NO":    {"tipo": "NO",    "subtipo": "nota"},
    "CE":    {"tipo": "CE",    "subtipo": "certificado"},
    "RS":    {"tipo": "RS",    "subtipo": "resolucion"},
    "REMIT": {"tipo": "REMIT", "subtipo": "remito"},
}


def extraer_codigo(tipo_documento: str) -> str:
    """
    Extrae el código del campo tipo_documento de la API.
    
    Ejemplo:
        "F1 - Formulario 1"  →  "F1"
        "CF - Conducta Fiscal"  →  "CF"
        "PV - Doc Providencia"  →  "PV"
    """
    return tipo_documento.split(" - ")[0].strip()


def clasificar_documento(doc: dict) -> dict:
    """
    Toma un documento de la API del GDE y lo enriquece
    con tipo y subtipo canónicos.

    Entrada (de la API):
        {
            "fecha_creacion": "2026-04-29T11:27:12",
            "fecha_asociacion": "2026-04-29T11:28:08",
            "nro_documento": "DOCFI-2026-01843715-GDESDE-SCE#MJDH",
            "tipo_documento": "F1 - Formulario 1",
            "referencia": "Formulario1"
        }

    Salida:
        {
            ...mismo documento...,
            "codigo": "F1",
            "tipo": "DOCFI",
            "subtipo": "f1"
        }
    """
    codigo = extraer_codigo(doc["tipo_documento"])
    info = TIPOS_DOCUMENTO.get(codigo, {
        "tipo": codigo,
        "subtipo": "desconocido"
    })

    return {
        **doc,
        "codigo": codigo,
        "tipo": info["tipo"],
        "subtipo": info["subtipo"]
    }


def clasificar_lista(documentos: list[dict]) -> list[dict]:
    """
    Clasifica una lista completa de documentos de la API.
    Los ordena de más viejo a más nuevo por fecha_asociacion.
    """
    clasificados = [clasificar_documento(doc) for doc in documentos]

    clasificados.sort(key=lambda x: x["fecha_asociacion"])

    return clasificados


def buscar_por_subtipo(documentos: list[dict], subtipo: str) -> list[dict]:
    """
    Filtra documentos por subtipo.
    Ejemplo: buscar_por_subtipo(documentos, "factura")
    """
    return [doc for doc in documentos if doc["subtipo"] == subtipo]


def buscar_por_tipo(documentos: list[dict], tipo: str) -> list[dict]:
    """
    Filtra documentos por tipo canónico.
    Ejemplo: buscar_por_tipo(documentos, "CE")
    """
    return [doc for doc in documentos if doc["tipo"] == tipo]

