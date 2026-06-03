from graph.verificador import verificador


def main():
    print("\n" + "=" * 55)
    print("📄 VERIFICADOR DE EXPEDIENTES")
    print("=" * 55)

    nro_expediente = input("\nIngresá el número de expediente: ").strip()

    if not nro_expediente:
        print("❌ Número de expediente vacío.")
        return

    print(f"\n🚀 Iniciando verificación de {nro_expediente}...\n")

    resultado = verificador.invoke({
        "nro_expediente": nro_expediente,
        "info_expediente": {},
        "documentos": [],
        "requisitos": [],
        "resultados": [],
        "informe": ""
    })

    print("\n")
    print(resultado["informe"])


if __name__ == "__main__":
    main()