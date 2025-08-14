import os
import re
import json
import time
import subprocess
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List
from requests.exceptions import ConnectionError, HTTPError
from huggingface_hub import snapshot_download
from sentence_transformers import SentenceTransformer
import chromadb
from PIL import Image
import matplotlib.pyplot as plt
import io

from config import MinerUConfig

class MinerUProcessor:
    def __init__(self, config: MinerUConfig):
        self.config = config
        self.weights_dir = config.weights_dir
        self.output_base = config.output_base
        
        # Initialize configuration
        self.config.save_config()
        
    def download_model_weights(self, repo_id: str = "opendatalab/pdf-extract-kit-1.0", 
                              retries: int = 5, backoff_factor: float = 1.0) -> str:
        """
        Download PDF-Extract-Kit model weights with retry/backoff mechanism.
        
        Args:
            repo_id: HuggingFace repository ID
            retries: Number of retry attempts
            backoff_factor: Backoff multiplier for retries
            
        Returns:
            Path to downloaded weights
        """
        os.makedirs(self.weights_dir, exist_ok=True)
        
        for attempt in range(1, retries + 1):
            try:
                print(f"[DEBUG] Attempt {attempt}/{retries}: downloading {repo_id}…")
                path = snapshot_download(
                    repo_id=repo_id,
                    local_dir=self.weights_dir,
                    repo_type="model",
                    max_workers=1,
                    resume_download=True
                )
                print(f"[DEBUG] Download succeeded: {path}")
                return path
            except (ConnectionError, HTTPError) as e:
                wait = backoff_factor * (2 ** (attempt - 1))
                print(f"[DEBUG] Error on attempt {attempt}: {e}. Retrying in {wait:.1f}s…")
                time.sleep(wait)
        
        raise RuntimeError(f"[ERROR] Failed to download {repo_id} after {retries} attempts")
    
    def process_pdf(self, pdf_path: str, output_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Process a PDF file using MinerU CLI.
        
        Args:
            pdf_path: Path to the input PDF file
            output_path: Path for output (optional, auto-generated if not provided)
            
        Returns:
            Dictionary containing processing results and metadata
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        # Generate output path if not provided
        if output_path is None:
            pdf_name = Path(pdf_path).stem
            output_path = os.path.join(self.output_base, pdf_name)
        
        os.makedirs(output_path, exist_ok=True)
        
        print(f"[DEBUG] Processing PDF: {pdf_path}")
        print(f"[DEBUG] Output directory: {output_path}")
        
        try:
            # Run MinerU CLI command
            cmd = [
                "mineru",
                "-p", pdf_path,
                "-o", output_path,
                "-m", self.config.method
            ]
            
            print(f"[DEBUG] Running command: {' '.join(cmd)}")
            
            # Execute the command
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minutes timeout
            )
            
            if result.returncode != 0:
                print(f"[ERROR] MinerU CLI failed with return code {result.returncode}")
                print(f"[ERROR] stderr: {result.stderr}")
                raise RuntimeError(f"MinerU processing failed: {result.stderr}")
            
            print(f"[DEBUG] MinerU CLI output: {result.stdout}")
            
            # Collect processing results
            results = self._collect_results(output_path, pdf_path)
            
            return {
                "success": True,
                "input_file": pdf_path,
                "output_directory": output_path,
                "results": results,
                "stdout": result.stdout,
                "stderr": result.stderr
            }
            
        except subprocess.TimeoutExpired:
            raise RuntimeError("MinerU processing timed out after 5 minutes")
        except Exception as e:
            raise RuntimeError(f"Error during PDF processing: {str(e)}")
    
    def _collect_results(self, output_path: str, original_pdf: str) -> Dict[str, Any]:
        """
        Collect and organize processing results from output directory.
        
        Args:
            output_path: Path to MinerU output directory
            original_pdf: Path to original PDF file
            
        Returns:
            Dictionary containing organized results
        """
        results = {
            "extracted_text": [],
            "images": [],
            "tables": [],
            "formulas": [],
            "metadata": {}
        }
        
        if not os.path.exists(output_path):
            return results
        
        # Collect extracted text files
        text_files = list(Path(output_path).glob("*.txt"))
        for text_file in text_files:
            try:
                with open(text_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    results["extracted_text"].append({
                        "file": str(text_file),
                        "content": content,
                        "size": len(content)
                    })
            except Exception as e:
                print(f"[WARNING] Could not read text file {text_file}: {e}")
        
        # Collect image files
        image_extensions = ['.png', '.jpg', '.jpeg', '.tiff', '.bmp']
        for ext in image_extensions:
            image_files = list(Path(output_path).glob(f"*{ext}"))
            for img_file in image_files:
                try:
                    with Image.open(img_file) as img:
                        results["images"].append({
                            "file": str(img_file),
                            "size": img.size,
                            "mode": img.mode,
                            "format": img.format
                        })
                except Exception as e:
                    print(f"[WARNING] Could not process image {img_file}: {e}")
        
        # Collect table data (CSV files)
        csv_files = list(Path(output_path).glob("*.csv"))
        for csv_file in csv_files:
            try:
                with open(csv_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    results["tables"].append({
                        "file": str(csv_file),
                        "content": content,
                        "rows": len(content.split('\n')) - 1  # Approximate row count
                    })
            except Exception as e:
                print(f"[WARNING] Could not read CSV file {csv_file}: {e}")
        
        # Add metadata
        results["metadata"] = {
            "original_pdf": original_pdf,
            "output_directory": output_path,
            "total_text_files": len(text_files),
            "total_images": len(results["images"]),
            "total_tables": len(results["tables"]),
            "processing_timestamp": time.time()
        }
        
        return results
    
    def create_vector_database(self, results: Dict[str, Any], 
                             collection_name: str = "pdf_documents") -> chromadb.Collection:
        """
        Create a vector database from extracted text using sentence transformers.
        
        Args:
            results: Processing results from MinerU
            collection_name: Name for the ChromaDB collection
            
        Returns:
            ChromaDB collection with embedded documents
        """
        try:
            # Initialize ChromaDB client
            client = chromadb.PersistentClient(path="./chroma_db")
            
            # Create or get collection
            try:
                collection = client.get_collection(name=collection_name)
                print(f"[DEBUG] Using existing collection: {collection_name}")
            except:
                collection = client.create_collection(name=collection_name)
                print(f"[DEBUG] Created new collection: {collection_name}")
            
            # Initialize sentence transformer
            model = SentenceTransformer('all-MiniLM-L6-v2')
            
            # Process extracted text
            documents = []
            metadatas = []
            ids = []
            
            for i, text_item in enumerate(results["extracted_text"]):
                content = text_item["content"]
                if len(content.strip()) > 0:
                    documents.append(content)
                    metadatas.append({
                        "source_file": text_item["file"],
                        "content_type": "extracted_text",
                        "size": text_item["size"]
                    })
                    ids.append(f"doc_{i}")
            
            if documents:
                # Generate embeddings
                embeddings = model.encode(documents).tolist()
                
                # Add to collection
                collection.add(
                    documents=documents,
                    embeddings=embeddings,
                    metadatas=metadatas,
                    ids=ids
                )
                
                print(f"[DEBUG] Added {len(documents)} documents to vector database")
            
            return collection
            
        except Exception as e:
            print(f"[ERROR] Failed to create vector database: {e}")
            raise
    
    def search_documents(self, query: str, collection_name: str = "pdf_documents", 
                        n_results: int = 5) -> List[Dict[str, Any]]:
        """
        Search documents in the vector database.
        
        Args:
            query: Search query
            collection_name: Name of the ChromaDB collection
            n_results: Number of results to return
            
        Returns:
            List of search results
        """
        try:
            client = chromadb.PersistentClient(path="./chroma_db")
            collection = client.get_collection(name=collection_name)
            
            model = SentenceTransformer('all-MiniLM-L6-v2')
            query_embedding = model.encode([query]).tolist()
            
            results = collection.query(
                query_embeddings=query_embedding,
                n_results=n_results
            )
            
            return results
            
        except Exception as e:
            print(f"[ERROR] Failed to search documents: {e}")
            raise
