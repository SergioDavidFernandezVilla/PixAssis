"""
Selector avanzado de fuentes con filtros y opciones
"""
import json
from datetime import datetime
from system_RAG.utils.functions.datasets.source_index.func_source_index import SourceIndexManager

def selected_source():
    """
    Selecciona la fuente que desea usar con opciones avanzadas
    
    Returns:
        Lista de fuentes seleccionadas o [] si se cancela
    """
    
    # Cargar todas las fuentes disponibles
    all_sources = SourceIndexManager.load_all_sources()
    
    if not all_sources:
        print("\n⚠️ No hay fuentes disponibles")
        print("   Usa el comando 'agregar' para crear nuevas fuentes\n")
        return []
    
    while True:
        print("\n" + "="*70)
        print("📚 SELECTOR DE FUENTES")
        print("="*70)
        print(f"Total disponibles: {len(all_sources)} fuentes\n")
        
        print("Opciones de filtrado:")
        print("  1. Ver todas las fuentes")
        print("  2. Filtrar por tipo (web/pdf/python)")
        print("  3. Filtrar por fecha")
        print("  4. Buscar por palabra clave")
        print("  0. Cancelar")
        print("="*70 + "\n")
        
        filter_choice = input("💬 Selecciona una opción: ").strip()
        
        if filter_choice == '0':
            print("❌ Operación cancelada")
            return []
        
        # Aplicar filtros
        filtered_sources = all_sources.copy()
        
        if filter_choice == '2':
            filtered_sources = _filter_by_type(all_sources)
        elif filter_choice == '3':
            filtered_sources = _filter_by_date(all_sources)
        elif filter_choice == '4':
            filtered_sources = _filter_by_keyword(all_sources)
        elif filter_choice != '1':
            print("⚠️ Opción inválida\n")
            continue
        
        if not filtered_sources:
            print("\n⚠️ No se encontraron fuentes con ese filtro")
            retry = input("¿Intentar otro filtro? (s/n): ").strip().lower()
            if retry != 's':
                return []
            continue
        
        # Mostrar fuentes filtradas
        selected = _display_and_select_sources(filtered_sources)
        
        if selected is not None:
            return selected
        
        # Si el usuario cancela la selección, volver al menú de filtros


def _filter_by_type(sources):
    """Filtra fuentes por tipo"""
    print("\n📂 Tipos disponibles:")
    
    # Contar tipos
    type_counts = {}
    for source in sources:
        stype = source.get('source', 'unknown')
        type_counts[stype] = type_counts.get(stype, 0) + 1
    
    # Mostrar tipos
    type_list = list(type_counts.keys())
    for i, stype in enumerate(type_list, 1):
        icon = {'web': '🌐', 'pdf': '📄', 'python': '🐍', 'python_directory': '📂'}.get(stype, '📦')
        print(f"  {i}. {icon} {stype.upper()} ({type_counts[stype]} fuentes)")
    
    choice = input("\n💬 Selecciona tipo (número): ").strip()
    
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(type_list):
            selected_type = type_list[idx]
            filtered = [s for s in sources if s.get('source') == selected_type]
            print(f"✅ Filtrado: {len(filtered)} fuentes de tipo {selected_type}")
            return filtered
    except ValueError:
        pass
    
    print("⚠️ Selección inválida")
    return sources


def _filter_by_date(sources):
    """Filtra fuentes por rango de fechas"""
    print("\n📅 Filtro por fecha:")
    print("  1. Últimas 24 horas")
    print("  2. Última semana")
    print("  3. Último mes")
    print("  4. Rango personalizado")
    
    choice = input("\n💬 Selecciona opción: ").strip()
    
    from datetime import timedelta
    now = datetime.now()
    
    if choice == '1':
        cutoff = now - timedelta(days=1)
    elif choice == '2':
        cutoff = now - timedelta(weeks=1)
    elif choice == '3':
        cutoff = now - timedelta(days=30)
    elif choice == '4':
        days = input("Días hacia atrás: ").strip()
        try:
            cutoff = now - timedelta(days=int(days))
        except ValueError:
            print("⚠️ Número inválido")
            return sources
    else:
        print("⚠️ Opción inválida")
        return sources
    
    # Filtrar por fecha
    filtered = []
    for source in sources:
        ingested_at = source.get('ingested_at', '')
        try:
            # Formato: YYYYMMDD_HHMMSS
            source_date = datetime.strptime(ingested_at, "%Y%m%d_%H%M%S")
            if source_date >= cutoff:
                filtered.append(source)
        except:
            continue
    
    print(f"✅ Encontradas {len(filtered)} fuentes desde {cutoff.strftime('%Y-%m-%d')}")
    return filtered


def _filter_by_keyword(sources):
    """Filtra fuentes por palabra clave"""
    keyword = input("\n🔍 Palabra clave (URL, nombre, dominio): ").strip().lower()
    
    if not keyword:
        return sources
    
    filtered = []
    for source in sources:
        # Buscar en múltiples campos
        searchable = ' '.join([
            str(source.get('url', '')),
            str(source.get('file', '')),
            str(source.get('directory', '')),
            str(source.get('domain', '')),
            str(source.get('name', '')),
            str(source.get('source_id', ''))
        ]).lower()
        
        if keyword in searchable:
            filtered.append(source)
    
    print(f"✅ Encontradas {len(filtered)} fuentes con '{keyword}'")
    return filtered


