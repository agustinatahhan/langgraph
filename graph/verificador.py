from typing import TypedDict
from langgraph.graph import StateGraph, END
from tools.gde_tools import consultar_expediente, obtener_documentos
from utils.clasificador import clasificar_lista, buscar_por_subtipo
from utils.yaml_loader import cargar_requisitos, filtrar_por_tipo
from config.settings import MODEL_PROVIDER, MODEL_NAME
from utils.tramite import analizar_tramite

# ============ MODELO ============

if MODEL_PROVIDER == "openai":
    from langchain_openai import ChatOpenAI
    llm = ChatOpenAI(model=MODEL_NAME, temperature=0)
elif MODEL_PROVIDER == "ollama":
    from langchain_ollama import ChatOllama
    llm = ChatOllama(model=MODEL_NAME, temperature=0)


# ============ ESTADO ============

class EstadoVerificacion(TypedDict):
    # Entrada
    nro_expediente: str

    # Datos del expediente
    info_expediente: dict
    documentos: list

    # Requisitos cargados del YAML
    requisitos: list

    # Resultados — una lista de dicts con el resultado de cada requisito
    resultados: list

    # Informe final
    informe: str
    
# ============ NODO 1 — Cargar expediente ============

def nodo_cargar_expediente(estado: EstadoVerificacion) -> dict:
    """
    Obtiene la info general del expediente y su lista de documentos.
    """
    print(f"\n📋 Consultando expediente {estado['nro_expediente']}...")

    try:
        info = consultar_expediente(estado["nro_expediente"])
        print(f"✅ {info.get('descripcion', 'Sin descripción')}")
    except Exception as e:
        print(f"❌ Error consultando expediente: {e}")
        info = {}

    try:
        docs_raw = obtener_documentos(estado["nro_expediente"])
        docs = clasificar_lista(docs_raw)
        print(f"✅ {len(docs)} documentos encontrados")
    except Exception as e:
        print(f"❌ Error obteniendo documentos: {e}")
        docs = []

    return {
        "info_expediente": info,
        "documentos": docs
    }


# ============ NODO 2 — Cargar requisitos ============

def nodo_cargar_requisitos(estado: EstadoVerificacion) -> dict:
    """
    Lee el YAML y carga los 24 requisitos activos.
    """
    print(f"\n📖 Cargando requisitos normativos...")

    requisitos = cargar_requisitos()
    print(f"✅ {len(requisitos)} requisitos cargados")

    return {"requisitos": requisitos}


# ============ NODO 3 — Verificar documentos ============

def nodo_verificar_documentos(estado: EstadoVerificacion) -> dict:
    """
    Evalúa todos los requisitos de tipo 'tiene_documento_tipo'.
    Solo mira la lista de documentos, sin leer PDFs.
    """
    print(f"\n🔍 Verificando documentos...")

    docs = estado["documentos"]
    requisitos = filtrar_por_tipo(estado["requisitos"], "tiene_documento_tipo")
    resultados = []

    for req in requisitos:
        params = req.get("parametros", {})
        tipo_buscado = params.get("tipo_documento", "")
        alternativos = params.get("alternativos", [])

        # Buscar el tipo principal o cualquier alternativo
        todos_los_tipos = [tipo_buscado] + alternativos
        encontrado = None

        for doc in docs:
            if doc.get("codigo") in todos_los_tipos:
                encontrado = doc
                break

        if encontrado:
            resultados.append({
                "codigo": req["codigo"],
                "descripcion": req["descripcion"],
                "cumple": True,
                "observacion": f"✅ Encontrado: {encontrado['nro_documento']}"
            })
        else:
            tipos_str = ", ".join(todos_los_tipos)
            resultados.append({
                "codigo": req["codigo"],
                "descripcion": req["descripcion"],
                "cumple": False,
                "observacion": f"⚠️  No se encontró documento de tipo: {tipos_str}"
            })

        print(f"  {'✅' if resultados[-1]['cumple'] else '⚠️ '} {req['codigo']}")

    return {"resultados": resultados}


# ============ NODO 4 — Verificar con LLM ============

def nodo_verificar_con_llm(estado: EstadoVerificacion) -> dict:
    """
    Evalúa los requisitos de tipo 'null' usando el LLM.
    Lee el contenido de los documentos relevantes.
    """
    print(f"\n🤖 Verificando con LLM...")

    requisitos = filtrar_por_tipo(estado["requisitos"], "null")
    documentos = estado["documentos"]
    resultados_existentes = estado.get("resultados", [])
    nuevos_resultados = []

    # Armamos un resumen de los documentos disponibles para el LLM
    lista_docs = "\n".join([
        f"- {doc['nro_documento']} | {doc['tipo_documento']} | {doc['referencia']}"
        for doc in documentos
    ])

    for req in requisitos:
        print(f"  🔍 Evaluando: {req['codigo']}")

        prompt = f"""
Estás analizando el expediente {estado['nro_expediente']}.

Documentos incorporados al expediente:
{lista_docs}

Requisito a verificar:
Código: {req['codigo']}
Descripción: {req['descripcion']}

Basándote ÚNICAMENTE en la lista de documentos disponibles, 
¿se cumple este requisito? 

Respondé en este formato exacto:
CUMPLE: SI o NO
OBSERVACION: una sola línea explicando por qué
"""

        try:
            response = llm.invoke(prompt)
            texto = response.content.strip()

            cumple = "CUMPLE: SI" in texto.upper()
            observacion = ""
            for linea in texto.split("\n"):
                if "OBSERVACION:" in linea.upper():
                    observacion = linea.split(":", 1)[1].strip()
                    break

            nuevos_resultados.append({
                "codigo": req["codigo"],
                "descripcion": req["descripcion"],
                "cumple": cumple,
                "observacion": f"{'✅' if cumple else '⚠️ '} {observacion}"
            })
            print(f"  {'✅' if cumple else '⚠️ '} {req['codigo']}")

        except Exception as e:
            nuevos_resultados.append({
                "codigo": req["codigo"],
                "descripcion": req["descripcion"],
                "cumple": False,
                "observacion": f"❌ Error evaluando: {e}"
            })

    return {"resultados": resultados_existentes + nuevos_resultados}


