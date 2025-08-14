import os
import json
from pathlib import Path
from typing import Optional

class MinerUConfig:
    def __init__(self, config_path: str = "config/magic-pdf.json"):
        self.config_path = config_path
        self.weights_dir = "models/pdf_extract_kit_models"
        self.output_base = "output/mineru_output"
        self.device_mode = "cuda"  # or "cpu"
        self.virtual_vram_size = 8
        self.method = "auto"
        self.backend = "pipeline"
        self.formula_enable = True
        self.table_enable = True
        self.start_page = 0
        self.end_page = None
        
        # Create necessary directories
        self._create_directories()
        
    def _create_directories(self):
        """Create necessary directories for the application."""
        directories = [
            self.weights_dir,
            self.output_base,
            "config",
            "uploads",
            "temp"
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
    
    def get_mineru_config(self) -> dict:
        """Get MinerU configuration dictionary."""
        return {
            "weights_path": self.weights_dir,
            "device-mode": self.device_mode,
            "models_dir": self.weights_dir,
            "models-dir": self.weights_dir,
            "virtual-vram-size": self.virtual_vram_size,
            "method": self.method,
            "backend": self.backend,
            "formula-enable": self.formula_enable,
            "table-enable": self.table_enable,
            "start-page": self.start_page,
            "end-page": self.end_page
        }
    
    def save_config(self):
        """Save configuration to file."""
        config_data = self.get_mineru_config()
        with open(self.config_path, "w") as f:
            json.dump(config_data, f, indent=2)
        
        # Also save to root directory for MinerU CLI
        root_config_path = "magic-pdf.json"
        with open(root_config_path, "w") as f:
            json.dump(config_data, f, indent=2)
        
        print(f"[DEBUG] MinerU config written to {self.config_path} and {root_config_path}")
    
    def update_device_mode(self, device_mode: str):
        """Update device mode (cuda/cpu)."""
        self.device_mode = device_mode
    
    def update_vram_size(self, vram_size: int):
        """Update virtual VRAM size."""
        self.virtual_vram_size = vram_size
    
    def get_upload_path(self, filename: str) -> str:
        """Get upload path for a file."""
        return os.path.join("uploads", filename)
    
    def get_output_path(self, filename: str) -> str:
        """Get output path for a processed file."""
        base_name = Path(filename).stem
        return os.path.join(self.output_base, base_name)
