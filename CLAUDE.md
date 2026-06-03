# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

CLI tool that verifies Argentine government expedientes ("Compra Directa" / direct-purchase procedures) against a normative checklist. It pulls an expediente's metadata and document list from the **GDE** API (Gestión Documental Electrónica, Provincia de Santa del Estero), checks each document/requirement against rules defined in a YAML file, and prints an advisory report. The system never issues verdicts — every requirement has `severidad: recomendacion`; the final decision belongs to the human funcionario. Code, comments, and output are in Spanish.

## Commands

The repo has no `requirements.txt`. Dependencies are installed in the local `.venv`:

```powershell
# Run the verifier (prompts for an expediente number on stdin)
.venv\Scripts\python.exe main.py

# Reinstall deps into the venv if needed
.venv\Scripts\python.exe -m pip install langgraph langchain langchain-openai langchain-ollama python-dotenv pyyaml requests
```

There are no tests, linters, or build steps configured.

## Configuration

All config comes from `.env` (loaded in [config/settings.py](config/settings.py)). `GDE_EMAIL` and `GDE_PASSWORD` are **required** — settings raises `ValueError` at import if either is missing. Model is selected by `MODEL_PROVIDER` (`openai` | `ollama`) + `MODEL_NAME`; the provider switch happens at import time in [graph/verificador.py:11-16](graph/verificador.py#L11-L16).

## Architecture

The core is a **linear LangGraph `StateGraph`** in [graph/verificador.py](graph/verificador.py), compiled to the module-level `verificador` object that `main.py` invokes. State is the `EstadoVerificacion` TypedDict; each node returns a partial dict that gets merged into state. The six nodes run in fixed sequence:

1. `cargar_expediente` — fetch metadata + document list from GDE, classify docs
2. `cargar_requisitos` — load active requirements from the YAML
3. `verificar_documentos` — evaluate `tiene_documento_tipo` requirements (presence check against the doc list)
4. `verificar_con_llm` — evaluate `null`-typed requirements by prompting the LLM with the document summary
5. `verificar_montos` — `monto_menor_a` requirements (currently stubbed → marked `cumple: None` / pending, since amounts aren't yet parsed from the F1)
6. `generar_informe` — assemble the final text report

Nodes 3–5 each append to `estado["resultados"]`; the `cumple` field is `True`/`False`/`None` (pending), which drives the report's three sections.

### The requirement-type dispatch

This is the key design idea spanning multiple files. Each requirement in the YAML has a `tipo` that determines **which node evaluates it**:

- `tiene_documento_tipo` → node 3, pure presence check. `parametros.tipo_documento` plus optional `parametros.alternativos` list the acceptable GDE acronyms.
- `null` (YAML null, not the string) → node 4, LLM judgment.
- `monto_menor_a` → node 5, amount-based authorizer check (Decreto 3007/2023 tramos). Not yet implemented.

[utils/yaml_loader.py](utils/yaml_loader.py) loads requirements where `activo: true`, sorts by `orden`, and `filtrar_por_tipo` does the dispatch filtering (note its special-case: `"null"` filters for `tipo is None`).

### GDE API client

The real client lives in [tools/gde_tools.py](tools/gde_tools.py) (**not** the empty `api/gde_client.py` and `graph/agent.py` stubs — ignore those). It holds a module-global `_token`, lazily logs in on first use, and `_llamar_api` auto-retries once on HTTP 401 by clearing the token and re-authenticating. Public functions: `consultar_expediente`, `obtener_documentos`, `obtener_pdf_base64`. Each checks `data["success"]` and raises on failure.

### Document classification

[utils/clasificador.py](utils/clasificador.py) maps raw GDE document strings (e.g. `"F1 - Formulario 1"`) to a canonical `{codigo, tipo, subtipo}` via the `TIPOS_DOCUMENTO` table. `clasificar_lista` enriches and sorts docs oldest-first by `fecha_asociacion`. When matching `tiene_documento_tipo` requirements, node 3 compares `doc["codigo"]` against the requirement's acronyms.

> Note: some YAML acronyms (`CCOO`, `FACTU`, `INARC`, `PRI`, `PR`, `PRFC`) are not in `TIPOS_DOCUMENTO`. Unknown codes fall through to `{tipo: <codigo>, subtipo: "desconocido"}` — presence matching still works because it compares the extracted `codigo` directly.

## Normative rules

[normativa/compra-directa-v1.yaml](normativa/compra-directa-v1.yaml) is the single source of truth for what gets checked — 24 requirements grouped into 8 sections of the purchase procedure. Editing checks means editing this YAML (add/disable via `activo`, reorder via `orden`), not the graph code. The file's header comment documents all requirement `tipo` values, including `tiene_firma_de_rol` which is defined but not yet handled by any node.
