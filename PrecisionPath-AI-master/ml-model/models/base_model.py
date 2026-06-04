from abc import ABC, abstractmethod
from typing import Dict, Any, List, Union, Optional, Tuple
import tensorflow as tf
import logging
import os
import json
import numpy as np

class BaseModel(ABC):
    """
    Base abstract class for all ML models with transfer learning support
    """
    
    def __init__(
        self, 
        name: str,
        input_shape: Optional[Tuple[int, ...]] = None,
        output_shape: int = None,
        model_path: str = None,
        pretrained_model: str = None,
        trainable_layers: int = -1,
    ):
        """
        Initialize the model
        
        Args:
            name: Name of the model
            input_shape: Input shape of the model (H, W, C)
            output_shape: Output shape (number of classes)
            model_path: Path to the model weights
            pretrained_model: Name of pretrained model to use for transfer learning
            trainable_layers: Number of layers to make trainable for transfer learning
                             (-1 means all layers are trainable)
        """
        self.name = name
        self.model_path = model_path
        self.input_shape = input_shape
        self.output_shape = output_shape
        self.pretrained_model = pretrained_model
        self.trainable_layers = trainable_layers
        self.model = None
        self.built = False
        
        # Load model if path is provided
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)
      def build(self, input_shape: Union[Tuple, List[Tuple]]) -> None:
        """
        Build the model architecture
        
        Args:
            input_shape: Shape of the input data
        """
        if self.built:
            logging.info(f"Model {self.name} already built")
            return

        # If using pretrained model, initialize it
        if self.pretrained_model:
            self._initialize_pretrained_model(input_shape)
        else:
            self._build_model_architecture(input_shape)
            
        self.built = True
        logging.info(f"Built model {self.name}")
    
    def _initialize_pretrained_model(self, input_shape: Union[Tuple, List[Tuple]]) -> None:
        """
        Initialize a pretrained model for transfer learning
        
        Args:
            input_shape: Shape of input data
        """
        logging.info(f"Initializing pretrained model: {self.pretrained_model}")
        
        # Dictionary of available pretrained models
        pretrained_models = {
            # Medical imaging specific models
            "densenet-121-medical": {
                "loader": lambda: tf.keras.applications.DenseNet121(
                    include_top=False,
                    weights=None,
                    input_shape=input_shape
                ),
                "weights_url": "https://storage.googleapis.com/precisionpath-models/densenet121_medical.h5"
            },
            # Standard TF models with ImageNet weights
            "densenet121": {
                "loader": lambda: tf.keras.applications.DenseNet121(
                    include_top=False,
                    weights="imagenet",
                    input_shape=input_shape
                )
            },
            "resnet50": {
                "loader": lambda: tf.keras.applications.ResNet50(
                    include_top=False,
                    weights="imagenet",
                    input_shape=input_shape
                )
            },
            "efficientnetb0": {
                "loader": lambda: tf.keras.applications.EfficientNetB0(
                    include_top=False,
                    weights="imagenet",
                    input_shape=input_shape
                )
            },
            "efficientnetb4": {
                "loader": lambda: tf.keras.applications.EfficientNetB4(
                    include_top=False,
                    weights="imagenet",
                    input_shape=input_shape
                )
            }
        }
        
        if self.pretrained_model not in pretrained_models:
            raise ValueError(f"Unknown pretrained model: {self.pretrained_model}. "
                            f"Available models: {list(pretrained_models.keys())}")
        
        # Load the base model
        base_model = pretrained_models[self.pretrained_model]["loader"]()
        
        # Load medical-specific weights if needed
        if "weights_url" in pretrained_models[self.pretrained_model]:
            weights_path = self._download_weights(
                pretrained_models[self.pretrained_model]["weights_url"],
                self.pretrained_model
            )
            base_model.load_weights(weights_path)
            
        # Configure which layers are trainable
        if self.trainable_layers == -1:
            base_model.trainable = True
        else:
            base_model.trainable = False
            # Make the last n layers trainable
            for layer in base_model.layers[-self.trainable_layers:]:
                layer.trainable = True
        
        # Add classification head
        x = base_model.output
        x = tf.keras.layers.GlobalAveragePooling2D()(x)
        x = tf.keras.layers.Dense(1024, activation='relu')(x)
        x = tf.keras.layers.Dropout(0.3)(x)
        outputs = tf.keras.layers.Dense(self.output_shape, activation='softmax')(x)
        
        # Create the full model
        self.model = tf.keras.Model(inputs=base_model.input, outputs=outputs)
        
        # Compile the model
        self.model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=0.0001),
            loss='categorical_crossentropy',
            metrics=['accuracy']
        )
    
    def _download_weights(self, url: str, model_name: str) -> str:
        """
        Download pretrained weights from URL
        
        Args:
            url: URL to download weights from
            model_name: Name of model for saving weights
            
        Returns:
            Path to downloaded weights file
        """
        import requests
        import os
        
        # Create directory for weights if it doesn't exist
        weights_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'models')
        os.makedirs(weights_dir, exist_ok=True)
        
        # Path to save weights
        weights_path = os.path.join(weights_dir, f"{model_name}.h5")
        
        # Download if not already available
        if not os.path.exists(weights_path):
            logging.info(f"Downloading weights for {model_name} from {url}")
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            with open(weights_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
        
        return weights_path
        
    @abstractmethod
    def _build_model_architecture(self, input_shape: Union[Tuple, List[Tuple]]) -> None:
        """
        Build custom model architecture
        
        Args:
            input_shape: Shape of input data
        """
        pass
    
    def load_model(self, model_path: str) -> None:
        """
        Load the model from a file
        
        Args:
            model_path: Path to the model weights
        """
        try:
            self.model = tf.keras.models.load_model(model_path)
            self.built = True
            logging.info(f"Loaded model from {model_path}")
        except Exception as e:
            logging.error(f"Failed to load model from {model_path}: {e}")
            raise
    
    def train(
        self,
        train_data: tf.data.Dataset,
        val_data: tf.data.Dataset,
        epochs: int,
        callbacks: List[tf.keras.callbacks.Callback] = None,
    ) -> Dict[str, Any]:
        """
        Train the model
        
        Args:
            train_data: Training dataset
            val_data: Validation dataset
            epochs: Number of epochs to train
            callbacks: List of Keras callbacks
            
        Returns:
            Dictionary with training history
        """
        if not self.built:
            raise ValueError("Model must be built before training")
        
        # Use default callbacks if none are provided
        if callbacks is None:
            callbacks = [
                tf.keras.callbacks.EarlyStopping(patience=10, restore_best_weights=True),
                tf.keras.callbacks.ReduceLROnPlateau(factor=0.1, patience=5)
            ]
        
        history = self.model.fit(
            train_data,
            validation_data=val_data,
            epochs=epochs,
            callbacks=callbacks
        )
        
        return history.history
    
    def predict(self, data: Union[np.ndarray, tf.data.Dataset]) -> np.ndarray:
        """
        Make a prediction using the model
        
        Args:
            data: Image data to make predictions on
            
        Returns:
            Model predictions
        """
        pass
      def preprocess(self, image_data: np.ndarray) -> np.ndarray:
        """
        Default preprocessing method
        
        Args:
            image_data: Raw image data
            
        Returns:
            Preprocessed image data
        """
        # Basic preprocessing - override in subclasses for specific needs
        # Ensure input is float32 normalized to [0,1]
        image_data = image_data.astype(np.float32)
        if image_data.max() > 1.0:
            image_data = image_data / 255.0
        return image_data
    
    def postprocess(self, predictions: np.ndarray) -> Dict[str, Any]:
        """
        Default postprocessing method
        
        Args:
            predictions: Raw prediction from the model
            
        Returns:
            Processed prediction results with class probabilities
        """
        # Basic postprocessing - override in subclasses for specific needs
        if len(predictions.shape) == 1:
            predictions = np.expand_dims(predictions, axis=0)
            
        # Get the predicted class and confidence
        predicted_class = np.argmax(predictions, axis=-1)
        confidence = np.max(predictions, axis=-1)
        
        return {
            "predicted_class": predicted_class.tolist(),
            "confidence": confidence.tolist(),
            "probabilities": predictions.tolist()
        }
    
    def predict_batch(self, batch_data: List[np.ndarray]) -> List[Dict[str, Any]]:
        """
        Make predictions on a batch of images
        
        Args:
            batch_data: List of image data
            
        Returns:
            List of prediction results
        """
        # Preprocess entire batch at once
        processed_batch = np.array([self.preprocess(img) for img in batch_data])
        
        # Run prediction
        batch_predictions = self.model.predict(processed_batch)
        
        # Postprocess each prediction
        results = []
        for i, prediction in enumerate(batch_predictions):
            results.append(self.postprocess(prediction))
            
        return results
        
    def save(self, path: str) -> None:
        """
        Save the model to disk
        
        Args:
            path: Path to save the model
        """
        if not self.built or self.model is None:
            raise ValueError("Cannot save unbuilt model")
            
        os.makedirs(path, exist_ok=True)
        
        # Save model architecture and weights
        model_path = os.path.join(path, "model.h5")
        self.model.save(model_path)
        
        # Save model metadata
        metadata = {
            "name": self.name,
            "input_shape": self.input_shape,
            "output_shape": self.output_shape,
            "pretrained_model": self.pretrained_model,
            "trainable_layers": self.trainable_layers
        }
        
        with open(os.path.join(path, "metadata.json"), 'w') as f:
            json.dump(metadata, f)
            
        logging.info(f"Model saved to {path}")
    
    @classmethod
    def load(cls, path: str) -> 'BaseModel':
        """
        Load a model from disk
        
        Args:
            path: Path to load the model from
            
        Returns:
            Loaded model
        """
        # Load metadata
        with open(os.path.join(path, "metadata.json"), 'r') as f:
            metadata = json.load(f)
        
        # Create model instance
        model_instance = cls(**metadata)
        
        # Load the model
        model_instance.load_model(os.path.join(path, "model.h5"))
        
        return model_instance
