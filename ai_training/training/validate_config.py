"""
Phase 6 Training Configuration Validator
Validates ai_training/training/config.json against a formal schema.
Returns exit code 0 if valid, non-zero if invalid.
"""
import json
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent / "config.json"

REQUIRED_FIELDS = {
    "schema_version": int,
    "phase": int,
    "status": str,
    "description": str,
    "dataset": dict,
    "model": dict,
    "preprocessing": dict,
    "training": dict,
    "evaluation": dict,
    "reproducibility": dict,
    "licensing": dict,
}

REQUIRED_DATASET_FIELDS = {
    "source": str,
    "source_url": str,
    "source_revision": str,
    "license": str,
    "split_seed": int,
    "splits": dict,
    "class_counts_train": dict,
    "class_counts_validation": dict,
    "class_counts_test": dict,
    "total_images": int,
}

REQUIRED_MODEL_FIELDS = {
    "architecture": str,
    "alpha": float,
    "input_shape": list,
    "include_top": bool,
    "classes": int,
    "class_names": list,
    "backbone_trainable": bool,
    "backbone_total_parameters": int,
    "backbone_trainable_parameters": int,
    "backbone_non_trainable_parameters": int,
    "head_trainable_parameters": int,
    "head_non_trainable_parameters": int,
    "full_model_total_parameters": int,
    "full_model_trainable_parameters": int,
    "full_model_non_trainable_parameters": int,
}

REQUIRED_TRAINING_FIELDS = {
    "random_seed": int,
    "optimizer": str,
    "initial_learning_rate": float,
    "batch_size": int,
    "max_epochs": int,
    "loss_function": str,
    "data_usage": dict,
}

CLASS_NAMES = [
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "healthy",
]


