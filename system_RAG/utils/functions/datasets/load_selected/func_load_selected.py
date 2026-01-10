"""
Función mejorada para cargar datasets con metadata completa
Compatible con Hybrid Search y Re-Ranking
"""

import json
from typing import List, Dict, Tuple


def load_selected_datasets(selected_sources) -> Tuple[List[Dict], List[List[float]]]:
    """
    Carga los datasets de las fuentes seleccionadas con metadata completa
    
    Args:
        selected_sources: Lista de fuentes con {'filename': '...', 'domain': '...'}
    
    Returns:
        Tuple de:
        - all_docs: Lista de dicts con metadata completa
        - all_vectors: Lista de embeddings
    """
    all_docs = []
    all_vectors = []
    
    for source in selected_sources:
        try:
            with open(source['filename'], 'r', encoding='utf-8') as f:
                dataset = json.load(f)
            
            for doc in dataset:
                # Guardar documento COMPLETO (no solo content)
                all_docs.append({
                    'id': doc.get('id', f"doc_{len(all_docs)}"),
                    'title': doc.get('title', 'Sin título'),
                    'section': doc.get('section', 'General'),
                    'content': doc.get('content', ''),  # ← CRÍTICO para re-ranker
                    'source_id': doc.get('source_id', ''),
                    'source_url': doc.get('source_url', ''),
                    'source_domain': doc.get('source_domain', source.get('domain', '')),
                    'ingested_at': doc.get('ingested_at', '')
                })
                
                all_vectors.append(doc['embedding'])
            
            source_name = source.get('domain', source.get('file', 'Unknown'))
            print(f"✅ Cargado: {source_name} ({len(dataset)} docs)")
            
        except KeyError as e:
            print(f"⚠️ Campo faltante en {source.get('filename', 'unknown')}: {e}")
            print(f"   Asegúrate de que el JSON tenga los campos necesarios")
            
        except Exception as e:
            print(f"❌ Error cargando {source.get('filename', 'unknown')}: {str(e)}")
    
    print(f"\n📊 Total: {len(all_docs)} documentos de {len(selected_sources)} fuentes")
    
    return all_docs, all_vectors


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# VERSIÓN RETROCOMPATIBLE (si necesitas strings en lugar de dicts)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def load_selected_datasets_legacy(selected_sources) -> Tuple[List[str], List[List[float]]]:
    """
    Versión legacy que retorna solo strings (para compatibilidad)
    
    NOTA: Esta versión NO soporta re-ranking porque no tiene metadata
    """
    all_docs = []
    all_vectors = []
    
    for source in selected_sources:
        try:
            with open(source['filename'], 'r', encoding='utf-8') as f:
                dataset = json.load(f)
            
            for doc in dataset:
                all_docs.append(doc['content'])  # Solo el contenido como string
                all_vectors.append(doc['embedding'])
            
            source_name = source.get('domain', source.get('file', 'Unknown'))
            print(f"✅ Cargado: {source_name} ({len(dataset)} docs)")
            
        except Exception as e:
            print(f"❌ Error cargando {source.get('filename', 'unknown')}: {str(e)}")
    
    return all_docs, all_vectors