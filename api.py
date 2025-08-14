from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
import shutil
import uuid
from pathlib import Path
import json

from config import MinerUConfig
from mineru_processor import MinerUProcessor

# Initialize FastAPI app
app = FastAPI(
    title="MinerU PDF Processing API",
    description="A REST API for processing PDF documents using MinerU",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize configuration and processor
config = MinerUConfig()
processor = MinerUProcessor(config)

# Pydantic models for request/response
class ProcessingRequest(BaseModel):
    filename: str
    create_vector_db: bool = True
    collection_name: str = "pdf_documents"

class ProcessingResponse(BaseModel):
    task_id: str
    status: str
    message: str

class SearchRequest(BaseModel):
    query: str
    collection_name: str = "pdf_documents"
    n_results: int = 5

class TaskStatus(BaseModel):
    task_id: str
    status: str
    progress: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

# In-memory storage for task status (use Redis/database in production)
task_status = {}

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "MinerU PDF Processing API",
        "version": "1.0.0",
        "endpoints": {
            "upload_and_process": "/upload",
            "process_existing": "/process",
            "search": "/search",
            "task_status": "/task/{task_id}",
            "download_results": "/download/{task_id}",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "MinerU PDF Processor"}

@app.post("/upload", response_model=ProcessingResponse)
async def upload_and_process_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    create_vector_db: bool = True,
    collection_name: str = "pdf_documents"
):
    """
    Upload and process a PDF file using MinerU.
    
    Args:
        file: PDF file to upload
        create_vector_db: Whether to create vector database from extracted text
        collection_name: Name for the vector database collection
        
    Returns:
        Processing response with task ID
    """
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    # Generate unique task ID
    task_id = str(uuid.uuid4())
    
    # Save uploaded file
    upload_path = config.get_upload_path(file.filename)
    with open(upload_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Initialize task status
    task_status[task_id] = {
        "status": "processing",
        "progress": 0.0,
        "result": None,
        "error": None,
        "file_path": upload_path,
        "create_vector_db": create_vector_db,
        "collection_name": collection_name
    }
    
    # Start background processing
    background_tasks.add_task(
        process_pdf_task,
        task_id,
        upload_path,
        create_vector_db,
        collection_name
    )
    
    return ProcessingResponse(
        task_id=task_id,
        status="processing",
        message="PDF upload successful. Processing started in background."
    )

@app.post("/process", response_model=ProcessingResponse)
async def process_existing_pdf(
    background_tasks: BackgroundTasks,
    request: ProcessingRequest
):
    """
    Process an existing PDF file.
    
    Args:
        request: Processing request with file path and options
        
    Returns:
        Processing response with task ID
    """
    file_path = config.get_upload_path(request.filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"File not found: {request.filename}")
    
    # Generate unique task ID
    task_id = str(uuid.uuid4())
    
    # Initialize task status
    task_status[task_id] = {
        "status": "processing",
        "progress": 0.0,
        "result": None,
        "error": None,
        "file_path": file_path,
        "create_vector_db": request.create_vector_db,
        "collection_name": request.collection_name
    }
    
    # Start background processing
    background_tasks.add_task(
        process_pdf_task,
        task_id,
        file_path,
        request.create_vector_db,
        request.collection_name
    )
    
    return ProcessingResponse(
        task_id=task_id,
        status="processing",
        message="PDF processing started in background."
    )

async def process_pdf_task(task_id: str, file_path: str, create_vector_db: bool, collection_name: str):
    """Background task for PDF processing."""
    try:
        # Update progress
        task_status[task_id]["progress"] = 0.1
        
        # Process PDF
        result = processor.process_pdf(file_path)
        task_status[task_id]["progress"] = 0.7
        
        # Create vector database if requested
        if create_vector_db and result["success"]:
            try:
                collection = processor.create_vector_database(
                    result["results"], 
                    collection_name
                )
                result["vector_db_created"] = True
                result["collection_name"] = collection_name
            except Exception as e:
                print(f"[WARNING] Failed to create vector database: {e}")
                result["vector_db_created"] = False
                result["vector_db_error"] = str(e)
        
        task_status[task_id]["progress"] = 1.0
        task_status[task_id]["status"] = "completed"
        task_status[task_id]["result"] = result
        
    except Exception as e:
        task_status[task_id]["status"] = "failed"
        task_status[task_id]["error"] = str(e)
        print(f"[ERROR] Task {task_id} failed: {e}")

@app.get("/task/{task_id}", response_model=TaskStatus)
async def get_task_status(task_id: str):
    """
    Get the status of a processing task.
    
    Args:
        task_id: Unique task identifier
        
    Returns:
        Task status information
    """
    if task_id not in task_status:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = task_status[task_id]
    return TaskStatus(
        task_id=task_id,
        status=task["status"],
        progress=task.get("progress"),
        result=task.get("result"),
        error=task.get("error")
    )

@app.get("/download/{task_id}")
async def download_results(task_id: str):
    """
    Download processing results for a completed task.
    
    Args:
        task_id: Unique task identifier
        
    Returns:
        ZIP file containing processing results
    """
    if task_id not in task_status:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = task_status[task_id]
    if task["status"] != "completed":
        raise HTTPException(status_code=400, detail="Task not completed")
    
    result = task["result"]
    output_directory = result["output_directory"]
    
    if not os.path.exists(output_directory):
        raise HTTPException(status_code=404, detail="Results not found")
    
    # Create ZIP file of results
    import zipfile
    zip_path = f"temp/results_{task_id}.zip"
    os.makedirs("temp", exist_ok=True)
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(output_directory):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, output_directory)
                zipf.write(file_path, arcname)
    
    return FileResponse(
        zip_path,
        media_type='application/zip',
        filename=f"mineru_results_{task_id}.zip"
    )

@app.post("/search")
async def search_documents(request: SearchRequest):
    """
    Search documents in the vector database.
    
    Args:
        request: Search request with query and parameters
        
    Returns:
        Search results
    """
    try:
        results = processor.search_documents(
            query=request.query,
            collection_name=request.collection_name,
            n_results=request.n_results
        )
        
        return {
            "success": True,
            "query": request.query,
            "results": results,
            "total_results": len(results.get("documents", []))
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@app.get("/collections")
async def list_collections():
    """List all available vector database collections."""
    try:
        import chromadb
        client = chromadb.PersistentClient(path="./chroma_db")
        collections = client.list_collections()
        
        return {
            "collections": [
                {
                    "name": col.name,
                    "count": col.count()
                }
                for col in collections
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list collections: {str(e)}")

@app.delete("/collections/{collection_name}")
async def delete_collection(collection_name: str):
    """Delete a vector database collection."""
    try:
        import chromadb
        client = chromadb.PersistentClient(path="./chroma_db")
        client.delete_collection(name=collection_name)
        
        return {"success": True, "message": f"Collection '{collection_name}' deleted"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete collection: {str(e)}")

@app.post("/download-model")
async def download_model_weights():
    """Download MinerU model weights."""
    try:
        weights_path = processor.download_model_weights()
        return {
            "success": True,
            "message": "Model weights downloaded successfully",
            "weights_path": weights_path
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download model weights: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
