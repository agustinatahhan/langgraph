import yaml
from pathlib import Path

YAML_PATH = Path("normativa/compra-directa-v1.yaml") 


def cargar_requisitos() -> list[dict]:
    """
    Lee el archivo YAML y devuelve la lista de requisitos
    ordenada por el campo 'orden'.
    """
    if not YAML_PATH.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {YAML_PATH}")

    with open(YAML_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    requisitos = data.get("requisitos", [])

    # Solo devuelve los requisitos activos
    activos = [r for r in requisitos if r.get("activo", True)]

    # Ordena por el campo orden
    activos.sort(key=lambda x: x.get("orden", 0))

    return activos


def filtrar_por_tipo(requisitos: list[dict], tipo: str) -> list[dict]:
    """
    Filtra requisitos por tipo.
    Tipos posibles: "tiene_documento_tipo", "null", "monto_menor_a"
    """
    if tipo == "null":
        return [r for r in requisitos if r.get("tipo") is None]
    return [r for r in requisitos if r.get("tipo") == tipo]


