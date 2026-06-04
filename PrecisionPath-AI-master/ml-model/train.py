#!/usr/bin/env python
# filepath: e:\Downloads\PrecisioAI\ml-model\train.py
"""
Training script for medical imaging AI models
"""

import os
import sys
import argparse
import logging
from pathlib import Path

from training.lung_nodule_trainer import LungNoduleTrainer
from training.brain_tumor_trainer import BrainTumorTrainer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('train')

def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description='Train medical imaging AI models')
    
    parser.add_argument('--model', type=str, required=True,
                        choices=['lung_nodule', 'brain_tumor'],
                        help='Model to train')
    
    parser.add_argument('--config', type=str, 
                        help='Path to configuration file')
    
    parser.add_argument('--data_dir', type=str,
                        help='Directory containing training data')
    
    parser.add_argument('--output_dir', type=str,
                        help='Directory to save model and results')
    
    parser.add_argument('--gpu', type=str, default='0',
                        help='GPU ID to use for training')
    
    return parser.parse_args()

def main():
    """Main training function"""
    args = parse_args()
    
    # Set GPU
    os.environ["CUDA_VISIBLE_DEVICES"] = args.gpu
    
    # Set paths
    base_dir = Path(__file__).parent
    
    if args.config:
        config_path = args.config
    else:
        # Use default config
        config_path = base_dir / "configs" / f"{args.model}_config.json"
    
    data_dir = args.data_dir if args.data_dir else base_dir / "data"
    output_dir = args.output_dir if args.output_dir else base_dir / "data" / "models"
    
    # Create trainer based on model type
    if args.model == "lung_nodule":
        trainer = LungNoduleTrainer(
            config_path=str(config_path),
            data_dir=str(data_dir),
            output_dir=str(output_dir)
        )
    elif args.model == "brain_tumor":
        trainer = BrainTumorTrainer(
            config_path=str(config_path),
            data_dir=str(data_dir),
            output_dir=str(output_dir)
        )
    else:
        logger.error(f"Unknown model: {args.model}")
        sys.exit(1)
    
    # Build model
    trainer.build_model()
    
    # Train model
    trainer.train()
    
    # Save model
    model_path = trainer.save_model()
    logger.info(f"Model saved to {model_path}")
    
    logger.info("Training completed successfully")

if __name__ == "__main__":
    main()