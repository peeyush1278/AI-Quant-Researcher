import os
import glob
import gc
from loguru import logger
from typing import List, Dict, Optional, Any
from contextlib import contextmanager

try:
    from llama_cpp import Llama
except ImportError:
    Llama = None
    logger.warning("llama-cpp-python not installed. LLM features will be disabled.")

class ModelManager:
    """
    Handles automated discovery of local GGUF models and manages dynamic loading/unloading
    to stay within RAM limits. Supports Brain, Coder, and Worker roles.
    """
    def __init__(self, models_dir: str = "./models"):
        self.models_dir = models_dir
        self.available_models: Dict[str, str] = {} # Name -> Path
        self.roles: Dict[str, str] = {"brain": None, "coder": None, "worker": None}
        self.current_llm: Optional[Llama] = None
        self.current_model_path: Optional[str] = None

    def scan_models(self, force: bool = False) -> List[str]:
        """
        Scans for GGUF files in the provided directory and the workspace root.
        Uses cached results unless force=True.
        """
        if self.available_models and not force:
            return list(self.available_models.keys())

        # Try primary directory, then parent directory (if in backend/), then root
        search_paths = [
            self.models_dir,
            os.path.join(os.getcwd(), "models"),
            os.path.join(os.path.dirname(os.getcwd()), "models"),
            "../models"
        ]
        
        # Deduplicate paths and convert to absolute
        unique_paths = []
        for p in search_paths:
            abs_p = os.path.abspath(p)
            if abs_p not in unique_paths and os.path.exists(abs_p):
                unique_paths.append(abs_p)

        logger.debug(f"Scanning for models in: {unique_paths}")
        
        self.available_models = {}
        for directory in unique_paths:
            gguf_files = glob.glob(os.path.join(directory, "*.gguf"))
            for file_path in gguf_files:
                name = os.path.basename(file_path)
                if name not in self.available_models:
                    self.available_models[name] = os.path.abspath(file_path)
        
        if self.available_models:
            logger.info(f"Discovery complete. Found {len(self.available_models)} models.")
        else:
            logger.warning("No .gguf models found in any search paths.")
            
        return list(self.available_models.keys())

    def assign_roles(self):
        """
        Assigns models to specific roles based on keywords.
        """
        if not self.available_models:
            self.scan_models()

        for name, path in self.available_models.items():
            name_lower = name.lower()
            if "coder" in name_lower:
                self.roles["coder"] = path
            elif "instruct" in name_lower or "chat" in name_lower:
                # If we have multiple, the first one found or longest name? 
                # For now, just pick the first instruct model for Brain
                if not self.roles["brain"]:
                    self.roles["brain"] = path
            
        # Fallbacks: If no specialized model is found, use whatever is available
        all_paths = list(self.available_models.values())
        if not all_paths: return

        if not self.roles["brain"]:
            self.roles["brain"] = all_paths[0]
        
        if not self.roles["coder"]:
            self.roles["coder"] = self.roles["brain"]
            
        if not self.roles["worker"]:
            self.roles["worker"] = self.roles["brain"]
            
        logger.info(f"Role assignment complete. BRAIN: {os.path.basename(self.roles['brain'])}, CODER: {os.path.basename(self.roles['coder'])}")

    def _load_llama(self, model_path: str) -> Llama:
        """
        Internal method to load a Llama model via llama-cpp-python.
        """
        logger.info(f"Loading model into RAM: {os.path.basename(model_path)}...")
        return Llama(
            model_path=model_path,
            n_ctx=4096,
            n_threads=os.cpu_count(),
            verbose=False
        )

    @contextmanager
    def model_context(self, role: str = "brain"):
        """
        Context manager to use a model for a specific role. 
        Handles unloading of previous models to optimize RAM.
        """
        if not Llama:
            logger.error("llama-cpp-python not available.")
            yield None
            return

        target_path = self.roles.get(role) or self.roles.get("brain")
        
        if not target_path:
            logger.error(f"No model found for role: {role}")
            yield None
            return

        # Check if we need to swap
        if self.current_model_path != target_path:
            if self.current_llm:
                logger.info(f"Unloading model: {os.path.basename(self.current_model_path)}")
                self.current_llm = None
                gc.collect() # Force GC to free RAM
            
            self.current_llm = self._load_llama(target_path)
            self.current_model_path = target_path
            
        try:
            yield self.current_llm
        finally:
            # We keep the model in RAM for consecutive tasks
            # It will only be unloaded if the NEXT task requires a different role.
            pass

if __name__ == "__main__":
    pass