def _display_and_select_sources(sources):
    """
    Muestra fuentes y permite seleccionar
    
    Returns:
        Lista de fuentes seleccionadas o None si se cancela
    """
    print("\n" + "="*70)
    print("📚 FUENTES DISPONIBLES")
    print("="*70)
    
    for i, source in enumerate(sources, 1):
        source_type = source.get('source', 'unknown')
        icon = {'web': '🌐', 'pdf': '📄', 'python': '🐍', 'python_directory': '📂'}.get(source_type, '📦')
        
        # Nombre/identificador de la fuente
        if source_type == 'web':
            name = source.get('domain', source.get('url', 'Unknown'))
        elif source_type in ['pdf', 'python', 'python_directory']:
            name = source.get('name', source.get('file', 'Unknown'))
        else:
            name = source.get('source_id', 'Unknown')
        
        doc_count = source.get('doc_count', 0)
        ingested_at = source.get('ingested_at', 'N/A')
        
        print(f"\n{i}. {icon} [{source_type.upper()}] {name}")
        print(f"   📄 Documentos: {doc_count}")
        
        # Info adicional según tipo
        if 'url' in source:
            print(f"   🔗 URL: {source['url']}")
        elif 'file' in source:
            print(f"   📂 Archivo: {source['file']}")
        elif 'directory' in source:
            print(f"   📁 Directorio: {source['directory']}")
            if 'files_processed' in source:
                print(f"   🗂️ Archivos: {source['files_processed']}")
        
        print(f"   📅 Fecha: {ingested_at}")
        
        # Advertencia si hay errores
        if source.get('status') == 'failed':
            print(f"   ⚠️ ERROR: {source.get('error', 'Unknown error')}")
    
    print("\n" + "="*70)
    print("\nOpciones de selección:")
    print("  • 'todas'     - Usar todas las fuentes mostradas")
    print("  • '1,3,5'     - Fuentes específicas (por número)")
    print("  • '1-5'       - Rango de fuentes")
    print("  • 'invertir'  - Invertir última selección")
    print("  • 'salir'     - Cancelar")
    print("="*70)
    
    while True:
        selection = input("\n💬 Tu selección: ").strip().lower()
        
        if selection == 'salir':
            return None
        
        if selection == 'todas':
            # Filtrar fuentes exitosas
            selected = [s for s in sources if s.get('status') != 'failed']
            print(f"\n✅ Seleccionadas {len(selected)} fuentes (excluyendo fallidas)")
            return selected
        
        if selection == 'invertir':
            print("⚠️ Función 'invertir' requiere una selección previa")
            continue
        
        try:
            # Parsear selección
            selected_indices = _parse_selection(selection, len(sources))
            
            if not selected_indices:
                print("⚠️ Selección inválida. Ejemplos: '1,3,5' o '1-5' o 'todas'")
                continue
            
            selected = [sources[i] for i in selected_indices]
            
            # Confirmar selección
            print(f"\n📋 Has seleccionado {len(selected)} fuentes:")
            for s in selected:
                stype = s.get('source', 'unknown')
                name = s.get('domain', s.get('name', s.get('source_id', 'Unknown')))
                print(f"  • [{stype.upper()}] {name}")
            
            confirm = input("\n¿Confirmar selección? (s/n): ").strip().lower()
            
            if confirm == 's':
                return selected
            else:
                print("Selección cancelada. Intenta de nuevo.")
                continue
                
        except Exception as e:
            print(f"⚠️ Error en selección: {e}")
            continue


def _parse_selection(selection: str, max_index: int):
    """
    Parsea la selección del usuario
    
    Args:
        selection: String como "1,3,5" o "1-5"
        max_index: Índice máximo válido
        
    Returns:
        Lista de índices (0-based) o []
    """
    indices = set()
    
    # Dividir por comas
    parts = selection.split(',')
    
    for part in parts:
        part = part.strip()
        
        # Rango (ej: "1-5")
        if '-' in part:
            try:
                start, end = part.split('-')
                start_idx = int(start.strip()) - 1
                end_idx = int(end.strip()) - 1
                
                if 0 <= start_idx <= end_idx < max_index:
                    indices.update(range(start_idx, end_idx + 1))
            except ValueError:
                continue
        
        # Número individual (ej: "3")
        else:
            try:
                idx = int(part) - 1
                if 0 <= idx < max_index:
                    indices.add(idx)
            except ValueError:
                continue
    
    return sorted(list(indices))


# ========== FUNCIÓN AUXILIAR PARA MOSTRAR RESUMEN ==========

def show_selected_sources_summary(selected_sources):
    """Muestra un resumen de las fuentes seleccionadas"""
    if not selected_sources:
        print("⚠️ No hay fuentes seleccionadas")
        return
    
    print("\n" + "="*70)
    print("📊 RESUMEN DE FUENTES SELECCIONADAS")
    print("="*70)
    
    # Contar por tipo
    type_counts = {}
    total_docs = 0
    
    for source in selected_sources:
        stype = source.get('source', 'unknown')
        type_counts[stype] = type_counts.get(stype, 0) + 1
        total_docs += source.get('doc_count', 0)
    
    print(f"\n📄 Total de documentos: {total_docs}")
    print(f"📚 Total de fuentes: {len(selected_sources)}")
    print("\n📂 Distribución por tipo:")
    
    for stype, count in sorted(type_counts.items()):
        icon = {'web': '🌐', 'pdf': '📄', 'python': '🐍', 'python_directory': '📂'}.get(stype, '📦')
        print(f"   {icon} {stype.upper()}: {count}")
    
    print("="*70 + "\n")
