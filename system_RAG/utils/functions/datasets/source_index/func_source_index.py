from datetime import datetime
import json
import os


"""
Utilidad para gestionar índices separados por tipo de fuente
"""
class SourceIndexManager():
    def __init__(self):
        pass
    
    """Gestor centralizado de índices de fuentes"""
    # Mapeo de tipos a archivos de índice
    INDEX_MAP = {
        'web': 'datasets/web/sources/web_index.json',
        'pdf': 'datasets/pdfs/sources/pdf_index.json',
    }
    
    MASTER_INDEX = 'datasets/sources_index.json'
    
    @classmethod
    def update_source_index(cls, source_type: str, metadata):
        """
        Actualiza el índice específico de un tipo de fuente
        
        Args:
            source_type: 'web', 'pdf'
            metadata: dict o lista de dicts con la metadata
        """
        
        # Si el formato no existe, tirar un error
        if source_type not in cls.INDEX_MAP:
            raise ValueError(f"Tipo de fuente desconocido: {source_type}")
        
        # Formato de archivo
        index_path = cls.INDEX_MAP[source_type]
        
        # Crear directorio si no existe
        os.makedirs(os.path.dirname(index_path), exist_ok=True)
        
        # Cargar índice existente
        if os.path.exists(index_path):
            with open(index_path, 'r', encoding='utf-8') as f:
                sources = json.load(f)
            
        else:
            sources = []
        
        # Agregar nueva(s) fuente(s)
        if isinstance(metadata, list):
            sources.extend(metadata)
        else:
            sources.append(metadata)
            
        # Guardar índice actualizado
        with open(index_path, 'w', encoding='utf-8') as f:
            json.dump(sources, f, indent=2, ensure_ascii=False)
            
        # Actualizar índice maestro
        cls._update_master_index()
        
        print(f"📝 Índice actualizado: {index_path}")
        
    @classmethod
    def _update_master_index(cls):
        """Actualiza el índice maestro con estadísticas de todos los tipos"""
        master = {
            'metadata': {
                'last_updated': datetime.now().isoformat(),
                'total_sources': 0,
                'by_type': {}
            },
            'indices': cls.INDEX_MAP
        }
        
        # Contar fuentes por tipo
        for source_type, index_path in cls.INDEX_MAP.items():
            if os.path.exists(index_path):
                with open(index_path, 'r', encoding='utf-8') as f:
                    sources = json.load(f)
                    count = len(sources)
                    master['metadata']['by_type'][source_type] = count
                    master['metadata']['total_sources'] += count 
                    
        # Guardar índice maestro
        with open(cls.MASTER_INDEX, 'w', encoding='utf-8') as f:
            json.dump(master, f, ensure_ascii=False, indent=2)
            
    @classmethod
    def load_sources_by_type(cls, source_type: str):
        """Carga fuentes de un tipo específico"""
        if source_type not in cls.INDEX_MAP:
            raise ValueError(f"Tipo de fuente desconocido: {source_type}")
        
        index_path = cls.INDEX_MAP[source_type]
        
        if not os.path.exists(index_path):
            return []
        
        with open(index_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    @classmethod
    def get_statistics(cls):
        """Obtiene estadísticas de todas las fuentes"""
        if not os.path.exists(cls.MASTER_INDEX):
            cls._update_master_index()
        
        with open(cls.MASTER_INDEX, 'r', encoding='utf-8') as f:
            return json.load(f)['metadata']
    
    @classmethod
    def delete_source(cls, source_id: str):
        """
        Elimina una fuente específica de los índices
        
        Args:
            source_id: ID de la fuente a eliminar
            
        Returns:
            True si se eliminó, False si no se encontró
        """
        deleted = False
        
        for source_type, index_path in cls.INDEX_MAP.items():
            if not os.path.exists(index_path):
                continue
            
            with open(index_path, 'r', encoding='utf-8') as f:
                sources = json.load(f)
            
            # Filtrar la fuente
            original_count = len(sources)
            sources = [s for s in sources if s.get('source_id') != source_id]
            
            if len(sources) < original_count:
                # Guardar índice actualizado
                with open(index_path, 'w', encoding='utf-8') as f:
                    json.dump(sources, f, ensure_ascii=False, indent=2)
                
                deleted = True
                print(f"🗑️ Fuente {source_id} eliminada de {source_type}")
                
                # Eliminar archivo de dataset si existe
                for source in sources:
                    if source.get('source_id') == source_id and 'filename' in source:
                        if os.path.exists(source['filename']):
                            os.remove(source['filename'])
                            print(f"🗑️ Archivo eliminado: {source['filename']}")
        
        if deleted:
            cls._update_master_index()
        
        return deleted
    
    @classmethod
    def clean_missing_files(cls):
        """Limpia el índice de fuentes cuyos archivos ya no existen"""
        cleaned_count = 0
        
        for source_type, index_path in cls.INDEX_MAP.items():
            if not os.path.exists(index_path):
                continue
            
            with open(index_path, 'r', encoding='utf-8') as f:
                sources = json.load(f)
            
            # Filtrar fuentes cuyos archivos existen
            original_count = len(sources)
            sources = [
                s for s in sources 
                if 'filename' not in s or os.path.exists(s['filename'])
            ]
            
            cleaned = original_count - len(sources)
            if cleaned > 0:
                with open(index_path, 'w', encoding='utf-8') as f:
                    json.dump(sources, f, ensure_ascii=False, indent=2)
                
                cleaned_count += cleaned
                print(f"🧹 Limpiadas {cleaned} fuentes de {source_type}")
        
        if cleaned_count > 0:
            cls._update_master_index()
            print(f"\n✅ Total limpiado: {cleaned_count} fuentes")
        else:
            print("✅ No hay fuentes huérfanas")
        
        return cleaned_count
    
    @classmethod
    def load_all_sources(cls):
        """Carga todas las fuentes de todos los tipos"""
        all_sources = []
        
        for source_type, index_path in cls.INDEX_MAP.items():
            if os.path.exists(index_path):
                with open(index_path, 'r', encoding='utf-8') as f:
                    sources = json.load(f)
                    # Asegurar que cada fuente tenga el campo 'source'
                    for source in sources:
                        if 'source' not in source:
                            source['source'] = source_type
                    all_sources.extend(sources)
        
        return all_sources