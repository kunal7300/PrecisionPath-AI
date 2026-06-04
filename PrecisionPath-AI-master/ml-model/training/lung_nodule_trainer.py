import os
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import cv2
import glob
import tensorflow as tf
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Conv2D, MaxPooling2D, UpSampling2D, concatenate, Dropout
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split

from .base_trainer import BaseTrainer

class LungNoduleTrainer(BaseTrainer):
    """
    Trainer for lung nodule detection model
    """
    
    def __init__(
        self, 
        config_path: str,
        data_dir: str = None,
        output_dir: str = None
    ):
        """
        Initialize the lung nodule trainer
        
        Args:
            config_path: Path to the configuration file
            data_dir: Directory containing the training data
            output_dir: Directory where to save outputs
        """
        super().__init__(config_path, "lung_nodule_detector", data_dir, output_dir)
        
    def load_data(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Load and preprocess training data
        
        Returns:
            Tuple of (X_train, y_train, X_val, y_val)
        """
        self.logger.info("Loading lung nodule data...")
        
        # In a real implementation, this would load DICOM images and annotations
        # For this example, we'll generate synthetic data
        
        # Load parameters from config
        num_samples = self.config.get("num_samples", 200)
        image_size = self.config.get("image_size", (512, 512))
        val_split = self.config.get("validation_split", 0.2)
        
        # Generate synthetic data
        X = self._generate_synthetic_ct_scans(num_samples, image_size)
        y = self._generate_synthetic_annotations(X)
        
        # Split into training and validation sets
        X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=val_split, random_state=42)
        
        self.logger.info(f"Loaded {len(X_train)} training samples and {len(X_val)} validation samples")
        
        return X_train, y_train, X_val, y_val
    
    def _generate_synthetic_ct_scans(self, num_samples: int, image_size: Tuple[int, int]) -> np.ndarray:
        """
        Generate synthetic CT scan images for training
        
        Args:
            num_samples: Number of samples to generate
            image_size: Size of the images
            
        Returns:
            Array of synthetic images
        """
        self.logger.info(f"Generating {num_samples} synthetic CT scan images...")
        
        images = np.zeros((num_samples, image_size[0], image_size[1]), dtype=np.float32)
        
        for i in range(num_samples):
            # Create a basic chest structure
            image = np.random.normal(-800, 50, image_size).astype(np.float32)
            
            # Create a body shape (ellipse)
            center_x, center_y = image_size[1] // 2, image_size[0] // 2
            for y in range(image_size[0]):
                for x in range(image_size[1]):
                    # Create elliptical body shape
                    if ((x - center_x)**2 / (center_x*0.9)**2 + 
                        (y - center_y)**2 / (center_y*0.8)**2) < 1:
                        # Inside the body
                        image[y, x] = np.random.normal(40, 10)  # Soft tissue
                    else:
                        # Outside the body (air)
                        image[y, x] = np.random.normal(-1000, 20)
                        
            # Create lung shapes (two ellipses)
            left_lung_x, right_lung_x = center_x - center_x//2, center_x + center_x//2
            lung_y = center_y - center_y//4
            
            for y in range(image_size[0]):
                for x in range(image_size[1]):
                    # Left lung
                    if ((x - left_lung_x)**2 / (center_x*0.25)**2 + 
                        (y - lung_y)**2 / (center_y*0.4)**2) < 1:
                        # Inside the lung (air)
                        image[y, x] = np.random.normal(-800, 30)
                        
                    # Right lung
                    if ((x - right_lung_x)**2 / (center_x*0.25)**2 + 
                        (y - lung_y)**2 / (center_y*0.4)**2) < 1:
                        # Inside the lung (air)
                        image[y, x] = np.random.normal(-800, 30)
            
            # Normalize to [0, 1] for the model
            min_val, max_val = -1000, 400  # Typical HU range for CT
            image = np.clip(image, min_val, max_val)
            image = (image - min_val) / (max_val - min_val)
            
            images[i] = image
            
        return images
    
    def _generate_synthetic_annotations(self, images: np.ndarray) -> np.ndarray:
        """
        Generate synthetic nodule annotations based on the CT images
        
        Args:
            images: The CT scan images
            
        Returns:
            Binary masks with nodules
        """
        num_samples, height, width = images.shape
        masks = np.zeros((num_samples, height, width), dtype=np.float32)
        
        for i in range(num_samples):
            # Decide if this sample has a nodule (70% probability)
            has_nodule = np.random.choice([True, False], p=[0.7, 0.3])
            
            if has_nodule:
                # Find areas that look like lungs (lower intensity)
                lung_mask = images[i] < 0.3
                
                # Find indices of lung pixels
                lung_indices = np.where(lung_mask)
                
                if len(lung_indices[0]) > 0:
                    # Pick a random location in the lungs for the nodule
                    idx = np.random.randint(0, len(lung_indices[0]))
                    nodule_y, nodule_x = lung_indices[0][idx], lung_indices[1][idx]
                    
                    # Create a nodule with random size
                    nodule_size = np.random.randint(5, 20)
                    
                    # Draw the nodule on the mask
                    y_indices, x_indices = np.ogrid[:height, :width]
                    dist_from_center = np.sqrt((y_indices - nodule_y)**2 + (x_indices - nodule_x)**2)
                    nodule_mask = dist_from_center <= nodule_size
                    masks[i][nodule_mask] = 1
        
        return masks
    
    def build_model(self) -> Model:
        """
        Build a U-Net model for lung nodule detection
        
        Returns:
            The model
        """
        self.logger.info("Building lung nodule detection model...")
        
        # Get model parameters from config
        input_size = self.config.get("input_size", (512, 512, 1))
        base_filters = self.config.get("base_filters", 16)
        dropout_rate = self.config.get("dropout_rate", 0.2)
        
        # Input layer
        inputs = Input(input_size)
        
        # Contracting path (encoder)
        conv1 = Conv2D(base_filters, 3, activation='relu', padding='same')(inputs)
        conv1 = Conv2D(base_filters, 3, activation='relu', padding='same')(conv1)
        pool1 = MaxPooling2D(pool_size=(2, 2))(conv1)
        
        conv2 = Conv2D(base_filters*2, 3, activation='relu', padding='same')(pool1)
        conv2 = Conv2D(base_filters*2, 3, activation='relu', padding='same')(conv2)
        pool2 = MaxPooling2D(pool_size=(2, 2))(conv2)
        
        conv3 = Conv2D(base_filters*4, 3, activation='relu', padding='same')(pool2)
        conv3 = Conv2D(base_filters*4, 3, activation='relu', padding='same')(conv3)
        pool3 = MaxPooling2D(pool_size=(2, 2))(conv3)
        
        conv4 = Conv2D(base_filters*8, 3, activation='relu', padding='same')(pool3)
        conv4 = Conv2D(base_filters*8, 3, activation='relu', padding='same')(conv4)
        drop4 = Dropout(dropout_rate)(conv4)
        pool4 = MaxPooling2D(pool_size=(2, 2))(drop4)
        
        # Bottom
        conv5 = Conv2D(base_filters*16, 3, activation='relu', padding='same')(pool4)
        conv5 = Conv2D(base_filters*16, 3, activation='relu', padding='same')(conv5)
        drop5 = Dropout(dropout_rate)(conv5)
        
        # Expanding path (decoder)
        up6 = Conv2D(base_filters*8, 2, activation='relu', padding='same')(
            UpSampling2D(size=(2, 2))(drop5))
        merge6 = concatenate([drop4, up6], axis=3)
        conv6 = Conv2D(base_filters*8, 3, activation='relu', padding='same')(merge6)
        conv6 = Conv2D(base_filters*8, 3, activation='relu', padding='same')(conv6)
        
        up7 = Conv2D(base_filters*4, 2, activation='relu', padding='same')(
            UpSampling2D(size=(2, 2))(conv6))
        merge7 = concatenate([conv3, up7], axis=3)
        conv7 = Conv2D(base_filters*4, 3, activation='relu', padding='same')(merge7)
        conv7 = Conv2D(base_filters*4, 3, activation='relu', padding='same')(conv7)
        
        up8 = Conv2D(base_filters*2, 2, activation='relu', padding='same')(
            UpSampling2D(size=(2, 2))(conv7))
        merge8 = concatenate([conv2, up8], axis=3)
        conv8 = Conv2D(base_filters*2, 3, activation='relu', padding='same')(merge8)
        conv8 = Conv2D(base_filters*2, 3, activation='relu', padding='same')(conv8)
        
        up9 = Conv2D(base_filters, 2, activation='relu', padding='same')(
            UpSampling2D(size=(2, 2))(conv8))
        merge9 = concatenate([conv1, up9], axis=3)
        conv9 = Conv2D(base_filters, 3, activation='relu', padding='same')(merge9)
        conv9 = Conv2D(base_filters, 3, activation='relu', padding='same')(conv9)
        
        # Output layer
        outputs = Conv2D(1, 1, activation='sigmoid')(conv9)
        
        # Create model
        model = Model(inputs=inputs, outputs=outputs)
        
        # Compile model
        learning_rate = self.config.get("learning_rate", 1e-4)
        model.compile(
            optimizer=Adam(learning_rate=learning_rate),
            loss='binary_crossentropy',
            metrics=['accuracy', tf.keras.metrics.AUC()]
        )
        
        model.summary(print_fn=self.logger.info)
        self.model = model
        
        return model
    
    def train(self) -> Dict[str, List[float]]:
        """
        Train the model
        
        Returns:
            Training history
        """
        if self.model is None:
            self.build_model()
        
        # Load data
        X_train, y_train, X_val, y_val = self.load_data()
        
        # Reshape data for the model
        X_train = np.expand_dims(X_train, axis=-1)
        y_train = np.expand_dims(y_train, axis=-1)
        X_val = np.expand_dims(X_val, axis=-1)
        y_val = np.expand_dims(y_val, axis=-1)
        
        # Set up callbacks
        model_checkpoint = ModelCheckpoint(
            self.output_dir / f"{self.model_name}_best.h5",
            monitor='val_loss',
            save_best_only=True
        )
        
        early_stopping = EarlyStopping(
            monitor='val_loss',
            patience=self.config.get("early_stopping_patience", 10),
            restore_best_weights=True
        )
        
        reduce_lr = ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.2,
            patience=self.config.get("lr_patience", 5),
            min_lr=1e-6
        )
        
        # Train the model
        self.logger.info("Starting training...")
        history = self.model.fit(
            X_train, y_train,
            batch_size=self.config.get("batch_size", 8),
            epochs=self.config.get("epochs", 50),
            validation_data=(X_val, y_val),
            callbacks=[model_checkpoint, early_stopping, reduce_lr],
            verbose=1
        )
        
        # Convert history to dictionary of lists
        self.training_history = {k: v for k, v in history.history.items()}
        
        # Plot training history
        self.plot_training_history()
        
        # Evaluate on validation set
        self.evaluate(X_val, y_val)
        
        return self.training_history
    
    def evaluate(self, X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
        """
        Evaluate the model on given data
        
        Args:
            X: Input data
            y: Target data
            
        Returns:
            Dictionary of evaluation metrics
        """
        if self.model is None:
            raise ValueError("No model to evaluate. Call build_model() and train() first.")
        
        # Ensure X has the right shape
        if len(X.shape) == 3:
            X = np.expand_dims(X, axis=-1)
        
        # Ensure y has the right shape
        if len(y.shape) == 3:
            y = np.expand_dims(y, axis=-1)
        
        # Evaluate the model
        self.logger.info("Evaluating model performance...")
        metrics = self.model.evaluate(X, y, verbose=0)
        
        # Get metric names
        metric_names = self.model.metrics_names
        
        # Create results dictionary
        results = {name: float(value) for name, value in zip(metric_names, metrics)}
        
        # Log results
        for name, value in results.items():
            self.logger.info(f"{name}: {value:.4f}")
            
        # Save some example predictions for visualization
        self._visualize_predictions(X[:5], y[:5])
        
        return results
    
    def _visualize_predictions(self, X: np.ndarray, y: np.ndarray) -> None:
        """
        Visualize model predictions on a few examples
        
        Args:
            X: Input images
            y: True masks
        """
        # Make predictions
        y_pred = self.model.predict(X)
        
        # Create a figure
        plt.figure(figsize=(15, 5 * len(X)))
        
        for i in range(len(X)):
            # Original image
            plt.subplot(len(X), 3, i*3 + 1)
            plt.imshow(X[i, :, :, 0], cmap='gray')
            plt.title(f"Sample {i+1}: CT Scan")
            plt.axis('off')
            
            # True mask
            plt.subplot(len(X), 3, i*3 + 2)
            plt.imshow(X[i, :, :, 0], cmap='gray')
            plt.imshow(y[i, :, :, 0], alpha=0.3, cmap='jet')
            plt.title(f"Sample {i+1}: True Nodules")
            plt.axis('off')
            
            # Predicted mask
            plt.subplot(len(X), 3, i*3 + 3)
            plt.imshow(X[i, :, :, 0], cmap='gray')
            plt.imshow(y_pred[i, :, :, 0], alpha=0.3, cmap='jet')
            plt.title(f"Sample {i+1}: Predicted Nodules")
            plt.axis('off')
        
        plt.tight_layout()
        plt.savefig(self.output_dir / f"{self.model_name}_predictions.png")
        plt.close()
    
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
        
        self.logger.info(f"Saving model to {save_path}")
        self.model.save(save_path)
        
        return str(save_path)
    
    def load_model(self, model_path: str) -> Model:
        """
        Load a saved model
        
        Args:
            model_path: Path to the saved model
            
        Returns:
            The loaded model
        """
        self.logger.info(f"Loading model from {model_path}")
        self.model = tf.keras.models.load_model(model_path)
        return self.model