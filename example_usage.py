#!/usr/bin/env python3
"""
Example usage script for MinerU PDF Processing Backend

This script demonstrates various ways to use the MinerU processor
and API endpoints.
"""

import os
import time
import requests
from pathlib import Path

from config import MinerUConfig
from mineru_processor import MinerUProcessor

def example_direct_processing():
    """Example of using the processor directly."""
    print("=== Direct Processing Example ===")
    
    # Initialize
    config = MinerUConfig()
    processor = MinerUProcessor(config)
    
    # Check for PDF files
    uploads_dir = Path("uploads")
    if not uploads_dir.exists():
        print("Uploads directory not found. Creating...")
        uploads_dir.mkdir(exist_ok=True)
        print("Please add PDF files to the 'uploads' directory and run again.")
        return
    
    pdf_files = list(uploads_dir.glob("*.pdf"))
    if not pdf_files:
        print("No PDF files found in uploads directory.")
        print("Please add some PDF files to test the processor.")
        return
    
    # Process first PDF
    pdf_file = pdf_files[0]
    print(f"Processing: {pdf_file.name}")
    
    try:
        # Process PDF
        result = processor.process_pdf(str(pdf_file))
        
        if result["success"]:
            print("✓ Processing completed!")
            print(f"Output directory: {result['output_directory']}")
            
            # Show extracted content
            results = result["results"]
            print(f"Text files: {len(results['extracted_text'])}")
            print(f"Images: {len(results['images'])}")
            print(f"Tables: {len(results['tables'])}")
            
            # Create vector database
            print("\nCreating vector database...")
            collection = processor.create_vector_database(results)
            print("✓ Vector database created!")
            
            # Example search
            print("\nPerforming example search...")
            search_results = processor.search_documents("example", n_results=3)
            print(f"Found {len(search_results.get('documents', []))} relevant documents")
            
        else:
            print("✗ Processing failed")
            
    except Exception as e:
        print(f"✗ Error: {e}")

def example_api_usage():
    """Example of using the API endpoints."""
    print("\n=== API Usage Example ===")
    
    base_url = "http://localhost:8000"
    
    # Check if API is running
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code != 200:
            print("API is not running. Start it with: python api.py")
            return
    except requests.exceptions.ConnectionError:
        print("API is not running. Start it with: python api.py")
        return
    
    print("✓ API is running")
    
    # Check for PDF files
    uploads_dir = Path("uploads")
    if not uploads_dir.exists():
        print("Uploads directory not found.")
        return
    
    pdf_files = list(uploads_dir.glob("*.pdf"))
    if not pdf_files:
        print("No PDF files found in uploads directory.")
        return
    
    # Upload and process PDF
    pdf_file = pdf_files[0]
    print(f"Uploading: {pdf_file.name}")
    
    try:
        with open(pdf_file, 'rb') as f:
            files = {'file': f}
            response = requests.post(f"{base_url}/upload", files=files)
        
        if response.status_code == 200:
            task_id = response.json()['task_id']
            print(f"✓ Upload successful. Task ID: {task_id}")
            
            # Monitor processing
            print("Monitoring processing...")
            while True:
                status_response = requests.get(f"{base_url}/task/{task_id}")
                status = status_response.json()
                
                print(f"Status: {status['status']}, Progress: {status.get('progress', 0):.1%}")
                
                if status['status'] in ['completed', 'failed']:
                    break
                
                time.sleep(2)
            
            if status['status'] == 'completed':
                print("✓ Processing completed!")
                
                # Download results
                print("Downloading results...")
                download_response = requests.get(f"{base_url}/download/{task_id}")
                
                if download_response.status_code == 200:
                    output_file = f"results_{task_id}.zip"
                    with open(output_file, 'wb') as f:
                        f.write(download_response.content)
                    print(f"✓ Results downloaded to: {output_file}")
                
                # Example search
                print("\nPerforming example search...")
                search_data = {
                    "query": "example search query",
                    "collection_name": "pdf_documents",
                    "n_results": 3
                }
                
                search_response = requests.post(f"{base_url}/search", json=search_data)
                if search_response.status_code == 200:
                    search_results = search_response.json()
                    print(f"✓ Search completed. Found {search_results['total_results']} results")
                else:
                    print(f"✗ Search failed: {search_response.text}")
            
            else:
                print(f"✗ Processing failed: {status.get('error', 'Unknown error')}")
        
        else:
            print(f"✗ Upload failed: {response.text}")
    
    except Exception as e:
        print(f"✗ Error: {e}")

def example_batch_processing():
    """Example of batch processing multiple PDFs."""
    print("\n=== Batch Processing Example ===")
    
    config = MinerUConfig()
    processor = MinerUProcessor(config)
    
    uploads_dir = Path("uploads")
    if not uploads_dir.exists():
        print("Uploads directory not found.")
        return
    
    pdf_files = list(uploads_dir.glob("*.pdf"))
    if len(pdf_files) < 2:
        print("Need at least 2 PDF files for batch processing example.")
        return
    
    print(f"Processing {len(pdf_files)} PDF files...")
    
    results = []
    for i, pdf_file in enumerate(pdf_files):
        print(f"\nProcessing {i+1}/{len(pdf_files)}: {pdf_file.name}")
        
        try:
            result = processor.process_pdf(str(pdf_file))
            if result["success"]:
                results.append(result)
                print("✓ Success")
            else:
                print("✗ Failed")
        except Exception as e:
            print(f"✗ Error: {e}")
    
    print(f"\nBatch processing completed. {len(results)}/{len(pdf_files)} files processed successfully.")
    
    # Create combined vector database
    if results:
        print("\nCreating combined vector database...")
        try:
            # Combine all results
            combined_results = {
                "extracted_text": [],
                "images": [],
                "tables": [],
                "formulas": [],
                "metadata": {}
            }
            
            for result in results:
                combined_results["extracted_text"].extend(result["results"]["extracted_text"])
                combined_results["images"].extend(result["results"]["images"])
                combined_results["tables"].extend(result["results"]["tables"])
                combined_results["formulas"].extend(result["results"]["formulas"])
            
            # Create vector database
            collection = processor.create_vector_database(combined_results, "batch_processing")
            print("✓ Combined vector database created!")
            
            # Example search across all documents
            search_results = processor.search_documents("document", collection_name="batch_processing", n_results=5)
            print(f"✓ Search across all documents found {len(search_results.get('documents', []))} results")
            
        except Exception as e:
            print(f"✗ Error creating combined database: {e}")

def example_configuration():
    """Example of custom configuration."""
    print("\n=== Configuration Example ===")
    
    # Create custom configuration
    config = MinerUConfig()
    
    # Modify settings
    config.update_device_mode("cpu")  # Use CPU instead of CUDA
    config.update_vram_size(4)        # Set VRAM to 4GB
    
    # Save configuration
    config.save_config()
    print("✓ Custom configuration saved")
    
    # Show current configuration
    print("\nCurrent configuration:")
    config_dict = config.get_mineru_config()
    for key, value in config_dict.items():
        print(f"  {key}: {value}")

def main():
    """Main function running all examples."""
    print("MinerU PDF Processing Backend - Example Usage")
    print("=" * 50)
    
    # Run examples
    example_direct_processing()
    example_api_usage()
    example_batch_processing()
    example_configuration()
    
    print("\n" + "=" * 50)
    print("Example usage completed!")
    print("\nTo start the API server, run:")
    print("  python api.py")
    print("\nAPI documentation will be available at:")
    print("  http://localhost:8000/docs")

if __name__ == "__main__":
    main()
