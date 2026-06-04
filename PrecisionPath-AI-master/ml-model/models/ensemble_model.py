"""
Ensemble Model Implementation for PrecisionPath AI
Combines multiple models for improved accuracy and robustness
"""

import numpy as np
import tensorflow as tf
from typing import List, Dict, Any, Optional, Union, Tuple
import logging

from .base_model import BaseModel

class EnsembleModel(BaseModel):
    """
    Ensemble model that combines predictions from multiple underlying models
    using various ensemble strategies (voting, averaging, stacking)
    """
    
    def __init__(
        self,
        models: List[BaseModel],
        ensemble_strategy: str = "weighted_average",
        weights: Optional[List[float]] = None,
        name: str = "ensemble_model",
        **kwargs
    ):
        """
        Initialize the ensemble model
        
        Args:
            models: List of models to ensemble
            ensemble_strategy: Strategy for ensembling ('voting', 'average', 'weighted_average', or 'stacked')
            weights: Weights for each model (only used with weighted_average)
            name: Name of the ensemble model
            **kwargs: Additional arguments passed to the base model
        """
        super().__init__(name=name, **kwargs)
        
        self.models = models
        self.num_models = len(models)
        self.ensemble_strategy = ensemble_strategy
        
        # Initialize weights if not provided
        if weights is None:
            self.weights = [1.0 / self.num_models] * self.num_models
        else:
            if len(weights) != self.num_models:
                raise ValueError(f"Number of weights ({len(weights)}) must match number of models ({self.num_models})")
            # Normalize weights
            total = sum(weights)
            self.weights = [w / total for w in weights]
        
        # Meta-model for stacking (initialized during training)
        self.meta_model = None
    
    def build(self, input_shape: Union[Tuple, List[Tuple]]) -> None:
        """
        Build each model in the ensemble
        
        Args:
            input_shape: Input shape for the models
        """
        for model in self.models:
            if not model.built:
                model.build(input_shape)
    
    def train(
        self,
        train_data: tf.data.Dataset,
        val_data: tf.data.Dataset,
        epochs: int,
        callbacks: List[tf.keras.callbacks.Callback] = None,
    ) -> Dict[str, Any]:
        """
        Train the ensemble model
        
        Args:
            train_data: Training dataset
            val_data: Validation dataset
            epochs: Number of epochs to train
            callbacks: List of Keras callbacks
            
        Returns:
            Dictionary with training history
        """
        logging.info(f"Training ensemble model with {self.num_models} base models")
        
        # Train each individual model
        histories = []
        for i, model in enumerate(self.models):
            logging.info(f"Training model {i+1}/{self.num_models}: {model.name}")
            history = model.train(train_data, val_data, epochs, callbacks)
            histories.append(history)
        
        # For stacked ensembling, we need to train a meta-model
        if self.ensemble_strategy == "stacked":
            logging.info("Training meta-model for stacked ensembling")
            self._train_meta_model(train_data, val_data)
        
        # Return the combined history
        return {
            "ensemble_history": histories,
            "ensemble_strategy": self.ensemble_strategy
        }
    
    def _train_meta_model(self, train_data, val_data):
        """Train a meta-model for stacked ensembling"""
        # Generate base model predictions for training the meta-model
        train_base_preds = []
        val_base_preds = []
        
        # Get predictions from each base model
        for model in self.models:
            train_preds = model.predict(train_data)
            val_preds = model.predict(val_data)
            
            train_base_preds.append(train_preds)
            val_base_preds.append(val_preds)
        
        # Stack predictions along a new axis
        train_meta_features = np.stack(train_base_preds, axis=1)
        val_meta_features = np.stack(val_base_preds, axis=1)
        
        # Extract labels
        train_labels = np.concatenate([y for _, y in train_data], axis=0)
        val_labels = np.concatenate([y for _, y in val_data], axis=0)
        
        # Define a simple meta model
        input_shape = train_meta_features.shape[1:]
        
        self.meta_model = tf.keras.Sequential([
            tf.keras.layers.Input(shape=input_shape),
            tf.keras.layers.Dense(64, activation="relu"),
            tf.keras.layers.Dropout(0.3),
            tf.keras.layers.Dense(self.models[0].output_shape, activation="softmax")
        ])
        
        self.meta_model.compile(
            optimizer="adam",
            loss="categorical_crossentropy",
            metrics=["accuracy"]
        )
        
        # Train the meta model
        self.meta_model.fit(
            train_meta_features,
            train_labels,
            validation_data=(val_meta_features, val_labels),
            epochs=20,
            batch_size=32,
            verbose=1
        )
    
    def predict(self, data: Union[np.ndarray, tf.data.Dataset]) -> np.ndarray:
        """
        Make predictions with the ensemble model
        
        Args:
            data: Input data for predictions
            
        Returns:
            Model predictions
        """
        # Get predictions from all models
        predictions = []
        for model in self.models:
            model_preds = model.predict(data)
            predictions.append(model_preds)
        
        # Apply the appropriate ensemble strategy
        if self.ensemble_strategy == "voting":
            # For classification, take the most frequently predicted class
            pred_classes = np.argmax(predictions, axis=2)
            final_preds = np.zeros_like(predictions[0])
            
            for i in range(len(predictions[0])):
                class_counts = np.bincount(pred_classes[i])
                majority_class = np.argmax(class_counts)
                final_preds[i, majority_class] = 1.0
                
            return final_preds
            
        elif self.ensemble_strategy == "average":
            # Simple averaging of probabilities
            return np.mean(predictions, axis=0)
            
        elif self.ensemble_strategy == "weighted_average":
            # Weighted average of probabilities
            weighted_preds = np.zeros_like(predictions[0])
            for i, preds in enumerate(predictions):
                weighted_preds += preds * self.weights[i]
            return weighted_preds
            
        elif self.ensemble_strategy == "stacked":
            # Use the meta-model for final predictions
            if self.meta_model is None:
                raise ValueError("Meta-model for stacked ensembling hasn't been trained")
                
            # Stack predictions along a new axis
            stacked_preds = np.stack(predictions, axis=1)
            return self.meta_model.predict(stacked_preds)
        
        else:
            raise ValueError(f"Unknown ensemble strategy: {self.ensemble_strategy}")
    
    def save(self, path: str) -> None:
        """
        Save the ensemble model to disk
        
        Args:
            path: Base path to save the model
        """
        # Create directory for the ensemble
        import os
        os.makedirs(path, exist_ok=True)
        
        # Save configuration
        import json
        config = {
            "ensemble_strategy": self.ensemble_strategy,
            "weights": self.weights,
            "model_names": [model.name for model in self.models],
            "name": self.name
        }
        
        with open(os.path.join(path, "ensemble_config.json"), 'w') as f:
            json.dump(config, f)
        
        # Save each base model
        for i, model in enumerate(self.models):
            model_path = os.path.join(path, f"model_{i}")
            model.save(model_path)
        
        # Save meta-model if it exists
        if self.meta_model is not None:
            self.meta_model.save(os.path.join(path, "meta_model"))
    
    @classmethod
    def load(cls, path: str) -> 'EnsembleModel':
        """
        Load an ensemble model from disk
        
        Args:
            path: Path to the saved model
            
        Returns:
            Loaded ensemble model
        """
        import os
        import json
        
        # Load configuration
        with open(os.path.join(path, "ensemble_config.json"), 'r') as f:
            config = json.load(f)
        
        # Load each base model
        models = []
        i = 0
        while os.path.exists(os.path.join(path, f"model_{i}")):
            model_path = os.path.join(path, f"model_{i}")
            model = BaseModel.load(model_path)
            models.append(model)
            i += 1
        
        # Create ensemble model
        ensemble = cls(
            models=models,
            ensemble_strategy=config["ensemble_strategy"],
            weights=config["weights"],
            name=config["name"]
        )
        
        # Load meta-model if it exists
        meta_model_path = os.path.join(path, "meta_model")
        if os.path.exists(meta_model_path):
            ensemble.meta_model = tf.keras.models.load_model(meta_model_path)
        
        return ensemble