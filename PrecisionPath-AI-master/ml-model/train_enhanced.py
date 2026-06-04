"""
PrecisionPath AI - Enhanced ML Model Training Script
For training models with transfer learning and ensemble methods
"""

import argparse
import os
import logging
import json
import tensorflow as tf
from typing import List, Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Import models
from models.lung_nodule_detector import LungNoduleDetector
from models.brain_tumor_detector import BrainTumorDetector
from models.ensemble_model import EnsembleModel
from preprocessing.dicom_processor import DicomProcessor
from training.base_trainer import BaseTrainer
from training.lung_nodule_trainer import LungNoduleTrainer
from training.brain_tumor_trainer import BrainTumorTrainer

def load_config(config_path: str) -> Dict[str, Any]:
    """
    Load configuration from a JSON file
    
    Args:
        config_path: Path to the config file
        
    Returns:
        Configuration dictionary
    """
    with open(config_path, 'r') as f:
        return json.load(f)

def prepare_dataset(
    data_dir: str,
    batch_size: int,
    image_size: tuple,
    validation_split: float = 0.2,
    augment: bool = True
) -> tuple:
    """
    Prepare training and validation datasets
    
    Args:
        data_dir: Directory containing the data
        batch_size: Batch size for training
        image_size: Size to resize images to (height, width)
        validation_split: Fraction of data to use for validation
        augment: Whether to apply data augmentation
        
    Returns:
        Tuple of (train_dataset, validation_dataset)
    """
    logging.info(f"Preparing dataset from {data_dir}")
    
    # Set up data generators with augmentation
    train_datagen = tf.keras.preprocessing.image.ImageDataGenerator(
        rescale=1./255,
        validation_split=validation_split,
        rotation_range=20 if augment else 0,
        width_shift_range=0.2 if augment else 0,
        height_shift_range=0.2 if augment else 0,
        shear_range=0.2 if augment else 0,
        zoom_range=0.2 if augment else 0,
        horizontal_flip=augment,
        fill_mode='nearest'
    )
    
    train_dataset = train_datagen.flow_from_directory(
        data_dir,
        target_size=image_size,
        batch_size=batch_size,
        class_mode='categorical',
        subset='training'
    )
    
    validation_dataset = train_datagen.flow_from_directory(
        data_dir,
        target_size=image_size,
        batch_size=batch_size,
        class_mode='categorical',
        subset='validation'
    )
    
    # Convert to tf.data.Dataset for better performance
    train_ds = tf.data.Dataset.from_generator(
        lambda: train_dataset,
        output_signature=(
            tf.TensorSpec(shape=(None, *image_size, 3), dtype=tf.float32),
            tf.TensorSpec(shape=(None, train_dataset.num_classes), dtype=tf.float32)
        )
    ).prefetch(tf.data.AUTOTUNE)
    
    val_ds = tf.data.Dataset.from_generator(
        lambda: validation_dataset,
        output_signature=(
            tf.TensorSpec(shape=(None, *image_size, 3), dtype=tf.float32),
            tf.TensorSpec(shape=(None, validation_dataset.num_classes), dtype=tf.float32)
        )
    ).prefetch(tf.data.AUTOTUNE)
    
    logging.info(f"Prepared dataset with {train_dataset.samples} training samples and "
                f"{validation_dataset.samples} validation samples")
    
    return train_ds, val_ds, train_dataset.class_indices

def create_model(
    model_type: str,
    config: Dict[str, Any],
    num_classes: int
) -> tf.keras.Model:
    """
    Create model based on type and config
    
    Args:
        model_type: Type of model to create
        config: Model configuration
        num_classes: Number of output classes
        
    Returns:
        Created model
    """
    logging.info(f"Creating {model_type} model")
    
    if model_type == "lung_nodule":
        model = LungNoduleDetector(
            name=config.get("name", "lung_nodule_detector"),
            input_shape=tuple(config.get("input_shape", (224, 224, 3))),
            output_shape=num_classes,
            pretrained_model=config.get("pretrained_model", "densenet121"),
            trainable_layers=config.get("trainable_layers", -1)
        )
    elif model_type == "brain_tumor":
        model = BrainTumorDetector(
            name=config.get("name", "brain_tumor_detector"),
            input_shape=tuple(config.get("input_shape", (224, 224, 3))),
            output_shape=num_classes,
            pretrained_model=config.get("pretrained_model", "densenet121"),
            trainable_layers=config.get("trainable_layers", -1)
        )
    else:
        raise ValueError(f"Unknown model type: {model_type}")
    
    return model

