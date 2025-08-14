#!/usr/bin/env python3
"""
Main entry point for MinerU PDF Processing Backend

This script demonstrates how to use the MinerU processor directly
without the FastAPI server.
"""

import os
import sys
from pathlib import Path

from config import MinerUConfig
from mineru_processor import MinerUProcessor

def main():
    """Main function demonstrating MinerU PDF processing."""
    
    print("=== MinerU PDF Processing Backend ===")
    
    # Initialize configuration
    print("\n1. Initializing configuration...")
    config = MinerUConfig()
    config.save_config()
    print("✓ Configuration initialized")
    
    # Initialize processor
    print("\n2. Initializing MinerU processor...")
    processor = MinerUProcessor(config)
    print("✓ Processor initialized")
    
    # Check if model weights exist
    weights_path = os.path.join(config.weights_dir, "pdf-extract-kit-1.0")
    if not os.path.exists(weights_path):
        print("\n3. Model weights not found. Downloading...")
        try:
            processor.download_model_weights()
            print("✓ Model weights downloaded successfully")
        except Exception as e:
            print(f"✗ Failed to download model weights: {e}")
            print("Please run the download manually or check your internet connection.")
            return
    else:
        print("\n3. ✓ Model weights already exist")
    
    # Example usage
    print("\n4. Example usage:")
    print("   - Place PDF files in the 'uploads' directory")
    print("   - Use the API endpoints to process them")
    print("   - Or use the processor directly as shown below:")
    
    # Check for example PDF files
    uploads_dir = Path("uploads")
    if uploads_dir.exists():
        pdf_files = list(uploads_dir.glob("*.pdf"))
        if pdf_files:
            print(f"\n   Found {len(pdf_files)} PDF file(s) in uploads directory:")
            for pdf_file in pdf_files:
                print(f"   - {pdf_file.name}")
            
            # Process first PDF file as example
            example_pdf = pdf_files[0]
            print(f"\n5. Processing example file: {example_pdf.name}")
            
            try:
                result = processor.process_pdf(str(example_pdf))
                
                if result["success"]:
                    print("✓ PDF processing completed successfully!")
                    print(f"   Output directory: {result['output_directory']}")
                    print(f"   Extracted text files: {len(result['results']['extracted_text'])}")
                    print(f"   Extracted images: {len(result['results']['images'])}")
                    print(f"   Extracted tables: {len(result['results']['tables'])}")
                    
                    # Create vector database
                    print("\n6. Creating vector database...")
                    try:
                        collection = processor.create_vector_database(result['results'])
                        print("✓ Vector database created successfully!")
                        
                        # Example search
                        print("\n7. Example search:")
                        search_results = processor.search_documents("example query", n_results=3)
                        print(f"   Search results: {len(search_results.get('documents', []))} documents found")
                        
                    except Exception as e:
                        print(f"✗ Failed to create vector database: {e}")
                else:
                    print("✗ PDF processing failed")
                    
            except Exception as e:
                print(f"✗ Error processing PDF: {e}")
        else:
            print("\n   No PDF files found in uploads directory.")
            print("   Please add some PDF files to test the processor.")
    else:
        print("\n   Uploads directory not found. Creating...")
        uploads_dir.mkdir(exist_ok=True)
        print("   Please add PDF files to the 'uploads' directory to test the processor.")
    
    print("\n=== Setup Complete ===")
    print("\nTo start the API server, run:")
    print("   python api.py")
    print("\nOr:")
    print("   uvicorn api:app --host 0.0.0.0 --port 8000")
    
    print("\nAPI Documentation will be available at:")
    print("   http://localhost:8000/docs")

if __name__ == "__main__":
    main()
