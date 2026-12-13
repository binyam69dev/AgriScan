"""Training configuration contract for AgriScan Phase 5.

Pure Python: TensorFlow is not imported here, so the JSON contract can be
validated and tested independently of the training environment.

The baseline file is ``training_configs/mobilenetv2_baseline.json``. Every key
is required and validated; unknown or missing keys fail fast instead of being
silently ignored. ``TrainingConfig.to_dict()`` produces the canonical
``training_config.json`` written next to a trained artifact.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

SERVICE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = SERVICE_ROOT / "training_configs" / "mobilenetv2_baseline.json"

# Fixed internal class order. It is a constant, never derived from a directory
# listing, so an artifact always interprets index i as the same disease.
CLASS_ORDER: tuple[str, ...] = (
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___healthy",
)
CLASS_INDEX: dict[str, int] = {name: index for index, name in enumerate(CLASS_ORDER)}
HEALTHY_INDEX: int = CLASS_INDEX["Tomato___healthy"]
BINARY_BY_CLASS: dict[str, str] = {
    name: ("healthy" if name.endswith("___healthy") else "diseased")
    for name in CLASS_ORDER
}
SHORT_TO_FULL: dict[str, str] = {
    name.split("___")[-1]: name for name in CLASS_ORDER
}
FULL_TO_SHORT: dict[str, str] = {full: short for short, full in SHORT_TO_FULL.items()}

SUPPORTED_OPTIMIZERS = ("adam", "sgd")
SUPPORTED_MONITORS = ("val_loss", "val_accuracy", "val_macro_f1")
SUPPORTED_PRIMARY_METRICS = ("binary_macro_f1", "binary_accuracy")
SUPPORTED_SAFETY_METRICS = ("diseased_recall",)
SUPPORTED_CALIBRATION = ("ece_10bin",)


class TrainingConfigError(ValueError):
    """Raised when the training configuration is missing or invalid."""


# --------------------------------------------------------------------------- #
# Small validators
# --------------------------------------------------------------------------- #
def _mapping(value: Any, where: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TrainingConfigError(f"{where} must be a JSON object, got {type(value).__name__}.")
    return value


def _check_keys(
    value: Mapping[str, Any],
    required: set[str],
    where: str,
    optional: set[str] | None = None,
) -> None:
    allowed = required | (optional or set())
    missing = sorted(required - set(value))
    unknown = sorted(set(value) - allowed)
    if missing:
        raise TrainingConfigError(f"{where} is missing required key(s): {', '.join(missing)}.")
    if unknown:
        raise TrainingConfigError(f"{where} has unknown key(s): {', '.join(unknown)}.")


def _int(value: Any, where: str, minimum: int, maximum: int | None = None) -> int:
    # bool is an int subclass; reject it explicitly.
    if type(value) is not int:
        raise TrainingConfigError(f"{where} must be an integer, got {value!r}.")
    if value < minimum or (maximum is not None and value > maximum):
        bound = f">= {minimum}" if maximum is None else f"between {minimum} and {maximum}"
        raise TrainingConfigError(f"{where} must be {bound}, got {value}.")
    return value


def _float(
    value: Any,
    where: str,
    minimum: float,
    maximum: float,
    *,
    minimum_inclusive: bool = True,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TrainingConfigError(f"{where} must be a number, got {value!r}.")
    number = float(value)
    too_low = number < minimum if minimum_inclusive else number <= minimum
    if too_low or number > maximum:
        comparator = ">=" if minimum_inclusive else ">"
        raise TrainingConfigError(
            f"{where} must be {comparator} {minimum} and <= {maximum}, got {value!r}."
        )
    return number


def _bool(value: Any, where: str) -> bool:
    if type(value) is not bool:
        raise TrainingConfigError(f"{where} must be true or false, got {value!r}.")
    return value


def _str(value: Any, where: str, *, allowed: tuple[str, ...] | None = None) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TrainingConfigError(f"{where} must be a non-empty string, got {value!r}.")
    text = value.strip()
    if allowed is not None and text not in allowed:
        raise TrainingConfigError(f"{where} must be one of {allowed}, got {value!r}.")
    return text


def _pair_int(value: Any, where: str, minimum: int) -> tuple[int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise TrainingConfigError(f"{where} must be a two-element list, got {value!r}.")
    return (
        _int(value[0], f"{where}[0]", minimum),
        _int(value[1], f"{where}[1]", minimum),
    )


def _pair_float(value: Any, where: str) -> tuple[float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise TrainingConfigError(f"{where} must be a two-element list, got {value!r}.")
    low = _float(value[0], f"{where}[0]", -1.0, 1.0)
    high = _float(value[1], f"{where}[1]", -1.0, 1.0)
    if low >= high:
        raise TrainingConfigError(f"{where} must be increasing, got {value!r}.")
    return low, high


# --------------------------------------------------------------------------- #
# Sections
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class InputConfig:
    size: tuple[int, int]
    value_range: tuple[float, float]
    rescale_in_model: str

    @classmethod
    def from_dict(cls, value: Any, where: str = "input") -> "InputConfig":
        data = _mapping(value, where)
        _check_keys(data, {"size", "range", "rescale_in_model"}, where)
        size = _pair_int(data["size"], f"{where}.size", 96)
        if size != (224, 224):
            raise TrainingConfigError(
                f"{where}.size must be (224, 224) to match the Phase 3 cache and "
                f"MobileNetV2, got {size}."
            )
        value_range = _pair_float(data["range"], f"{where}.range")
        if value_range != (0.0, 1.0):
            raise TrainingConfigError(
                "input.range must be [0.0, 1.0]: the frozen Phase 3 contract "
                f"normalises pixels by 255, got {value_range}."
            )
        rescale = _str(data["rescale_in_model"], f"{where}.rescale_in_model")
        if rescale != "x*2-1":
            raise TrainingConfigError(
                "input.rescale_in_model must be 'x*2-1' (MobileNetV2 [-1, 1] "
                f"expectation applied inside the model), got {rescale!r}."
            )
        return cls(size=size, value_range=value_range, rescale_in_model=rescale)


@dataclass(frozen=True)
class ModelConfig:
    backbone: str
    alpha: float
    weights: str
    include_top: bool
    dropout: float
    classes: int

    @classmethod
    def from_dict(cls, value: Any, where: str = "model") -> "ModelConfig":
        data = _mapping(value, where)
        _check_keys(
            data,
            {"backbone", "alpha", "weights", "include_top", "dropout", "classes"},
            where,
        )
        backbone = _str(data["backbone"], f"{where}.backbone", allowed=("MobileNetV2",))
        alpha = _float(data["alpha"], f"{where}.alpha", 0.0, 1.4, minimum_inclusive=False)
        weights = _str(data["weights"], f"{where}.weights", allowed=("imagenet", "none"))
        include_top = _bool(data["include_top"], f"{where}.include_top")
        if include_top:
            raise TrainingConfigError(
                "model.include_top must be false; AgriScan supplies its own "
                "six-class head."
            )
        dropout = _float(data["dropout"], f"{where}.dropout", 0.0, 0.9)
        classes = _int(data["classes"], f"{where}.classes", 2, 100)
        if classes != len(CLASS_ORDER):
            raise TrainingConfigError(
                f"{where}.classes must be {len(CLASS_ORDER)} to match CLASS_ORDER, "
                f"got {classes}."
            )
        return cls(
            backbone=backbone,
            alpha=alpha,
            weights=weights,
            include_top=include_top,
            dropout=dropout,
            classes=classes,
        )


@dataclass(frozen=True)
class StageConfig:
    name: str
    epochs: int
    batch_size: int
    optimizer: str
    lr: float
    base_trainable: bool
    unfreeze_from: str | None
    freeze_batchnorm: bool
    label_smoothing: float
    early_stopping_patience: int

    @classmethod
    def from_dict(cls, name: str, value: Any) -> "StageConfig":
        where = name
        data = _mapping(value, where)
        _check_keys(
            data,
            {
                "epochs",
                "batch_size",
                "optimizer",
                "lr",
                "label_smoothing",
                "early_stopping_patience",
            },
            where,
            optional={"base_trainable", "unfreeze_from", "freeze_batchnorm"},
        )
        epochs = _int(data["epochs"], f"{where}.epochs", 1, 200)
        batch_size = _int(data["batch_size"], f"{where}.batch_size", 1, 512)
        optimizer = _str(
            data["optimizer"], f"{where}.optimizer", allowed=SUPPORTED_OPTIMIZERS
        )
        lr = _float(data["lr"], f"{where}.lr", 0.0, 1.0, minimum_inclusive=False)
        label_smoothing = _float(
            data["label_smoothing"], f"{where}.label_smoothing", 0.0, 0.5
        )
        patience = _int(
            data["early_stopping_patience"],
            f"{where}.early_stopping_patience",
            0,
            50,
        )
        default_trainable = name == "stage_b"
        base_trainable = _bool(
            data.get("base_trainable", default_trainable), f"{where}.base_trainable"
        )
        unfreeze_from = data.get("unfreeze_from")
        if unfreeze_from is not None:
            unfreeze_from = _str(unfreeze_from, f"{where}.unfreeze_from")
        freeze_batchnorm = _bool(
            data.get("freeze_batchnorm", True), f"{where}.freeze_batchnorm"
        )

        if name == "stage_a":
            if base_trainable:
                raise TrainingConfigError(
                    "stage_a.base_trainable must be false: the ImageNet base is "
                    "frozen while the head warms up."
                )
            if unfreeze_from is not None:
                raise TrainingConfigError(
                    "stage_a.unfreeze_from is not allowed; fine-tuning is stage_b."
                )
        if name == "stage_b":
            if not base_trainable:
                raise TrainingConfigError(
                    "stage_b.base_trainable must be true: stage_b fine-tunes the base."
                )
            if not unfreeze_from:
                raise TrainingConfigError(
                    "stage_b.unfreeze_from is required (for example 'block_13_expand')."
                )
        return cls(
            name=name,
            epochs=epochs,
            batch_size=batch_size,
            optimizer=optimizer,
            lr=lr,
            base_trainable=base_trainable,
            unfreeze_from=unfreeze_from,
            freeze_batchnorm=freeze_batchnorm,
            label_smoothing=label_smoothing,
            early_stopping_patience=patience,
        )


@dataclass(frozen=True)
class AugmentationConfig:
    horizontal_flip: float
    rotation: float
    zoom: float
    translate: float
    brightness: float
    contrast: float

    @classmethod
    def from_dict(cls, value: Any, where: str = "augmentation") -> "AugmentationConfig":
        data = _mapping(value, where)
        _check_keys(
            data,
            {"horizontal_flip", "rotation", "zoom", "translate", "brightness", "contrast"},
            where,
        )
        horizontal_flip = _float(
            data["horizontal_flip"], f"{where}.horizontal_flip", 0.0, 1.0
        )
        if horizontal_flip not in (0.0, 0.5):
            # Keras RandomFlip is a fixed 50 % flip; honouring an arbitrary
            # probability would need a custom layer, which is not worth it.
            raise TrainingConfigError(
                f"{where}.horizontal_flip must be 0.0 or 0.5 "
                f"(Keras RandomFlip is a 50 % flip), got {horizontal_flip}."
            )
        return cls(
            horizontal_flip=horizontal_flip,
            rotation=_float(data["rotation"], f"{where}.rotation", 0.0, 0.5),
            zoom=_float(data["zoom"], f"{where}.zoom", 0.0, 0.5),
            translate=_float(data["translate"], f"{where}.translate", 0.0, 0.5),
            brightness=_float(data["brightness"], f"{where}.brightness", 0.0, 0.5),
            contrast=_float(data["contrast"], f"{where}.contrast", 0.0, 0.5),
        )


@dataclass(frozen=True)
class CallbacksConfig:
    checkpoint_monitor: str
    checkpoint_save_best_only: bool
    early_stopping_monitor: str
    early_stopping_restore_best_weights: bool
    reduce_lr_factor: float
    reduce_lr_patience: int
    csv_log: bool

    @classmethod
    def from_dict(cls, value: Any, where: str = "callbacks") -> "CallbacksConfig":
        data = _mapping(value, where)
        _check_keys(
            data,
            {
                "checkpoint_monitor",
                "checkpoint_save_best_only",
                "early_stopping_monitor",
                "early_stopping_restore_best_weights",
                "reduce_lr_factor",
                "reduce_lr_patience",
                "csv_log",
            },
            where,
        )
        return cls(
            checkpoint_monitor=_str(
                data["checkpoint_monitor"],
                f"{where}.checkpoint_monitor",
                allowed=SUPPORTED_MONITORS,
            ),
            checkpoint_save_best_only=_bool(
                data["checkpoint_save_best_only"], f"{where}.checkpoint_save_best_only"
            ),
            early_stopping_monitor=_str(
                data["early_stopping_monitor"],
                f"{where}.early_stopping_monitor",
                allowed=SUPPORTED_MONITORS,
            ),
            early_stopping_restore_best_weights=_bool(
                data["early_stopping_restore_best_weights"],
                f"{where}.early_stopping_restore_best_weights",
            ),
            reduce_lr_factor=_float(
                data["reduce_lr_factor"], f"{where}.reduce_lr_factor", 0.0, 1.0,
                minimum_inclusive=False,
            ),
            reduce_lr_patience=_int(
                data["reduce_lr_patience"], f"{where}.reduce_lr_patience", 0, 20
            ),
            csv_log=_bool(data["csv_log"], f"{where}.csv_log"),
        )


@dataclass(frozen=True)
class ThreadsConfig:
    intra_op: int
    inter_op: int

    @classmethod
    def from_dict(cls, value: Any, where: str = "threads") -> "ThreadsConfig":
        data = _mapping(value, where)
        _check_keys(data, {"intra_op", "inter_op"}, where)
        return cls(
            intra_op=_int(data["intra_op"], f"{where}.intra_op", 1, 64),
            inter_op=_int(data["inter_op"], f"{where}.inter_op", 1, 64),
        )


@dataclass(frozen=True)
class DeterminismConfig:
    op_determinism: bool
    shuffle_seed: int

    @classmethod
    def from_dict(cls, value: Any, where: str = "determinism") -> "DeterminismConfig":
        data = _mapping(value, where)
        _check_keys(data, {"op_determinism", "shuffle_seed"}, where)
        return cls(
            op_determinism=_bool(data["op_determinism"], f"{where}.op_determinism"),
            shuffle_seed=_int(data["shuffle_seed"], f"{where}.shuffle_seed", 0, 2**32 - 1),
        )


@dataclass(frozen=True)
class BinaryConfig:
    healthy_index: int
    rule: str
    confidence: str

    @classmethod
    def from_dict(cls, value: Any, where: str = "binary") -> "BinaryConfig":
        data = _mapping(value, where)
        _check_keys(data, {"healthy_index", "rule", "confidence"}, where)
        healthy_index = _int(data["healthy_index"], f"{where}.healthy_index", 0, 100)
        if healthy_index != HEALTHY_INDEX:
            raise TrainingConfigError(
                f"{where}.healthy_index must be {HEALTHY_INDEX} "
                f"(CLASS_ORDER['Tomato___healthy']), got {healthy_index}."
            )
        rule = _str(data["rule"], f"{where}.rule")
        if rule != "p_healthy >= 0.5":
            raise TrainingConfigError(
                "binary.rule must be 'p_healthy >= 0.5' (safety-first decision), "
                f"got {rule!r}."
            )
        confidence = _str(data["confidence"], f"{where}.confidence")
        if confidence != "max(p_healthy, 1-p_healthy)":
            raise TrainingConfigError(
                "binary.confidence must be 'max(p_healthy, 1-p_healthy)', "
                f"got {confidence!r}."
            )
        return cls(healthy_index=healthy_index, rule=rule, confidence=confidence)


@dataclass(frozen=True)
class EvaluationConfig:
    primary: str
    safety: str
    calibration: str

    @classmethod
    def from_dict(cls, value: Any, where: str = "evaluation") -> "EvaluationConfig":
        data = _mapping(value, where)
        _check_keys(data, {"primary", "safety", "calibration"}, where)
        return cls(
            primary=_str(data["primary"], f"{where}.primary", allowed=SUPPORTED_PRIMARY_METRICS),
            safety=_str(data["safety"], f"{where}.safety", allowed=SUPPORTED_SAFETY_METRICS),
            calibration=_str(
                data["calibration"], f"{where}.calibration", allowed=SUPPORTED_CALIBRATION
            ),
        )


# --------------------------------------------------------------------------- #
# Root configuration
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class TrainingConfig:
    seed: int
    input: InputConfig
    model: ModelConfig
    stage_a: StageConfig
    stage_b: StageConfig
    class_weight: Mapping[str, float]
    augmentation: AugmentationConfig
    callbacks: CallbacksConfig
    threads: ThreadsConfig
    determinism: DeterminismConfig
    binary: BinaryConfig
    evaluation: EvaluationConfig
    source_path: Path | None = None

    # -- construction ------------------------------------------------------- #
    @classmethod
    def load(cls, path: str | Path | None = None) -> "TrainingConfig":
        source = Path(path) if path is not None else DEFAULT_CONFIG_PATH
        if not source.is_file():
            raise TrainingConfigError(f"Training config not found: {source}")
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise TrainingConfigError(
                f"Training config is not valid JSON: {source}: {exc}"
            ) from exc
        return cls.from_dict(data, source_path=source.resolve())

    @classmethod
    def from_dict(
        cls, value: Any, *, source_path: Path | None = None
    ) -> "TrainingConfig":
        where = "config"
        data = _mapping(value, where)
        _check_keys(
            data,
            {
                "seed",
                "input",
                "model",
                "stage_a",
                "stage_b",
                "class_weight",
                "augmentation",
                "callbacks",
                "threads",
                "determinism",
                "binary",
                "evaluation",
            },
            where,
        )
        seed = _int(data["seed"], "seed", 0, 2**32 - 1)

        raw_weights = _mapping(data["class_weight"], "class_weight")
        class_weight: dict[str, float] = {}
        for key, weight in raw_weights.items():
            full = key if key in CLASS_INDEX else SHORT_TO_FULL.get(key)
            if full is None:
                raise TrainingConfigError(
                    f"class_weight has unknown class {key!r}; expected one of "
                    f"{list(CLASS_ORDER)} or their short names."
                )
            if full in class_weight:
                raise TrainingConfigError(
                    f"class_weight specifies {full} more than once (short and full name)."
                )
            class_weight[full] = _float(
                weight, f"class_weight.{key}", 0.0, 1e6, minimum_inclusive=False
            )
        missing = sorted(set(CLASS_ORDER) - set(class_weight))
        if missing:
            raise TrainingConfigError(
                f"class_weight is missing class(es): {', '.join(missing)}."
            )

        return cls(
            seed=seed,
            input=InputConfig.from_dict(data["input"]),
            model=ModelConfig.from_dict(data["model"]),
            stage_a=StageConfig.from_dict("stage_a", data["stage_a"]),
            stage_b=StageConfig.from_dict("stage_b", data["stage_b"]),
            class_weight=class_weight,
            augmentation=AugmentationConfig.from_dict(data["augmentation"]),
            callbacks=CallbacksConfig.from_dict(data["callbacks"]),
            threads=ThreadsConfig.from_dict(data["threads"]),
            determinism=DeterminismConfig.from_dict(data["determinism"]),
            binary=BinaryConfig.from_dict(data["binary"]),
            evaluation=EvaluationConfig.from_dict(data["evaluation"]),
            source_path=source_path,
        )

    # -- serialisation ------------------------------------------------------ #
    def to_dict(self) -> dict[str, Any]:
        """Canonical JSON form, with full class names and no implicit defaults."""
        return {
            "seed": self.seed,
            "input": {
                "size": list(self.input.size),
                "range": list(self.input.value_range),
                "rescale_in_model": self.input.rescale_in_model,
            },
            "model": {
                "backbone": self.model.backbone,
                "alpha": self.model.alpha,
                "weights": self.model.weights,
                "include_top": self.model.include_top,
                "dropout": self.model.dropout,
                "classes": self.model.classes,
            },
            "stage_a": self._stage_to_dict(self.stage_a),
            "stage_b": self._stage_to_dict(self.stage_b),
            "class_weight": {name: self.class_weight[name] for name in CLASS_ORDER},
            "augmentation": {
                "horizontal_flip": self.augmentation.horizontal_flip,
                "rotation": self.augmentation.rotation,
                "zoom": self.augmentation.zoom,
                "translate": self.augmentation.translate,
                "brightness": self.augmentation.brightness,
                "contrast": self.augmentation.contrast,
            },
            "callbacks": {
                "checkpoint_monitor": self.callbacks.checkpoint_monitor,
                "checkpoint_save_best_only": self.callbacks.checkpoint_save_best_only,
                "early_stopping_monitor": self.callbacks.early_stopping_monitor,
                "early_stopping_restore_best_weights": (
                    self.callbacks.early_stopping_restore_best_weights
                ),
                "reduce_lr_factor": self.callbacks.reduce_lr_factor,
                "reduce_lr_patience": self.callbacks.reduce_lr_patience,
                "csv_log": self.callbacks.csv_log,
            },
            "threads": {"intra_op": self.threads.intra_op, "inter_op": self.threads.inter_op},
            "determinism": {
                "op_determinism": self.determinism.op_determinism,
                "shuffle_seed": self.determinism.shuffle_seed,
            },
            "binary": {
                "healthy_index": self.binary.healthy_index,
                "rule": self.binary.rule,
                "confidence": self.binary.confidence,
            },
            "evaluation": {
                "primary": self.evaluation.primary,
                "safety": self.evaluation.safety,
                "calibration": self.evaluation.calibration,
            },
        }

    @staticmethod
    def _stage_to_dict(stage: StageConfig) -> dict[str, Any]:
        return {
            "epochs": stage.epochs,
            "batch_size": stage.batch_size,
            "optimizer": stage.optimizer,
            "lr": stage.lr,
            "base_trainable": stage.base_trainable,
            "unfreeze_from": stage.unfreeze_from,
            "freeze_batchnorm": stage.freeze_batchnorm,
            "label_smoothing": stage.label_smoothing,
            "early_stopping_patience": stage.early_stopping_patience,
        }

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(self.to_dict(), indent=2, sort_keys=False) + "\n",
            encoding="utf-8",
        )
        return target

    # -- conveniences ------------------------------------------------------- #
    @property
    def class_names(self) -> tuple[str, ...]:
        return CLASS_ORDER

    @property
    def healthy_index(self) -> int:
        return HEALTHY_INDEX

    def binary_label(self, class_index: int) -> str:
        if not 0 <= class_index < len(CLASS_ORDER):
            raise TrainingConfigError(f"class_index out of range: {class_index}")
        return BINARY_BY_CLASS[CLASS_ORDER[class_index]]