def train_model(
    model,
    train_ds,
    val_ds,
    config: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Train a model
    
    Args:
        model: Model to train
        train_ds: Training dataset
        val_ds: Validation dataset
        config: Training configuration
        
    Returns:
        Training history
    """
    logging.info(f"Training model: {model.name}")
    
    # Create callbacks
    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=os.path.join(config["output_dir"], "checkpoints", "model_{epoch:02d}.h5"),
            save_best_only=True,
            monitor='val_accuracy'
        ),
        tf.keras.callbacks.EarlyStopping(
            patience=config.get("early_stopping_patience", 10),
            restore_best_weights=True
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            factor=0.1,
            patience=5,
            min_lr=1e-6
        ),
        tf.keras.callbacks.TensorBoard(
            log_dir=os.path.join(config["output_dir"], "logs")
        )
    ]
    
    # Build the model if not already built
    if not model.built:
        sample_batch = next(iter(train_ds))
        model.build(sample_batch[0].shape[1:])
    
    # Train the model
    history = model.train(
        train_ds,
        val_ds,
        epochs=config.get("epochs", 50),
        callbacks=callbacks
    )
    
    # Save the trained model
    output_path = os.path.join(config["output_dir"], model.name)
    model.save(output_path)
    logging.info(f"Model saved to {output_path}")
    
    return history

def create_ensemble(
    models: List,
    config: Dict[str, Any]
) -> EnsembleModel:
    """
    Create an ensemble model from individual models
    
    Args:
        models: List of trained models
        config: Ensemble configuration
        
    Returns:
        Ensemble model
    """
    ensemble_strategy = config.get("ensemble_strategy", "weighted_average")
    weights = config.get("weights", None)
    
    logging.info(f"Creating ensemble model with strategy: {ensemble_strategy}")
    
    ensemble = EnsembleModel(
        models=models,
        ensemble_strategy=ensemble_strategy,
        weights=weights,
        name=config.get("name", "ensemble_model")
    )
    
    return ensemble

def main():
    parser = argparse.ArgumentParser(description="Train ML models with transfer learning and ensemble methods")
    parser.add_argument("--config", type=str, required=True, help="Path to config file")
    parser.add_argument("--data-dir", type=str, required=True, help="Directory containing the data")
    parser.add_argument("--output-dir", type=str, required=True, help="Directory to save output")
    parser.add_argument("--ensemble", action="store_true", help="Create an ensemble of models")
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config(args.config)
    
    # Update config with command line arguments
    config["data_dir"] = args.data_dir
    config["output_dir"] = args.output_dir
    
    # Create output directories
    os.makedirs(args.output_dir, exist_ok=True)
    os.makedirs(os.path.join(args.output_dir, "checkpoints"), exist_ok=True)
    os.makedirs(os.path.join(args.output_dir, "logs"), exist_ok=True)
    
    # Prepare dataset
    image_size = tuple(config.get("image_size", (224, 224)))
    train_ds, val_ds, class_indices = prepare_dataset(
        data_dir=args.data_dir,
        batch_size=config.get("batch_size", 32),
        image_size=image_size,
        validation_split=config.get("validation_split", 0.2),
        augment=config.get("augment", True)
    )
    
    num_classes = len(class_indices)
    logging.info(f"Dataset has {num_classes} classes: {class_indices}")
    
    # Save class indices
    with open(os.path.join(args.output_dir, "class_indices.json"), 'w') as f:
        json.dump(class_indices, f)
    
    # Train individual models or ensemble
    if args.ensemble:
        # Train multiple models for ensemble
        models = []
        histories = []
        
        for model_config in config["models"]:
            model = create_model(
                model_type=model_config["type"],
                config=model_config,
                num_classes=num_classes
            )
            
            history = train_model(model, train_ds, val_ds, config)
            models.append(model)
            histories.append(history)
        
        # Create and train ensemble
        ensemble = create_ensemble(models, config.get("ensemble", {}))
        
        # Train the meta-model if using stacked ensembling
        if ensemble.ensemble_strategy == "stacked":
            ensemble_history = train_model(ensemble, train_ds, val_ds, config)
            histories.append(ensemble_history)
        
        # Save the ensemble
        ensemble_path = os.path.join(args.output_dir, "ensemble")
        ensemble.save(ensemble_path)
        logging.info(f"Ensemble model saved to {ensemble_path}")
        
    else:
        # Train a single model
        model_config = config["model"]
        model = create_model(
            model_type=model_config["type"],
            config=model_config,
            num_classes=num_classes
        )
        
        history = train_model(model, train_ds, val_ds, config)
        
        # Save training history
        with open(os.path.join(args.output_dir, "training_history.json"), 'w') as f:
            history_serializable = {k: [float(x) for x in v] for k, v in history.items()}
            json.dump(history_serializable, f)
    
    logging.info("Training complete")

if __name__ == "__main__":
    main()
