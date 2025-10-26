import pytest
from pathlib import Path
import tempfile
import shutil
from src.md_docs import DocumentationManager, DocMetaType


class CustomDocMetaType(DocMetaType):
    """Custom metadata model for documents"""
    doc_type: str = "tutorial"


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test documents"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    # Cleanup after tests
    shutil.rmtree(temp_path)


@pytest.fixture
def doc_manager(temp_dir):
    """Create a DocumentationManager instance for testing"""
    return DocumentationManager(document_path=temp_dir, meta_type=CustomDocMetaType)


def test_initialization(temp_dir):
    """Test DocumentationManager initialization"""
    doc_manager = DocumentationManager(document_path=temp_dir, meta_type=CustomDocMetaType)
    assert doc_manager is not None
    assert doc_manager.document_path == temp_dir
    assert doc_manager.meta_data_type == CustomDocMetaType


def test_add_document(doc_manager):
    """Test adding a document with metadata and content"""
    content = """
# Sample Tutorial

This is a sample tutorial document.
"""
    meta = {
        "title": "Sample Tutorial",
        "author": "John Doe",
        "created_date": "2024-06-01",
        "doc_type": "tutorial"
    }
    
    doc_manager.add_document(name="sample_tutorial", meta=meta, content=content)
    
    assert "sample_tutorial" in doc_manager.documents
    assert doc_manager.documents["sample_tutorial"] is not None


def test_get_document_by_indexer(doc_manager):
    """Test getting document using dictionary-like access"""
    content = """
# Sample Tutorial

This is a sample tutorial document.
"""
    meta = {
        "title": "Sample Tutorial",
        "author": "John Doe",
        "created_date": "2024-06-01",
        "doc_type": "tutorial"
    }
    
    doc_manager.add_document(name="sample_tutorial", meta=meta, content=content)
    doc = doc_manager["sample_tutorial"]
    
    assert doc is not None
    assert doc.title == "Sample Tutorial"


def test_document_title_property(doc_manager):
    """Test accessing document title property"""
    content = """
# Sample Tutorial

This is a sample tutorial document.
"""
    meta = {
        "title": "Sample Tutorial",
        "author": "John Doe",
        "created_date": "2024-06-01",
        "doc_type": "tutorial"
    }
    
    doc_manager.add_document(name="sample_tutorial", meta=meta, content=content)
    doc = doc_manager["sample_tutorial"]
    
    assert doc.title == "Sample Tutorial"


def test_document_content_property(doc_manager):
    """Test accessing document content property (lazy loading)"""
    content = """
# Sample Tutorial

This is a sample tutorial document.
"""
    meta = {
        "title": "Sample Tutorial",
        "author": "John Doe",
        "created_date": "2024-06-01",
        "doc_type": "tutorial"
    }
    
    doc_manager.add_document(name="sample_tutorial", meta=meta, content=content)
    doc = doc_manager["sample_tutorial"]
    
    # Content should be accessible
    assert doc.content is not None
    assert "Sample Tutorial" in doc.content


def test_iterate_over_documents(doc_manager):
    """Test iterating over all documents"""
    content1 = "# Tutorial 1\nContent 1"
    content2 = "# Tutorial 2\nContent 2"
    
    meta1 = {
        "title": "Tutorial 1",
        "author": "Author 1",
        "doc_type": "tutorial"
    }
    meta2 = {
        "title": "Tutorial 2",
        "author": "Author 2",
        "doc_type": "tutorial"
    }
    
    doc_manager.add_document(name="tutorial_1", meta=meta1, content=content1)
    doc_manager.add_document(name="tutorial_2", meta=meta2, content=content2)
    
    doc_count = 0
    for doc in doc_manager:
        assert doc.meta is not None
        assert hasattr(doc.meta, 'doc_type')
        assert doc.meta.doc_type == "tutorial"
        doc_count += 1
    
    assert doc_count == 2


def test_document_metadata_access(doc_manager):
    """Test accessing document metadata attributes"""
    content = """
# Sample Tutorial

This is a sample tutorial document.
"""
    meta = {
        "title": "Sample Tutorial",
        "author": "John Doe",
        "created_date": "2024-06-01",
        "doc_type": "tutorial"
    }
    
    doc_manager.add_document(name="sample_tutorial", meta=meta, content=content)
    doc = doc_manager["sample_tutorial"]
    
    assert type(doc.meta) == CustomDocMetaType
    assert doc.meta.doc_type == "tutorial"
    assert hasattr(doc.meta, 'changed_date')


def test_document_save(doc_manager):
    """Test saving a document"""
    content = """
# Sample Tutorial

This is a sample tutorial document.
"""
    meta = {
        "title": "Sample Tutorial",
        "author": "John Doe",
        "created_date": "2024-06-01",
        "doc_type": "tutorial"
    }
    
    doc_manager.add_document(name="sample_tutorial", meta=meta, content=content)
    doc = doc_manager["sample_tutorial"]
    
    # Save the document
    doc.save()
    
    # Verify file exists
    assert doc.path.exists()
    
    # Verify file content has frontmatter
    with open(doc.path, 'r') as f:
        file_content = f.read()
    
    assert file_content.startswith('---')
    # The metadata should contain the document information
    assert 'sample_tutorial' in file_content
    assert 'tutorial' in file_content


def test_list_documents(doc_manager):
    """Test listing all document names"""
    content1 = "# Tutorial 1"
    content2 = "# Tutorial 2"
    
    meta1 = {"title": "Tutorial 1", "doc_type": "tutorial"}
    meta2 = {"title": "Tutorial 2", "doc_type": "tutorial"}
    
    doc_manager.add_document(name="tutorial_1", meta=meta1, content=content1)
    doc_manager.add_document(name="tutorial_2", meta=meta2, content=content2)
    
    doc_list = doc_manager.list_documents()
    
    assert len(doc_list) == 2
    assert "tutorial_1" in doc_list
    assert "tutorial_2" in doc_list


def test_lazy_loading_content(doc_manager):
    """Test that content is not loaded until accessed"""
    content = "# Test Content\nThis is test content."
    meta = {"title": "Test Doc", "doc_type": "tutorial"}
    
    doc_manager.add_document(name="test_doc", meta=meta, content=content)
    
    # Create a new manager to load from disk
    doc_manager2 = DocumentationManager(document_path=doc_manager.document_path, meta_type=CustomDocMetaType)
    doc = doc_manager2["test_doc"]
    
    # Content should not be loaded yet
    assert doc._content_loaded == False
    
    # Access content triggers lazy loading
    content_value = doc.content
    
    # Now content should be loaded
    assert doc._content_loaded == True
    assert "Test Content" in content_value


def test_custom_metadata_type(temp_dir):
    """Test using a custom metadata type"""
    class ExtendedDocMetaType(DocMetaType):
        doc_type: str = "guide"
        difficulty: str = "beginner"
    
    doc_manager = DocumentationManager(document_path=temp_dir, meta_type=ExtendedDocMetaType)
    
    content = "# Guide Content"
    meta = {
        "title": "Test Guide",
        "doc_type": "guide",
        "difficulty": "intermediate"
    }
    
    doc_manager.add_document(name="test_guide", meta=meta, content=content)
    doc = doc_manager["test_guide"]
    
    assert doc.meta.difficulty == "intermediate"
    assert doc.meta.doc_type == "guide"
