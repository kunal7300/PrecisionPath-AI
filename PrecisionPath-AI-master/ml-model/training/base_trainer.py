import os
import json
import logging
from pathlib import Path
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import matplotlib.pyplot as plt

class BaseTrainer(ABC):
    """
    Base abstract class for all model trainers
    """
    
    def __init__(
        self, 
        config_path: str, 
        model_name: str,
        data_dir: str = None,
        output_dir: str = None
    ):
        """
        Initialize the trainer
        
        Args:
            config_path: Path to the configuration file
            model_name: Name of the model
            data_dir: Directory containing the training data
            output_dir: Directory where to save outputs
        """
        self.config = self._load_config(config_path)
        self.model_name = model_name
        
        # Set up paths
        base_dir = Path(__file__).parent.parent
        self.data_dir = Path(data_dir) if data_dir else base_dir / "data"
        self.output_dir = Path(output_dir) if output_dir else base_dir / "data" / "models"
        self.output_dir.mkdir(exist_ok=True, parents=True)
        
        # Configure logging
        self._setup_logging()
        
        # Initialize training state
        self.model = None
        self.training_history = None
        self.best_val_score = -float('inf')
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """
        Load configuration from a JSON file
        
        Args:
            config_path: Path to the configuration file
            
        Returns:
            Configuration dictionary
        """
        with open(config_path, 'r') as f:
            config = json.load(f)
        return config
    
    def _setup_logging(self):
        """
        Set up logging for the training process
        """
        log_dir = self.output_dir / "logs"
        log_dir.mkdir(exist_ok=True, parents=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / f"{self.model_name}_training.log"),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(self.model_name)
    
    @abstractmethod
    def load_data(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Load and preprocess training data
        
        Returns:
            Tuple of (X_train, y_train, X_val, y_val)
        """
        pass
    
    @abstractmethod
    def build_model(self) -> Any:
        """
        Build the model architecture
        
        Returns:
            The model
        """
        pass
    
    @abstractmethod
    def train(self) -> Dict[str, List[float]]:
        """
        Train the model
        
        Returns:
            Training history
        """
        pass
    
    @abstractmethod
    def evaluate(self, X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
        """
        Evaluate the model on given data
        
        Args:
            X: Input data
            y: Target data
            
        Returns:
            Dictionary of evaluation metrics
        """
        pass
    
    def save_model(self, save_path: Optional[str] = None) -> str:
        """
        Save the trained model
        
        Args:
            save_path: Optional path to save the model. If not provided, 
                      will use the default path.
                      
        Returns:
            Path where the model was saved
        """
        if self.model is None:
            raise ValueError("No model to save. Call build_model() and train() first.")
        
        if save_path is None:
            save_path = self.output_dir / f"{self.model_name}.h5"
        
        # This should be overridden by specific trainers to handle the saving
        # of the specific model format
        self.logger.info(f"Saving model to {save_path}")
        return str(save_path)
    
    def load_model(self, model_path: str) -> Any:
        """
        Load a saved model
        
        Args:
            model_path: Path to the saved model
            
        Returns:
            The loaded model
        """
        # This should be overridden by specific trainers to handle the loading
        # of the specific model format
        self.logger.info(f"Loading model from {model_path}")
        return None
    
    def plot_training_history(self, save_path: Optional[str] = None) -> None:
        """
        Plot training history
        
        Args:
            save_path: Optional path to save the plot. If not provided,
                      will use the default path.
        """
        if self.training_history is None:
            raise ValueError("No training history available. Train the model first.")
        
        # Create a figure with multiple subplots
        plt.figure(figsize=(12, 8))
        
        # Plot all metrics
        for i, (metric_name, values) in enumerate(self.training_history.items()):
            if metric_name.startswith('val_'):
                continue  # Will plot validation metrics with their training counterparts
                
            plt.subplot(2, 2, i+1)
            plt.plot(values, label=f'Training {metric_name}')
            
            # Plot validation metrics if they exist
            val_metric_name = f'val_{metric_name}'
            if val_metric_name in self.training_history:
                plt.plot(self.training_history[val_metric_name], label=f'Validation {metric_name}')
                
            plt.title(f'{metric_name.capitalize()} during training')
            plt.xlabel('Epoch')
            plt.ylabel(metric_name)
            plt.legend()
            plt.grid(True)
        
        plt.tight_layout()
        
        # Save the plot if requested
        if save_path:
            plt.savefig(save_path)
        else:
            plt.savefig(self.output_dir / f"{self.model_name}_training_history.png")
            
        plt.close()