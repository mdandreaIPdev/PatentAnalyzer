"""
End-to-end integration test for Themis functionality.
Tests the complete workflow: DB → Embedding → Chatbot → Project Save/Load
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.themis_db import ThemisDB
from app.themis_importer import ThemisImporter
from app.themis_embedder import ThemisEmbedder
from app.themis_chatbot import ThemisChatbot
from app.project_manager import ProjectManager
import tempfile
import shutil

def test_database_connection():
    """Test 1: Database connection and metadata"""
    print("\n=== Test 1: Database Connection ===")
    db_path = "Litterv2bucketedThresholds (1).db"

    db = ThemisDB(db_path)
    metadata = db.get_metadata()

    assert metadata['total_patents'] > 0, "No patents in database"
    assert metadata['analyzed_patents'] > 0, "No analyzed patents"
    assert metadata['bucket_count'] > 0, "No buckets found"
    assert db.is_optimized(), "Database not optimized"

    print(f"✓ Database loaded: {metadata['total_patents']} patents, {metadata['bucket_count']} buckets")

    db.close()
    return db_path

def test_embedding_pipeline(db_path):
    """Test 2: Embedding generation and FAISS index"""
    print("\n=== Test 2: Embedding Pipeline ===")

    db = ThemisDB(db_path)
    embedder = ThemisEmbedder(db)

    # Embed all patents (using batch processing)
    print("Embedding patents (this may take a few minutes)...")

    def progress_callback(message, progress):
        print(f"  [{progress*100:.0f}%] {message}")

    chunk_df, faiss_index, metadata = embedder.embed_patents(
        batch_size=64,
        progress_callback=progress_callback
    )

    assert len(chunk_df) > 0, "No chunks created"
    assert faiss_index is not None, "FAISS index not created"
    assert len(metadata) > 0, "No metadata generated"

    print(f"✓ Embedded {len(chunk_df)} chunks from patents in database")

    db.close()
    return chunk_df, faiss_index, metadata

def test_chatbot_initialization(db_path, faiss_index, faiss_metadata):
    """Test 3: Chatbot initialization"""
    print("\n=== Test 3: Chatbot Initialization ===")

    db = ThemisDB(db_path)

    try:
        chatbot = ThemisChatbot(
            faiss_index=faiss_index,
            faiss_metadata=faiss_metadata,
            themis_db=db,
            model='gpt-5.2',
            temperature=0.7,
            max_output_tokens=2000
        )

        print(f"✓ Chatbot initialized with {len(chatbot.tools)} tools")
        print(f"  Tools: {', '.join([t['function']['name'] for t in chatbot.tools])}")

        return chatbot
    except Exception as e:
        print(f"✗ Chatbot initialization failed: {e}")
        db.close()
        raise

def test_semantic_search(embedder, faiss_index, faiss_metadata):
    """Test 4: Semantic search functionality"""
    print("\n=== Test 4: Semantic Search ===")

    query = "odor control technology"
    results = embedder.search_similar(
        query=query,
        faiss_index=faiss_index,
        metadata=faiss_metadata,
        top_k=5
    )

    assert len(results) > 0, "No search results"

    print(f"✓ Search query '{query}' returned {len(results)} results")
    if results:
        print(f"  Top result: {results[0]['pub_number']} (similarity: {results[0]['similarity']:.3f})")

    return results

def test_bucket_query(db):
    """Test 5: Bucket query functionality"""
    print("\n=== Test 5: Bucket Query ===")

    buckets = db.list_buckets()
    assert len(buckets) > 0, "No buckets found"

    # Test with first bucket
    test_bucket = buckets[0]
    leaders = db.find_bucket_leaders(
        bucket_name=test_bucket,
        top_n=5,
        min_score=0.7
    )

    print(f"✓ Found {len(buckets)} buckets")
    print(f"  Queried bucket '{test_bucket}': {len(leaders)} leaders")

    return buckets

def test_project_save_load(db_path, faiss_index, faiss_metadata):
    """Test 6: Project save and load"""
    print("\n=== Test 6: Project Save/Load ===")

    # Create temporary project file
    with tempfile.NamedTemporaryFile(suffix='.patentproj', delete=False) as tmp:
        project_path = Path(tmp.name)

    try:
        # Test save
        print("Saving test project...")
        ProjectManager.save_themis_project(
            project_path=project_path,
            themis_db_path=db_path,
            faiss_index=faiss_index,
            faiss_metadata=faiss_metadata,
            chat_sessions=[],
            current_session={
                'messages': [{'role': 'user', 'content': 'Test message'}],
                'response_ids': [],
                'tool_calls': [],
                'created_at': __import__('datetime').datetime.now(),
                'title': 'Test Conversation'
            },
            settings={
                'similarity_threshold': 0.40,
                'top_k': 100,
                'batch_size': 128,
                'chatbot_model': 'gpt-5.2',
                'chatbot_temperature': 0.7,
                'chatbot_max_tokens': 2000,
            },
            project_name="Integration Test Project",
            themis_metadata={'test': True}
        )

        assert project_path.exists(), "Project file not created"
        file_size_mb = project_path.stat().st_size / (1024 * 1024)
        print(f"✓ Project saved ({file_size_mb:.1f} MB)")

        # Test load
        print("Loading test project...")
        loaded_data = ProjectManager.load_themis_project(project_path)

        assert 'manifest' in loaded_data, "Manifest not loaded"
        assert 'faiss_index' in loaded_data, "FAISS index not loaded"
        assert 'faiss_metadata' in loaded_data, "Metadata not loaded"
        assert 'current_session' in loaded_data, "Chat session not loaded"
        assert loaded_data['manifest']['mode'] == 'themis', "Wrong project mode"

        print(f"✓ Project loaded successfully")
        print(f"  Project name: {loaded_data['manifest']['project_name']}")
        print(f"  Messages: {len(loaded_data['current_session']['messages'])}")

        # Clean up loaded database copy
        Path(loaded_data['themis_db_path']).unlink(missing_ok=True)

    finally:
        # Clean up
        if project_path.exists():
            project_path.unlink()

def main():
    """Run all tests"""
    print("=" * 60)
    print("THEMIS INTEGRATION TEST SUITE")
    print("=" * 60)

    try:
        # Test 1: Database
        db_path = test_database_connection()

        # Test 2: Embedding
        chunk_df, faiss_index, metadata = test_embedding_pipeline(db_path)

        # Test 3: Chatbot
        chatbot = test_chatbot_initialization(db_path, faiss_index, metadata)

        # Test 4: Semantic search
        db = ThemisDB(db_path)
        embedder = ThemisEmbedder(db)
        results = test_semantic_search(embedder, faiss_index, metadata)

        # Test 5: Bucket queries
        buckets = test_bucket_query(db)

        # Test 6: Project save/load
        test_project_save_load(db_path, faiss_index, metadata)

        # Cleanup
        db.close()

        print("\n" + "=" * 60)
        print("✓ ALL TESTS PASSED")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Run Streamlit app: streamlit run app/main.py")
        print("2. Upload Themis database: Litterv2bucketedThresholds (1).db")
        print("3. Test full workflow through UI")

        return True

    except Exception as e:
        print("\n" + "=" * 60)
        print(f"✗ TEST FAILED: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