def validate_config(config_path: Path) -> tuple[bool, list[str]]:
    """Validate configuration against schema. Returns (valid, error_messages)."""
    errors = []

    try:
        with open(config_path, "r") as f:
            config = json.load(f)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        return False, [f"Cannot load config: {e}"]

    # Top-level fields
    for field, expected_type in REQUIRED_FIELDS.items():
        if field not in config:
            errors.append(f"Missing required field: {field}")
            continue
        if not isinstance(config[field], expected_type):
            errors.append(
                f"dataset.{field} must be {expected_type.__name__}, got {type(config[field]).__name__}"
            )

    if not errors:
        # Dataset fields
        dataset = config["dataset"]
        for field, expected_type in REQUIRED_DATASET_FIELDS.items():
            if field not in dataset:
                errors.append(f"dataset.{field} missing")
            elif not isinstance(dataset[field], expected_type):
                errors.append(
                    f"dataset.{field} must be {expected_type.__name__}, got {type(dataset[field]).__name__}"
                )

        # Model fields
        model = config["model"]
        for field, expected_type in REQUIRED_MODEL_FIELDS.items():
            if field not in model:
                errors.append(f"model.{field} missing")
            elif not isinstance(model[field], expected_type):
                errors.append(
                    f"model.{field} must be {expected_type.__name__}, got {type(model[field]).__name__}"
                )

        # Training fields
        training = config["training"]
        for field, expected_type in REQUIRED_TRAINING_FIELDS.items():
            if field not in training:
                errors.append(f"training.{field} missing")
            elif not isinstance(training[field], expected_type):
                errors.append(
                    f"training.{field} must be {expected_type.__name__}, got {type(training[field]).__name__}"
                )

        # Validate class names match
        if "class_names" in model:
            model_classes = model["class_names"]
            if model_classes != CLASS_NAMES:
                errors.append(
                    f"model.class_names order mismatch: expected {CLASS_NAMES}, got {model_classes}"
                )

        # Validate class counts sum to total
        dataset_cfg = config.get("dataset", {})
        train_counts = dataset_cfg.get("class_counts_train", {})
        val_counts = dataset_cfg.get("class_counts_validation", {})
        test_counts = dataset_cfg.get("class_counts_test", {})
        if train_counts and val_counts and test_counts:
            train_total = sum(train_counts.values())
            val_total = sum(val_counts.values())
            test_total = sum(test_counts.values())
            if train_total != dataset_cfg.get("splits", {}).get("train"):
                errors.append(
                    f"train class counts sum ({train_total}) != splits.train count ({dataset_cfg['splits']['train']})"
                )
            if val_total != dataset_cfg.get("splits", {}).get("validation"):
                errors.append(
                    f"validation class counts sum ({val_total}) != splits.validation count ({dataset_cfg['splits']['validation']})"
                )
            if test_total != dataset_cfg.get("splits", {}).get("test"):
                errors.append(
                    f"test class counts sum ({test_total}) != splits.test count ({dataset_cfg['splits']['test']})"
                )

        # Validate parameter-count consistency
        model_cfg = config.get("model", {})
        backbone_total = model_cfg.get("backbone_total_parameters")
        backbone_trainable = model_cfg.get("backbone_trainable_parameters")
        backbone_non_trainable = model_cfg.get("backbone_non_trainable_parameters")
        head_trainable = model_cfg.get("head_trainable_parameters")
        head_non_trainable = model_cfg.get("head_non_trainable_parameters")
        full_total = model_cfg.get("full_model_total_parameters")
        full_trainable = model_cfg.get("full_model_trainable_parameters")
        full_non_trainable = model_cfg.get("full_model_non_trainable_parameters")

        if all(v is not None for v in [backbone_total, backbone_trainable, backbone_non_trainable]):
            if backbone_trainable + backbone_non_trainable != backbone_total:
                errors.append(
                    f"model.backbone_trainable_parameters ({backbone_trainable}) + "
                    f"model.backbone_non_trainable_parameters ({backbone_non_trainable}) != "
                    f"model.backbone_total_parameters ({backbone_total})"
                )

        if all(v is not None for v in [backbone_total, head_trainable, head_non_trainable, full_total]):
            if backbone_total + head_trainable + head_non_trainable != full_total:
                errors.append(
                    f"model.backbone_total_parameters ({backbone_total}) + "
                    f"model.head_trainable_parameters ({head_trainable}) + "
                    f"model.head_non_trainable_parameters ({head_non_trainable}) != "
                    f"model.full_model_total_parameters ({full_total})"
                )

        if all(v is not None for v in [full_trainable, full_non_trainable, full_total]):
            if full_trainable + full_non_trainable != full_total:
                errors.append(
                    f"model.full_model_trainable_parameters ({full_trainable}) + "
                    f"model.full_model_non_trainable_parameters ({full_non_trainable}) != "
                    f"model.full_model_total_parameters ({full_total})"
                )

        if all(v is not None for v in [backbone_trainable, head_trainable, full_trainable]):
            if backbone_trainable + head_trainable != full_trainable:
                errors.append(
                    f"model.backbone_trainable_parameters ({backbone_trainable}) + "
                    f"model.head_trainable_parameters ({head_trainable}) != "
                    f"model.full_model_trainable_parameters ({full_trainable})"
                )

        if all(v is not None for v in [backbone_non_trainable, head_non_trainable, full_non_trainable]):
            if backbone_non_trainable + head_non_trainable != full_non_trainable:
                errors.append(
                    f"model.backbone_non_trainable_parameters ({backbone_non_trainable}) + "
                    f"model.head_non_trainable_parameters ({head_non_trainable}) != "
                    f"model.full_model_non_trainable_parameters ({full_non_trainable})"
                )

    return len(errors) == 0, errors


if __name__ == "__main__":
    config_path = CONFIG_PATH
    print(f"Validating: {config_path}")
    valid, errors = validate_config(config_path)
    if valid:
        print("CONFIG VALID: All required fields present with correct types")
    else:
        print("CONFIG INVALID:")
        for e in errors:
            print(f"  - {e}")
    exit(0 if valid else 1)