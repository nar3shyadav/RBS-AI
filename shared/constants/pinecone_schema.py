"""Pinecone metadata schema field name constants."""

# Mandatory fields per architecture spec
FIELD_ID = "id"                        # Vector ID (chunk UUID)
FIELD_SOURCE_DOC_ID = "source_doc_id"  # Google Drive File ID
FIELD_SOURCE_PAGE = "source_page"      # Page number (int)
FIELD_ACCESS_ROLES = "access_roles"    # List[str] of authorized roles
FIELD_TIMESTAMP = "timestamp"          # ISO 8601 string

# Optional but implemented fields
FIELD_SOURCE_URL = "source_url"        # Google Drive webViewLink
FIELD_SOURCE_TITLE = "source_title"    # Document display name
FIELD_CHUNK_INDEX = "chunk_index"      # Sequential chunk number within doc

# RBAC filter operator key in Pinecone
RBAC_FILTER_KEY = "access_roles"

# Embedding dimensions (OpenAI text-embedding-3-small)
EMBEDDING_DIMENSIONS = 1536

# Chunking parameters
CHUNK_TARGET_TOKENS = 512
CHUNK_OVERLAP_TOKENS = 50
