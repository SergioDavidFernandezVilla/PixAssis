"""
Selector de formatos con manejo correcto de async
"""
from system_RAG.ingest.pdf.pdf_ingest import PDFIngestion
from system_RAG.ingest.web.web_ingest import WEBIngestion


async def select_formats_to_ingestion(num_label):
    """
    Selecciona el formato deseado para el dataset a usar
    
    Args:
        num_label: Número de etiqueta del dataset
        
    Returns:
        Metadata de las fuentes generadas o None si se cancela
    """
    
    formats_dataset = {
        '1': {
            'name': '🌐 Web (URLs)',
            'handler': WEBIngestion.generate_dataset_from_web,  # ← Sin lambda, sin ()
            'description': 'Extrae contenido de páginas web'
        },
        '2': {
            'name': '📄 PDF',
            'handler': PDFIngestion.generate_dataset_from_pdf,  # ← Sin lambda, sin ()
            'description': 'Procesa documentos PDF'
        }
    }

    print("\n" + "=" * 60)
    print(f"📊 Selecciona el formato para el dataset #{num_label}")
    print("=" * 60)

    for key, fmt in formats_dataset.items():
        print(f"  {key}. {fmt['name']}")
        print(f"     {fmt['description']}\n")

    print("  0. Cancelar")
    print("=" * 60 + "\n")

    choice = input("💬 Elige el formato que desea para la ingestion: ").strip()

    if choice == '0':
        print("❌ Operación cancelada.")
        return None

    if choice not in formats_dataset:
        print("⚠️ Opción inválida")
        return None

    selected = formats_dataset[choice]
    print(f"\n✅ Seleccionado: {selected['name']}")

    # CRÍTICO: Hacer await del handler async
    result = await selected['handler']()  # ← await aquí
    
    return result