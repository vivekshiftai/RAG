# MinerU PDF Processing Backend

A comprehensive Python backend for processing PDF documents using MinerU, with REST API support, vector database integration, and advanced text extraction capabilities.

## Features

- **PDF Processing**: Extract text, images, tables, and formulas from PDF documents
- **Vector Database**: Create searchable vector embeddings using sentence transformers
- **REST API**: FastAPI-based API with file upload, processing, and search endpoints
- **Background Processing**: Asynchronous task processing with progress tracking
- **Model Management**: Automatic download and management of MinerU model weights
- **Error Handling**: Robust error handling with retry mechanisms
- **CORS Support**: Cross-origin resource sharing enabled for frontend integration

## Prerequisites

- Python 3.8 or higher
- CUDA-compatible GPU (recommended for better performance)
- At least 8GB RAM
- Internet connection for initial model download

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd RAG
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Install MinerU** (if not already installed):
   ```bash
   pip install "mineru[core]"
   ```

## Quick Start

### 1. Initialize the System

Run the main script to set up the system:

```bash
python main.py
```

This will:
- Create necessary directories
- Download model weights (if not present)
- Initialize configuration
- Provide usage examples

### 2. Start the API Server

```bash
# Option 1: Using the built-in server
python api.py

# Option 2: Using uvicorn directly
uvicorn api:app --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### 3. Access API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation.

## API Endpoints

### Core Endpoints

- `GET /` - API information and available endpoints
- `GET /health` - Health check
- `POST /upload` - Upload and process PDF file
- `POST /process` - Process existing PDF file
- `GET /task/{task_id}` - Get processing task status
- `GET /download/{task_id}` - Download processing results

### Vector Database Endpoints

- `POST /search` - Search documents in vector database
- `GET /collections` - List all collections
- `DELETE /collections/{collection_name}` - Delete a collection
- `POST /download-model` - Download MinerU model weights

## Usage Examples

### 1. Upload and Process PDF

```python
import requests

# Upload PDF file
with open('document.pdf', 'rb') as f:
    files = {'file': f}
    response = requests.post('http://localhost:8000/upload', files=files)
    
task_id = response.json()['task_id']

# Check processing status
status_response = requests.get(f'http://localhost:8000/task/{task_id}')
status = status_response.json()

# Download results when complete
if status['status'] == 'completed':
    results = requests.get(f'http://localhost:8000/download/{task_id}')
    with open('results.zip', 'wb') as f:
        f.write(results.content)
```

### 2. Search Documents

```python
import requests

# Search in vector database
search_data = {
    "query": "machine learning algorithms",
    "collection_name": "pdf_documents",
    "n_results": 5
}

response = requests.post('http://localhost:8000/search', json=search_data)
results = response.json()
```

### 3. Direct Processor Usage

```python
from config import MinerUConfig
from mineru_processor import MinerUProcessor

# Initialize
config = MinerUConfig()
processor = MinerUProcessor(config)

# Process PDF
result = processor.process_pdf('path/to/document.pdf')

# Create vector database
collection = processor.create_vector_database(result['results'])

# Search documents
search_results = processor.search_documents("your search query")
```

## Configuration

The system uses a configuration class (`MinerUConfig`) that manages:

- Model weights directory
- Output directory structure
- Device mode (CUDA/CPU)
- Virtual VRAM size
- Processing method and backend
- Formula and table extraction settings

### Custom Configuration

```python
from config import MinerUConfig

# Create custom configuration
config = MinerUConfig()
config.update_device_mode("cpu")  # Use CPU instead of CUDA
config.update_vram_size(4)        # Set VRAM size to 4GB
config.save_config()
```

## Directory Structure

```
RAG/
├── api.py                 # FastAPI application
├── config.py              # Configuration management
├── main.py                # Main entry point
├── mineru_processor.py    # Core processing logic
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── uploads/              # PDF upload directory
├── output/               # Processing output directory
│   └── mineru_output/    # MinerU processing results
├── models/               # Model weights directory
│   └── pdf_extract_kit_models/
├── config/               # Configuration files
├── temp/                 # Temporary files
└── chroma_db/           # Vector database storage
```

## Processing Results

The system extracts and organizes the following from PDF documents:

### Text Extraction
- Raw text content
- Structured text with formatting
- Page-by-page text files

### Image Extraction
- Embedded images
- Screenshots and diagrams
- Charts and graphs

### Table Extraction
- Tabular data as CSV files
- Structured table information
- Data relationships

### Formula Extraction
- Mathematical formulas
- Chemical equations
- Scientific notation

## Vector Database Features

- **Embedding Generation**: Uses sentence transformers for text embeddings
- **Semantic Search**: Find similar documents based on meaning
- **Collection Management**: Organize documents into searchable collections
- **Metadata Storage**: Store document metadata with embeddings

## Error Handling

The system includes comprehensive error handling:

- **Network Errors**: Retry mechanisms for model downloads
- **Processing Errors**: Graceful handling of PDF processing failures
- **File Errors**: Validation and error reporting for file operations
- **API Errors**: HTTP status codes and detailed error messages

## Performance Considerations

- **GPU Usage**: CUDA acceleration for faster processing
- **Memory Management**: Configurable VRAM usage
- **Background Processing**: Non-blocking API operations
- **Batch Processing**: Support for multiple document processing

## Troubleshooting

### Common Issues

1. **Model Download Fails**
   - Check internet connection
   - Verify HuggingFace access
   - Try manual download with retry

2. **CUDA Errors**
   - Switch to CPU mode: `config.update_device_mode("cpu")`
   - Reduce VRAM size: `config.update_vram_size(4)`

3. **Processing Timeout**
   - Increase timeout in `mineru_processor.py`
   - Check PDF file size and complexity

4. **Memory Issues**
   - Reduce batch size
   - Use CPU processing
   - Increase system RAM

### Debug Mode

Enable debug logging by setting environment variables:

```bash
export MINERU_DEBUG=1
export LOG_LEVEL=DEBUG
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
- Check the troubleshooting section
- Review API documentation at `/docs`
- Open an issue on GitHub

## Acknowledgments

- MinerU team for the PDF processing capabilities
- HuggingFace for model hosting
- FastAPI for the web framework
- ChromaDB for vector database functionality
