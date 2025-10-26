#!/usr/bin/env -S uv run 
from src.md_docs import DocumentationManager, DocMetaType

class myDocMetaType(DocMetaType):
    """ Custom metadata model for documents """
    doc_type: str = "tutorial"

doc_manager = DocumentationManager(document_path="./data", meta_type=myDocMetaType)
print("Documentation Manager initialized:", doc_manager)

content = """
# Sample _Tutorial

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

print("Document added:", doc.title)

print("Document content:")
print(doc.content)


for doc in doc_manager: 
    print(f"Type of doc.meta: {type(doc.meta)}")
    print(doc.meta)
    print(f"Document: {doc.meta.name}, Title: {doc.meta.doc_type}, Author: {doc.meta.changed_date}")
    doc.save()