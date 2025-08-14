#!/usr/bin/env python3
"""
Test script for MinerU PDF Processing Backend

This script tests the basic setup and functionality of the system.
"""

import os
import sys
import importlib
from pathlib import Path

def test_imports():
    """Test if all required modules can be imported."""
    print("Testing imports...")
    
    required_modules = [
        'fastapi',
        'uvicorn',
        'requests',
        'huggingface_hub',
        'sentence_transformers',
        'chromadb',
        'PIL',
        'matplotlib',
        'pydantic'
    ]
    
    failed_imports = []
    for module in required_modules:
        try:
            importlib.import_module(module)
            print(f"✓ {module}")
        except ImportError as e:
            print(f"✗ {module}: {e}")
            failed_imports.append(module)
    
    if failed_imports:
        print(f"\nFailed to import: {failed_imports}")
        print("Please install missing dependencies:")
        print("pip install -r requirements.txt")
        return False
    
    print("✓ All imports successful")
    return True

def test_local_imports():
    """Test if local modules can be imported."""
    print("\nTesting local imports...")
    
    local_modules = [
        'config',
        'mineru_processor'
    ]
    
    failed_imports = []
    for module in local_modules:
        try:
            importlib.import_module(module)
            print(f"✓ {module}")
        except ImportError as e:
            print(f"✗ {module}: {e}")
            failed_imports.append(module)
    
    if failed_imports:
        print(f"\nFailed to import local modules: {failed_imports}")
        return False
    
    print("✓ All local imports successful")
    return True

def test_configuration():
    """Test configuration setup."""
    print("\nTesting configuration...")
    
    try:
        from config import MinerUConfig
        
        config = MinerUConfig()
        config.save_config()
        
        # Check if directories were created
        required_dirs = [
            'uploads',
            'output',
            'models',
            'config',
            'temp'
        ]
        
        for dir_name in required_dirs:
            if Path(dir_name).exists():
                print(f"✓ Directory created: {dir_name}")
            else:
                print(f"✗ Directory missing: {dir_name}")
                return False
        
        # Check if config file was created
        config_files = [
            'config/magic-pdf.json',
            'magic-pdf.json'
        ]
        
        for config_file in config_files:
            if Path(config_file).exists():
                print(f"✓ Config file created: {config_file}")
            else:
                print(f"✗ Config file missing: {config_file}")
                return False
        
        print("✓ Configuration test passed")
        return True
        
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

def test_processor_initialization():
    """Test processor initialization."""
    print("\nTesting processor initialization...")
    
    try:
        from config import MinerUConfig
        from mineru_processor import MinerUProcessor
        
        config = MinerUConfig()
        processor = MinerUProcessor(config)
        
        print("✓ Processor initialized successfully")
        return True
        
    except Exception as e:
        print(f"✗ Processor initialization failed: {e}")
        return False

def test_api_import():
    """Test API import."""
    print("\nTesting API import...")
    
    try:
        # Import without running the server
        import api
        print("✓ API module imported successfully")
        return True
        
    except Exception as e:
        print(f"✗ API import failed: {e}")
        return False

def test_mineru_cli():
    """Test if MinerU CLI is available."""
    print("\nTesting MinerU CLI availability...")
    
    try:
        import subprocess
        result = subprocess.run(['mineru', '--help'], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✓ MinerU CLI is available")
            return True
        else:
            print("✗ MinerU CLI not working properly")
            return False
            
    except FileNotFoundError:
        print("✗ MinerU CLI not found. Please install MinerU:")
        print("pip install 'mineru[core]'")
        return False
    except subprocess.TimeoutExpired:
        print("✗ MinerU CLI timeout")
        return False
    except Exception as e:
        print(f"✗ MinerU CLI test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("MinerU PDF Processing Backend - Setup Test")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_local_imports,
        test_configuration,
        test_processor_initialization,
        test_api_import,
        test_mineru_cli
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All tests passed! The system is ready to use.")
        print("\nNext steps:")
        print("1. Add PDF files to the 'uploads' directory")
        print("2. Run: python main.py")
        print("3. Or start the API: python api.py")
    else:
        print("✗ Some tests failed. Please fix the issues above.")
        print("\nCommon solutions:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Install MinerU: pip install 'mineru[core]'")
        print("3. Check Python version (requires 3.8+)")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
