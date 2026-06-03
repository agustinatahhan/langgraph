import requests
from config.settings import GDE_BASE_URL, GDE_EMAIL, GDE_PASSWORD

# Variable global que guarda el token activo
_token: str | None = None


def _login() -> str:
    """
    Hace login en la API del GDE y devuelve el token JWT.
    Se llama automáticamente cuando no hay token o expiró.
    """
    response = requests.post(
        f"{GDE_BASE_URL}/api/cuentas/login",
        json={
            "Email": GDE_EMAIL,
            "Password": GDE_PASSWORD
        },
        timeout=30
    )
    response.raise_for_status()
    data = response.json()
    return data["token"]


def _get_token() -> str:
    """
    Devuelve el token activo. Si no hay uno, hace login primero.
    """
    global _token
    if not _token:
        print("🔐 Iniciando sesión en la API del GDE...")
        _token = _login()
        print("✅ Login exitoso")
    return _token


def _get_headers() -> dict:
    """
    Devuelve los headers con el token para cada request.
    """
    return {
        "Authorization": f"bearer {_get_token()}"
    }


def _llamar_api(url: str, params: dict = None) -> dict:
    """
    Hace un GET a la API del GDE.
    Si el token expiró, hace login de nuevo y reintenta.
    """
    global _token

    try:
        response = requests.get(
            url,
            headers=_get_headers(),
            params=params,
            timeout=30
        )

        # Si el token expiró la API devuelve 401
        if response.status_code == 401:
            print("⚠️  Token expirado. Renovando...")
            _token = None
            response = requests.get(
                url,
                headers=_get_headers(),
                params=params,
                timeout=30
            )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.ConnectionError:
        raise ConnectionError("No se puede conectar con la API del GDE.")
    except requests.exceptions.Timeout:
        raise TimeoutError("La API del GDE tardó demasiado en responder.")


def consultar_expediente(nro_expediente: str) -> dict:
    """
    Obtiene la información general de un expediente.

    Devuelve:
        {
            "estado": "Tramitación",
            "descripcion": "COMPRA DE INSUMOS",
            "reparticion_iniciadora": "MJDH",
            "fecha_creacion": "2026-04-24T10:15:51"
        }
    """
    data = _llamar_api(
        f"{GDE_BASE_URL}/api/consultas/consultarEE",
        params={"nroEE": nro_expediente}
    )

    if not data.get("success"):
        raise ValueError(f"Expediente no encontrado: {nro_expediente}")

    return data["data"]


def obtener_documentos(nro_expediente: str) -> list[dict]:
    """
    Obtiene la lista de documentos de un expediente.

    Devuelve lista de documentos con:
        nro_documento, tipo_documento, referencia, fechas
    """
    data = _llamar_api(
        f"{GDE_BASE_URL}/api/consultas/ConsultarEE_listaDocumentosOficiales_Async",
        params={"nro_EE": nro_expediente}
    )

    if not data.get("success"):
        raise ValueError(f"No se pudieron obtener documentos de: {nro_expediente}")

    return data["data"]


def obtener_pdf_base64(nro_documento: str) -> str:
    """
    Descarga un documento PDF en formato Base64.
    Solo se usa cuando necesitamos leer el contenido de un PDF específico.

    Devuelve el string Base64 del PDF.
    """
    data = _llamar_api(
        f"{GDE_BASE_URL}/api/consultas/ConsultarDocumentoAsync",
        params={
            "nrodoc": nro_documento,
            "user": "ADMIN"
        }
    )

    if not data.get("success"):
        raise ValueError(f"No se pudo obtener el documento: {nro_documento}")

    return data["data"]