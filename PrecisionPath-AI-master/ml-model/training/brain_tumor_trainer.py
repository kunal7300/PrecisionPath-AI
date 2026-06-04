import os
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import cv2
import tensorflow as tf
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Conv2D, MaxPooling2D, UpSampling2D, concatenate, Dropout
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split

from .base_trainer import BaseTrainer

class BrainTumorTrainer(BaseTrainer):
    """
    Trainer for brain tumor detection model
    """
    
    def __init__(
        self, 
        config_path: str,
        data_dir: str = None,
        output_dir: str = None
    ):
        """
        Initialize the brain tumor trainer
        
        Args:
            config_path: Path to the configuration file
            data_dir: Directory containing the training data
            output_dir: Directory where to save outputs
        """
        super().__init__(config_path, "brain_tumor_detector", data_dir, output_dir)
        
    def load_data(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Load and preprocess training data
        
        Returns:
            Tuple of (X_train, y_train, X_val, y_val)
        """
        self.logger.info("Loading brain MRI data...")
        
        # In a real implementation, this would load MRI images and annotations
        # For this example, we'll generate synthetic data
        
        # Load parameters from config
        num_samples = self.config.get("num_samples", 200)
        image_size = self.config.get("image_size", (256, 256))
        val_split = self.config.get("validation_split", 0.2)
        
        # Generate synthetic data
        X = self._generate_synthetic_mri_scans(num_samples, image_size)
        y = self._generate_synthetic_annotations(X)
        
        # Split into training and validation sets
        X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=val_split, random_state=42)
        
        self.logger.info(f"Loaded {len(X_train)} training samples and {len(X_val)} validation samples")
        
        return X_train, y_train, X_val, y_val
    
    def _generate_synthetic_mri_scans(self, num_samples: int, image_size: Tuple[int, int]) -> np.ndarray:
        """
        Generate synthetic MRI scan images for training
        
        Args:
            num_samples: Number of samples to generate
            image_size: Size of the images
            
        Returns:
            Array of synthetic images
        """
        self.logger.info(f"Generating {num_samples} synthetic MRI images...")
        
        images = np.zeros((num_samples, image_size[0], image_size[1]), dtype=np.float32)
        
        for i in range(num_samples):
            # Create a basic brain structure
            image = np.zeros(image_size, dtype=np.float32)
            center_x, center_y = image_size[1] // 2, image_size[0] // 2
            
            # Create a head shape (circle)
            for y in range(image_size[0]):
                for x in range(image_size[1]):
                    # Distance from center
                    dist = np.sqrt((y - center_y)**2 + (x - center_x)**2)
                    
                    # Create head shape
                    if dist < center_x * 0.9:
                        # Inside the head
                        if dist < center_x * 0.75:
                            # Brain tissue with some noise
                            image[y, x] = 0.7 + np.random.normal(0, 0.05)  # Brain tissue intensity
                            
                            # Create some brain structures (ventricles)
                            ventricle_1 = ((x - center_x + 15)**2 / 100 + (y - center_y)**2 / 400) < 1
                            ventricle_2 = ((x - center_x - 15)**2 / 100 + (y - center_y)**2 / 400) < 1
                            
                            if ventricle_1 or ventricle_2:
                                image[y, x] = 0.3 + np.random.normal(0, 0.05)  # CSF intensity
                        else:
                            # Skull
                            image[y, x] = 0.3 + np.random.normal(0, 0.05)  # Skull intensity
            
            # Add some additional features (white matter, gray matter variations)
            noise = np.random.normal(0, 0.05, image_size)
            mask = (image > 0).astype(np.float32)
            image = image + noise * mask
            
            # Normalize to [0, 1]
            image = np.clip(image, 0, 1)
            
            images[i] = image
            
        return images
    
    def _generate_synthetic_annotations(self, images: np.ndarray) -> np.ndarray:
        """
        Generate synthetic tumor annotations based on the MRI images
        
        Args:
            images: The MRI scan images
            
        Returns:
            Binary masks with tumors
        """
        num_samples, height, width = images.shape
        masks = np.zeros((num_samples, height, width, 3), dtype=np.float32)  # 3 classes: 0=background, 1=periphery, 2=core
        
        for i in range(num_samples):
            # Decide if this sample has a tumor (60% probability)
            has_tumor = np.random.choice([True, False], p=[0.6, 0.4])
            
            if has_tumor:
                # Find brain region
                brain_mask = (images[i] > 0.5)
                
                # Create a tumor at a random location in the brain
                center_x, center_y = width // 2, height // 2
                
                # Pick a random location in the brain hemisphere
                hemisphere = np.random.choice(['left', 'right'])
                if hemisphere == 'left':
                    tumor_x = np.random.randint(center_x - width//3, center_x - width//6)
                else:
                    tumor_x = np.random.randint(center_x + width//6, center_x + width//3)
                    
                tumor_y = np.random.randint(center_y - height//4, center_y + height//4)
                
                # Create tumor with random size and shape
                tumor_size = np.random.randint(10, 30)
                irregularity = np.random.uniform(0.2, 1.0)  # 0=perfect circle, 1=very irregular
                
                # Create a base tumor shape
                y_indices, x_indices = np.ogrid[:height, :width]
                dist_from_center = np.sqrt((y_indices - tumor_y)**2 + (x_indices - tumor_x)**2)
                
                # Add irregularity
                for y in range(height):
                    for x in range(width):
                        # Calculate angle from tumor center
                        angle = np.arctan2(y - tumor_y, x - tumor_x)
                        # Add noise based on angle to create irregular border
                        noise = np.cos(angle * 5) * irregularity * tumor_size * 0.2
                        
                        # Basic distance
                        dist = np.sqrt((y - tumor_y)**2 + (x - tumor_x)**2)
                        
                        # Final distance with irregularity
                        effective_dist = dist + noise
                        
                        # Create segmentation with periphery and core
                        if effective_dist < tumor_size and brain_mask[y, x]:
                            if effective_dist < tumor_size * 0.6:
                                masks[i, y, x, 2] = 1  # Tumor core
                            else:
                                masks[i, y, x, 1] = 1  # Tumor periphery
                                
                # Now collapse to single channel for binary segmentation
                binary_mask = np.max(masks[i], axis=-1)
                masks[i] = binary_mask[..., np.newaxis].repeat(3, axis=-1)
        
        return masks
    
    def build_model(self) -> Model:
        """
        Build a U-Net model for brain tumor segmentation
        
        Returns:
            The model
        """
        self.logger.info("Building brain tumor segmentation model...")
        
        # Get model parameters from config
        input_size = self.config.get("input_size", (256, 256, 1))
        base_filters = self.config.get("base_filters", 16)
        dropout_rate = self.config.get("dropout_rate", 0.3)
        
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
        drop3 = Dropout(dropout_rate)(conv3)
        pool3 = MaxPooling2D(pool_size=(2, 2))(drop3)
        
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
        merge7 = concatenate([drop3, up7], axis=3)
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
        
        # Output layer - 3 classes (background, periphery, core)
        outputs = Conv2D(3, 1, activation='softmax')(conv9)
        
        # Create model
        model = Model(inputs=inputs, outputs=outputs)
        
        # Compile model
        learning_rate = self.config.get("learning_rate", 1e-4)
        model.compile(
            optimizer=Adam(learning_rate=learning_rate),
            loss='categorical_crossentropy',
            metrics=['accuracy', tf.keras.metrics.MeanIoU(num_classes=3)]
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
        X_val = np.expand_dims(X_val, axis=-1)
        
        # Set up callbacks
        model_checkpoint = ModelCheckpoint(
            self.output_dir / f"{self.model_name}_best.h5",
            monitor='val_loss',
            save_best_only=True
        )
        
        early_stopping = EarlyStopping(
            monitor='val_loss',
            patience=self.config.get("early_stopping_patience", 15),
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
            epochs=self.config.get("epochs", 100),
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
            plt.subplot(len(X), 4, i*4 + 1)
            plt.imshow(X[i, :, :, 0], cmap='gray')
            plt.title(f"Sample {i+1}: MRI Scan")
            plt.axis('off')
            
            # True mask - periphery
            plt.subplot(len(X), 4, i*4 + 2)
            plt.imshow(X[i, :, :, 0], cmap='gray')
            plt.imshow(y[i, :, :, 1], alpha=0.5, cmap='yellow')
            plt.title(f"Sample {i+1}: True Tumor Periphery")
            plt.axis('off')
            
            # True mask - core
            plt.subplot(len(X), 4, i*4 + 3)
            plt.imshow(X[i, :, :, 0], cmap='gray')
            plt.imshow(y[i, :, :, 2], alpha=0.5, cmap='red')
            plt.title(f"Sample {i+1}: True Tumor Core")
            plt.axis('off')
            
            # Predicted mask - overlay
            plt.subplot(len(X), 4, i*4 + 4)
            plt.imshow(X[i, :, :, 0], cmap='gray')
            
            # Create RGB overlay
            overlay = np.zeros((*X[i, :, :, 0].shape, 3), dtype=np.float32)
            overlay[:, :, 0] = y_pred[i, :, :, 2] * 0.7  # Red channel for core
            overlay[:, :, 1] = y_pred[i, :, :, 1] * 0.7  # Green channel for periphery
            
            plt.imshow(overlay, alpha=0.5)
            plt.title(f"Sample {i+1}: Predicted Tumor")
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