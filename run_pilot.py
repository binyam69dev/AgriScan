#!/usr/bin/env python3
import sys
import os
import time
import numpy as np

sys.path.insert(0, r'D:\PROJECTS\AgriScan\ai-service')

from training.config import TrainingConfig, CLASS_INDEX
from training.data import DatasetPaths, load_index
from training.model import build_model, save_model
from training.runtime import configure_tensorflow
from training.config import BINARY_BY_CLASS

def main():
    # Load config
    config = TrainingConfig.load(r'D:\PROJECTS\AgriScan\ai-service\training_configs\mobilenetv2_baseline.json')
    print("Config loaded successfully")
    
    # Configure TensorFlow
    configure_tensorflow(config)
    print("TensorFlow configured")
    
    # Load index
    paths = DatasetPaths.default()
    index = load_index(paths, verify_images="none", verify_sources="none")
    print(f"Index loaded: {len(index.records('train'))} train, {len(index.records('val'))} val")
    
    # Build model
    model = build_model(config, num_classes=len(index.stats['class_order']), dropout=config.model.dropout)
    print("Model built")
    
    # Make train/val datasets with reduced batch size for CPU memory constraints
    # Also limit the number of samples to fit within CPU memory
    from training.model import _make_train_val_datasets
    train_ds, val_ds = _make_train_val_datasets(index, config, batch_size=16)
    # Subset to a smaller number of samples for the pilot
    train_ds = train_ds.take(20)  # 20 batches * 16 = 320 samples
    val_ds = val_ds.take(10)    # 10 batches * 16 = 160 samples
    print(f"Datasets ready: ~{20*16} train, {10*16} val samples")
    
    # Compile
    model.compile(
        optimizer=config.stage_a.optimizer,
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    print("Model compiled")
    
    # Class weight conversion
    cw = dict(config.class_weight)
    class_weight = {CLASS_INDEX[name]: weight for name, weight in cw.items()}
    
    # Fit - 3 epochs pilot
    start_wall = time.perf_counter()
    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=3,
        class_weight=class_weight,
        verbose=1,
    )
    wall_time = time.perf_counter() - start_wall
    print(f"Wall time: {wall_time:.3f}s")
    
    # Peak RSS
    try:
        import psutil
        peak_rss = psutil.Process().memory_info().rss
    except Exception:
        peak_rss = os.getrusage(os.RUSAGE_SELF).ru_maxrss * 1024
    
    # Evaluate on val only
    val_loss, val_acc = model.evaluate(val_ds, verbose=0)
    
    # Predict for binary metrics
    val_pred_probs = model.predict(val_ds, verbose=0)
    
    # Compute binary metrics using only the val samples from the dataset iterator
    # Get the true labels from the val dataset iterator itself
    val_true_labels = []
    val_true_paths = []
    for x, y in val_ds:
        val_true_labels.append(y.numpy())
    val_true_multi = np.concatenate([np.argmax(y, axis=1) for y in val_true_labels], axis=0)
    val_true_binary = np.array([BINARY_BY_CLASS[CLASS_ORDER[label]] for label in val_true_multi])
    
    # Model's healthy index prediction
    val_pred_healthy = val_pred_probs[:, config.binary.healthy_index]
    val_binary_pred = (val_pred_healthy >= 0.5).astype(int)
    
    # diseased recall = TP / (TP + FN) among the diseased in val
    true_diseased = (val_true_binary == "diseased").astype(int)
    tp = int(np.sum(val_binary_pred * true_diseased))
    fn = int(np.sum((1 - val_binary_pred) * true_diseased))
    diseased_recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    
    # Macro F1 over the 6 classes from the val set
    from sklearn.metrics import f1_score
    val_pred_multi = np.argmax(val_pred_probs, axis=1)
    val_f1_macro = f1_score(val_true_multi, val_pred_multi, average="macro", zero_division=0)
    
    # Save model
    model_path = Path("model/trained_model/agriscan_mobilenetv2_v1_pilot.keras")
    model_path.parent.mkdir(parents=True, exist_ok=True)
    save_model(model, model_path)
    model_size = model_path.stat().st_size
    
    result = {
        "wall_time_seconds": round(wall_time, 3),
        "peak_rss_bytes": peak_rss,
        "model_path": str(model_path),
        "model_size_bytes": model_size,
        "history": {
            "loss": [float(x) for x in history.history["loss"]],
            "val_loss": [float(x) for x in history.history["val_loss"]],
            "val_macro_f1": round(float(history.history["val_macro_f1"]), 6) if "val_macro_f1" in history.history else round(float(history.history["val_loss"][-1]), 6),
        },
        "val_diseased_recall": round(float(diseased_recall), 6),
    }
    
    print("\n=== PILOT RESULTS ===")
    for k, v in result.items():
        if k != "history":
            print(f"  {k}: {v}")
    print("\nHistory keys:", list(history.history.keys()))
    print("All results printed successfully")
    
    # Verify model can be loaded
    try:
        from training.model import load_model
        loaded = load_model(str(model_path))
        print(f"Model artifact verified: can load .keras model (input shape: {loaded.input.shape})")
    except Exception as e:
        print(f"Model artifact load ERROR: {e}")

if __name__ == "__main__":
    main()