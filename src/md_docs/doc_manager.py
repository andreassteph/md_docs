from pathlib import Path
import datetime
import random
from pydantic import BaseModel
import yaml
import inspect
import random
import string



class DocMetaType(BaseModel):
    """Metadata type for documentation files."""
    name: str
    language:str = 'en'
    changed_date: datetime.datetime = datetime.datetime.now()
    created_date: datetime.datetime = datetime.datetime.now()


class Document:    
    def __init__(self, base_path: Path, filename: Path, meta: BaseModel = None, meta_type = DocMetaType, content: str = None):
        
        if not isinstance(base_path, Path):
            base_path = Path(base_path)
        if not isinstance(filename, Path):
            filename = Path(filename)
        
        self.path = base_path / filename
        self.filename = filename

        if not inspect.isclass(meta_type):
            raise TypeError(f"meta_type must be a class, got {type(meta_type).__name__}")
        self.meta_type = meta_type

        self.meta = meta
        if not self.meta:
            self.load_metadata()
    

        self._content = None  # Don't store content in memory by default
        self._content_loaded = False  # Track if we've attempted to load content
        
        # Create parent directory if it doesn't exist
        self.path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save the document if content is provided
        if content is not None:
            self._save_with_content(content)


    def load(self):
        """ Load content and metadata from file """
        if not self.path.exists():
            raise FileNotFoundError(f"Document {self.path} not found")
        
        with open(self.path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse frontmatter
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                metadata_yaml = parts[1]
                self._content = parts[2].strip()
                metadata = yaml.safe_load(metadata_yaml)
                if metadata:
                    self.meta = self.meta_type(**metadata)
            else:
                self._content = content
        else:
            self._content = content
        
        self._content_loaded = True
    def load_metadata(self):
        """ Load only metadata from file """
        if not self.path.exists():
            # File doesn't exist yet, no metadata to load
            return
        
        with open(self.path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse frontmatter
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                metadata_yaml = parts[1]
                metadata = yaml.safe_load(metadata_yaml)
                if metadata:
                    self.meta = self.meta_type(**metadata)
        # No need to load content here
    @property
    def content(self):
        """ Read content from file on the fly (lazy loading) """
        if not self._content_loaded:
            self.load()
        return self._content
    
    def __getattr__(self, name):
        """General fallback to get attributes from metadata"""
        if hasattr(self.meta, name):
            return getattr(self.meta, name)
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")

    def _save_with_content(self, content: str):
        """ Internal method to save with specific content """
        self._content = content
        self._content_loaded = True
        self._write_to_file()

    def save(self, content: str = None):
        """ Save content to file 
        Saves the document with a section that starts with:
        ---
        metadata in yaml format
        ---
        followed by the content
        
        If content is None and the file exists, only update the metadata
        """
        if content is not None:
            self._content = content
            self._content_loaded = True
        elif not self._content_loaded:
            # If we don't have content in memory and none was provided,
            # try to load from file first
            if self.path.exists():
                self.load()
        
        self._write_to_file()
    
    def _write_to_file(self):
        """ Write the current content and metadata to file """
        # Convert metadata to dict
        metadata_dict = self.meta.model_dump() if self.meta else {}
        
        # Convert datetime objects to strings
        for key, value in metadata_dict.items():
            if isinstance(value, datetime.datetime):
                metadata_dict[key] = value.isoformat()
        
        # Create frontmatter
        frontmatter = yaml.dump(metadata_dict, default_flow_style=False, sort_keys=False)
        
        # Combine frontmatter and content
        full_content = f"---\n{frontmatter}---\n{self._content or ''}"
        
        # Write to file
        with open(self.path, 'w', encoding='utf-8') as f:
            f.write(full_content)



class DocumentationManager:
    def __init__(self, document_path: Path | str, meta_type=DocMetaType, language='en', add_index=[], extension='.md'):
        """
        Initializes the DocumentationManager with
        document_path the base path for documents,
        default_language of the documents,
        metadata type, and index.
        extension defaults to .md
        """
        self.documents = {}
        self.document_path = Path(document_path) if isinstance(document_path, str) else document_path
        self.language = language
        self.add_index = add_index
        self.index = {}
        self.extension = extension

        # check meta_data_type is a pydantic model
        if not issubclass(meta_type, BaseModel):
            raise ValueError("meta_data_type must be a subclass of pydantic.BaseModel")
        self.meta_data_type = meta_type
        self.load_documents()
        self.create_index()

    def load_documents(self):
        """Loads all documents from the document path."""
        for file_path in self.document_path.glob(f"*{self.extension}"):
            filename = file_path.relative_to(self.document_path)
            doc = Document(self.document_path, filename, meta_type=self.meta_data_type)
            # Only load metadata, not content (lazy loading)
            # doc.load() is not called here
            self.documents[filename] = doc
        self.create_index()

    def create_index(self):
        """ each element in add_index is a key e.g. ["name", "author"]
        for each an index is created mapping from value to list of document names"""
        for key in self.add_index:
            self.index[key] = {}
            for filename, doc in self.documents.items():
                value = getattr(doc.meta, key)
                if value:
                    if value not in self.index[key]:
                        self.index[key][value] = []
                    self.index[key][value].append(filename)

    def update_index(self, document: Document):
        """Update index for a single document."""
        for key in self.add_index:
            value = getattr(document.meta, key, None)
            if value:
                if value not in self.index[key]:
                    self.index[key][value] = []
                if document.filename not in self.index[key][value]:
                    self.index[key][value].append(document.filename)

    def add_document(self,  meta: BaseModel | dict, content: str, filename: str = None, make_filename_unique: bool = False):
        if isinstance(meta, dict):
            # Add name to meta if not present
            if 'name' not in meta:
                if not filename:
                    raise ValueError("Either 'name' in meta or filename must be provided to derive document name.")
                meta['name'] = filename if filename else "Untitled"
            meta = self.meta_data_type(**meta)
        
        if not filename:
            filename = Path(meta.name + self.extension)
        
        if not isinstance(filename, Path):
            filename = Path(filename)
        #ensure extension
        if filename.suffix != self.extension:
            filename = filename.with_suffix(self.extension)

        if make_filename_unique:
            random.seed(datetime.datetime.now().timestamp())
            def random_string():
                return ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
            original_stem = filename.stem
            
            filename = Path(f"{original_stem}_{random_string()}{self.extension}")
            while (self.document_path / filename).exists():
                filename = Path(f"{original_stem}_{random_string()}{self.extension}")
                

        if not isinstance(meta, self.meta_data_type):
            raise ValueError("meta must be an instance of the specified meta_data_type")
    
        # Create document and save it
        doc = Document(self.document_path, filename, meta, content=content, meta_type=self.meta_data_type)
        self.documents[filename] = doc
        self.update_index(doc)
        return doc

    def documents_by_index(self, index_name: str, index_value):
        """Get documents by index value."""
        if not index_name in self.index:
            raise ValueError(f"Index '{index_name}' not found.")
        doc_filenames = self.index.get(index_name, {}).get(index_value, [])
        return [self.documents[filename] for filename in doc_filenames]

    def save_document(self, document: Document):
        """Saves a document to the document path."""
        document.save()
    
    def __getitem__(self, name: str):
        """Get document by name using dictionary-like access"""
        if not isinstance(name, Path):
            name = Path(name)
        #ensure extension
        if name.suffix != self.extension:
            name = name.with_suffix(self.extension)
        return self.documents.get(name)
    
    def __iter__(self):
        """Iterate over all documents."""
        return iter(self.documents.values())

    # def list_documents(self):
    #     return list(self.documents.keys())