# ============ NODO 5 — Verificar montos ============

def nodo_verificar_montos(estado: EstadoVerificacion) -> dict:
    """
    Evalúa los requisitos de tipo 'monto_menor_a'.
    Por ahora los marca como pendientes hasta tener el monto del expediente.
    """
    print(f"\n💰 Verificando montos...")

    requisitos = filtrar_por_tipo(estado["requisitos"], "monto_menor_a")
    resultados_existentes = estado.get("resultados", [])
    nuevos_resultados = []

    for req in requisitos:
        nuevos_resultados.append({
            "codigo": req["codigo"],
            "descripcion": req["descripcion"],
            "cumple": None,
            "observacion": "⏳ Pendiente — requiere verificar monto y firmante en el F1"
        })
        print(f"  ⏳ {req['codigo']}")

    return {"resultados": resultados_existentes + nuevos_resultados}


# ============ NODO 6 — Generar informe ============
def nodo_generar_informe(estado: EstadoVerificacion) -> dict:
    """
    Genera el informe final en formato Opción B.
    """
    print(f"\n📝 Generando informe...")

    info = estado.get("info_expediente", {})
    resultados = estado.get("resultados", [])

    analisis = analizar_tramite(resultados)

    lineas = []
    lineas.append("=" * 55)
    lineas.append("📄 VERIFICACIÓN DE EXPEDIENTE")
    lineas.append("=" * 55)
    lineas.append(f"Expediente : {estado['nro_expediente']}")

    if info:
        lineas.append(f"Descripción: {info.get('descripcion', 'N/A')}")
        lineas.append(f"Estado GDE : {info.get('estado', 'N/A')}")
        lineas.append(f"Creación   : {info.get('fecha_Creacion', 'N/A')}")

    # ── Hecho Consumado ──
    if analisis["hecho_consumado"]:
        lineas.append("")
        lineas.append("⚠️  HECHO CONSUMADO")
        lineas.append("   Esta compra fue realizada sin autorización previa.")
        lineas.append("   Se incorporó informe justificativo.")

    # ── Trámite completado ──
    if analisis["todos_completados"]:
        lineas.append("")
        lineas.append("🎉 TRÁMITE COMPLETADO")
        lineas.append("   Todos los requisitos están cumplidos.")

    else:
        # ── Pasos completados ──
        if analisis["completados"]:
            lineas.append("")
            lineas.append("✅ COMPLETADO")
            for paso in analisis["completados"]:
                lineas.append(f"   {paso}")

        # ── En curso ──
        if analisis["en_curso"]:
            lineas.append("")
            lineas.append("📍 EN ESTE MOMENTO")
            lineas.append(f"   {analisis['en_curso']['nombre']}")
            for obs in analisis["en_curso"].get("faltantes", []):
                lineas.append(f"   {obs}")

        # ── Falta ──
        if analisis["falta"]:
            lineas.append("")
            lineas.append("⏳ FALTA PARA COMPLETAR")
            paso_actual = None
            for item in analisis["falta"]:
                if item["paso"] != paso_actual:
                    paso_actual = item["paso"]
                    lineas.append(f"   {paso_actual}:")
                lineas.append(f"     {item['observacion']}")

    # ── Requiere atención ──
    if analisis["requiere_atencion"]:
        lineas.append("")
        lineas.append("⚠️  REQUIERE ATENCIÓN")
        for r in analisis["requiere_atencion"]:
            lineas.append(f"   {r['observacion']}")

    # ── Recordatorio F1 ──
    if analisis.get("recordatorio_f1"):
        lineas.append("")
        lineas.append("📎 RECORDATORIO SOBRE EL F1")
        lineas.append("   El F1 fue incorporado correctamente.")
        lineas.append("   Si adjuntaste archivos dentro del F1,")
        lineas.append("   recordá que no son visibles para los demás")
        lineas.append("   participantes del trámite.")
        lineas.append("   Se recomienda incorporarlos también como")
        lineas.append("   documentos separados en el expediente.")

    lineas.append("")
    lineas.append("─" * 55)
    lineas.append("Este informe es orientativo.")
    lineas.append("La decisión final corresponde al funcionario competente.")
    lineas.append("=" * 55)

    informe = "\n".join(lineas)
    return {"informe": informe}
  
# ============ GRAFO ============

def construir_verificador():
    grafo = StateGraph(EstadoVerificacion)

    grafo.add_node("cargar_expediente",   nodo_cargar_expediente)
    grafo.add_node("cargar_requisitos",   nodo_cargar_requisitos)
    grafo.add_node("verificar_documentos", nodo_verificar_documentos)
    grafo.add_node("verificar_con_llm",   nodo_verificar_con_llm)
    grafo.add_node("verificar_montos",    nodo_verificar_montos)
    grafo.add_node("generar_informe",     nodo_generar_informe)

    grafo.set_entry_point("cargar_expediente")

    grafo.add_edge("cargar_expediente",    "cargar_requisitos")
    grafo.add_edge("cargar_requisitos",    "verificar_documentos")
    grafo.add_edge("verificar_documentos", "verificar_con_llm")
    grafo.add_edge("verificar_con_llm",    "verificar_montos")
    grafo.add_edge("verificar_montos",     "generar_informe")
    grafo.add_edge("generar_informe",       END)

    return grafo.compile()


verificador = construir_verificador()