"""
Training Entry Point
Main training script
"""

import sys
import argparse
from pathlib import Path
import yaml
import logging

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from training.training_loop import HierarchicalTrainer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    """Load configuration file"""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config


def main():
    parser = argparse.ArgumentParser(description='Train Hierarchical RL with LLM Planner')

    parser.add_argument(
        '--config',
        type=str,
        default='config/config.yaml',
        help='Path to configuration file'
    )

    parser.add_argument(
        '--total-timesteps',
        type=int,
        default=None,
        help='Override total training timesteps'
    )

    parser.add_argument(
        '--eval-freq',
        type=int,
        default=None,
        help='Override evaluation frequency'
    )

    parser.add_argument(
        '--save-freq',
        type=int,
        default=None,
        help='Override save frequency'
    )

    parser.add_argument(
        '--use-llm',
        action='store_true',
        help='Use real LLM (requires API key)'
    )

    parser.add_argument(
        '--seed',
        type=int,
        default=None,
        help='Random seed'
    )

    args = parser.parse_args()

    # Load configuration
    config_path = Path(project_root) / args.config
    if not config_path.exists():
        logger.error(f"Config file not found: {config_path}")
        return

    config = load_config(str(config_path))

    # Override configuration
    if args.total_timesteps is not None:
        config['training']['total_timesteps'] = args.total_timesteps

    if args.eval_freq is not None:
        config['training']['eval_freq'] = args.eval_freq

    if args.save_freq is not None:
        config['training']['save_freq'] = args.save_freq

    if args.seed is not None:
        config['training']['seed'] = args.seed

    # Print configuration
    logger.info("=" * 60)
    logger.info("Training Configuration")
    logger.info("=" * 60)
    logger.info(f"Config file: {config_path}")
    logger.info(f"Total timesteps: {config['training']['total_timesteps']}")
    logger.info(f"Eval frequency: {config['training']['eval_freq']}")
    logger.info(f"Save frequency: {config['training']['save_freq']}")
    logger.info(f"LLM model: {config['llm']['model_name']}")
    logger.info(f"RL algorithm: {config['rl']['algorithm']}")
    logger.info(f"Seed: {config['training'].get('seed', 'None')}")
    logger.info("=" * 60 + "\n")

    # Create trainer
    trainer = HierarchicalTrainer(config)

    # Start training
    try:
        trainer.train()
    except KeyboardInterrupt:
        logger.info("\nTraining interrupted by user")
        # Save model on interruption
        save_path = Path(config['paths']['model_save_dir']) / "interrupted_model.pt"
        trainer.rl_executor.save_checkpoint(str(save_path))
        logger.info(f"Model saved to {save_path}")
    except Exception as e:
        logger.error(f"Training failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
