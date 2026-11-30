"""Train the five-class texture Random Forest used by the grading API.

Example (run from any folder):
    python /path/to/backend_api/train_nonbanana_rf.py \
        --dataset-dir "/path/to/Real Dataset/train"

The dataset directory must contain Grade A, Grade B, Grade C, Grade D, and
Non-Pisang subfolders. Images are split into stratified train/test sets. The
new model files use separate names, preserving the existing four-class model.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import cv2
import joblib
import numpy as np
from skimage.feature import graycoprops
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import train_test_split


BASE_DIR = Path(__file__).resolve().parent
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
IMAGE_SIZE = (224, 224)
GRABCUT_KERNEL = np.ones((5, 5), np.uint8)
GLCM_OFFSETS = [(0, 1), (-1, 1), (-1, 0), (-1, -1)]
CLASS_NAMES = ["Grade A", "Grade B", "Grade C", "Grade D", "Non-Pisang"]
FEATURE_NAMES = [
    "Texture_contrast_0",
    "Texture_homogeneity_0",
    "Texture_contrast_45",
    "Texture_homogeneity_45",
    "Texture_contrast_90",
    "Texture_homogeneity_90",
    "Texture_contrast_135",
    "Texture_homogeneity_135",
    "Texture_energy_mean",
    "Texture_correlation_mean",
    "H_mean",
    "H_std",
    "S_mean",
    "V_mean",
    "Shape_aspect_ratio",
    "Shape_solidity",
]


def resolve_directory(value: str, description: str) -> Path:
    """Resolve an input directory, accepting absolute or convenient relative paths."""
    raw = Path(value).expanduser()
    candidates = [raw] if raw.is_absolute() else [
        Path.cwd() / raw,
        BASE_DIR / raw,
        BASE_DIR.parent / raw,
    ]
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved.is_dir():
            return resolved
    checked = ", ".join(str(path.resolve()) for path in candidates)
    raise FileNotFoundError(f"{description} folder not found. Checked: {checked}")


def collect_images(folder: Path, exclude_dirs: list[Path] | None = None) -> list[Path]:
    excluded = [path.resolve() for path in (exclude_dirs or [])]
    return sorted(
        path for path in folder.rglob("*")
        if path.is_file()
        and path.suffix.lower() in IMAGE_EXTENSIONS
        and not any(path.resolve().is_relative_to(excluded_path) for excluded_path in excluded)
    )


def preprocess_image(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    image = cv2.resize(image, IMAGE_SIZE)
    mask = np.zeros(image.shape[:2], np.uint8)
    height, width = image.shape[:2]
    rectangle = (
        int(width * 0.03), int(height * 0.03),
        int(width * 0.94), int(height * 0.94),
    )
    background_model = np.zeros((1, 65), np.float64)
    foreground_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(
        image,
        mask,
        rectangle,
        background_model,
        foreground_model,
        5,
        cv2.GC_INIT_WITH_RECT,
    )
    mask = np.where(
        (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0
    ).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, GRABCUT_KERNEL)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, GRABCUT_KERNEL)
    if cv2.countNonZero(mask) == 0:
        raise ValueError("Foreground segmentation returned an empty mask")
    return image, mask


def texture_features(image: np.ndarray, mask: np.ndarray) -> list[float]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    quantized = (gray // 32).astype(np.uint8)
    object_mask = mask == 255
    height, width = gray.shape
    glcm = np.zeros((8, 8, 1, len(GLCM_OFFSETS)), dtype=np.float64)

    for index, (dy, dx) in enumerate(GLCM_OFFSETS):
        y1, y2 = max(0, -dy), min(height, height - dy)
        x1, x2 = max(0, -dx), min(width, width - dx)
        source = quantized[y1:y2, x1:x2]
        target = quantized[y1 + dy:y2 + dy, x1 + dx:x2 + dx]
        valid = (
            object_mask[y1:y2, x1:x2]
            & object_mask[y1 + dy:y2 + dy, x1 + dx:x2 + dx]
        )
        np.add.at(glcm[:, :, 0, index], (source[valid], target[valid]), 1)

    glcm += glcm.transpose(1, 0, 2, 3)
    for index in range(glcm.shape[3]):
        total = glcm[:, :, 0, index].sum()
        if total:
            glcm[:, :, 0, index] /= total

    # Match the existing experiment's order: contrast/homogeneity alternate
    # for each direction.
    directional = [
        value
        for pair in zip(
            graycoprops(glcm, "contrast")[0],
            graycoprops(glcm, "homogeneity")[0],
        )
        for value in pair
    ]
    energy = float(np.mean(graycoprops(glcm, "energy")))
    correlation = float(np.mean(graycoprops(glcm, "correlation")))
    return directional + [energy, correlation]


def shape_features(mask: np.ndarray) -> list[float]:
    contours, _ = cv2.findContours(
        mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contours:
        return [0.0, 0.0]
    contour = max(contours, key=cv2.contourArea)
    area = float(cv2.contourArea(contour))
    _, (width, height), _ = cv2.minAreaRect(contour)
    aspect_ratio = max(width, height) / max(min(width, height), 1e-6)
    hull_area = float(cv2.contourArea(cv2.convexHull(contour)))
    solidity = area / hull_area if hull_area > 0 else 0.0
    return [float(aspect_ratio), float(solidity)]


def extract_features(path: Path) -> list[float]:
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("OpenCV could not read this image")
    processed, mask = preprocess_image(image)
    hsv = cv2.cvtColor(processed, cv2.COLOR_BGR2HSV)
    object_hsv = hsv[mask == 255]
    if not len(object_hsv):
        raise ValueError("No foreground pixels after segmentation")

    color = [
        float(np.mean(object_hsv[:, 0])),
        float(np.std(object_hsv[:, 0])),
        float(np.mean(object_hsv[:, 1])),
        float(np.mean(object_hsv[:, 2])),
    ]
    gray_texture = texture_features(processed, mask)
    shape = shape_features(mask)
    features = gray_texture[:8] + gray_texture[8:] + color + shape
    if len(features) != len(FEATURE_NAMES):
        raise ValueError(f"Expected {len(FEATURE_NAMES)} features, got {len(features)}")
    return features


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Retrain one five-class grade/non-banana Random Forest."
    )
    parser.add_argument(
        "--dataset-dir",
        required=True,
        help="Folder containing Grade A-D and Non-Pisang class subfolders.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(BASE_DIR),
        help="Where to save the model and metadata (default: this backend_api folder).",
    )
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--trees", type=int, default=500)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not 0.05 <= args.test_size <= 0.5:
        raise ValueError("--test-size must be between 0.05 and 0.5")
    if args.trees < 1:
        raise ValueError("--trees must be at least 1")

    dataset_dir = resolve_directory(args.dataset_dir, "Training dataset")
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    samples: list[tuple[Path, str]] = []
    for label in CLASS_NAMES:
        folder = dataset_dir / label
        if not folder.is_dir():
            raise FileNotFoundError(f"Class folder missing: {folder}")
        paths = collect_images(folder)
        if len(paths) < 2:
            raise ValueError(f"Need at least 2 images in {folder}; found {len(paths)}")
        print(f"{label}: {len(paths)} images in {folder}", flush=True)
        samples.extend((path, label) for path in paths)

    paths = [path for path, _ in samples]
    labels = [label for _, label in samples]
    train_paths, test_paths, y_train, y_test = train_test_split(
        paths,
        labels,
        test_size=args.test_size,
        random_state=args.seed,
        stratify=labels,
    )

    failed: list[dict[str, str]] = []

    def build_matrix(image_paths: list[Path], split_name: str) -> tuple[np.ndarray, list[str]]:
        rows: list[list[float]] = []
        valid_labels: list[str] = []
        label_by_path = {path: label for path, label in samples}
        for index, path in enumerate(image_paths, start=1):
            try:
                rows.append(extract_features(path))
                valid_labels.append(label_by_path[path])
            except Exception as exc:
                failed.append({"split": split_name, "path": str(path), "error": str(exc)})
            if index % 50 == 0 or index == len(image_paths):
                print(f"{split_name}: processed {index}/{len(image_paths)}", flush=True)
        return np.asarray(rows, dtype=np.float64), valid_labels

    x_train, y_train_valid = build_matrix(train_paths, "train")
    x_test, y_test_valid = build_matrix(test_paths, "test")
    for label in CLASS_NAMES:
        if y_train_valid.count(label) < 2 or y_test_valid.count(label) < 1:
            raise ValueError(
                f"Too few usable {label} images after preprocessing. "
                "Check the input images and try again."
            )

    model = RandomForestClassifier(
        n_estimators=args.trees,
        class_weight="balanced_subsample",
        max_features="sqrt",
        random_state=args.seed,
        n_jobs=-1,
    )
    model.fit(x_train, y_train_valid)
    predictions = model.predict(x_test)

    model_path = output_dir / "random_forest_texture_1042_full_5class.pkl"
    metadata_path = output_dir / "feature_random_forest_texture_1042_full_5class.json"
    class_path = output_dir / "class_random_forest_texture_1042_full_5class.pkl"
    report_path = output_dir / "training_report_5class.json"
    joblib.dump(model, model_path)
    joblib.dump(CLASS_NAMES, class_path)

    metadata: dict[str, Any] = {
        "classes": CLASS_NAMES,
        "feature_names": FEATURE_NAMES,
        "image_size": list(IMAGE_SIZE),
        "feature_method": "GrabCut + GLCM texture/color/shape, 16 features",
        "model_file": model_path.name,
        "class_file": class_path.name,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    report = {
        "dataset_source": str(dataset_dir),
        "train_images_used": len(y_train_valid),
        "test_images_used": len(y_test_valid),
        "class_counts_train": {
            label: y_train_valid.count(label) for label in CLASS_NAMES
        },
        "class_counts_test": {label: y_test_valid.count(label) for label in CLASS_NAMES},
        "test_size": args.test_size,
        "random_seed": args.seed,
        "accuracy": float(accuracy_score(y_test_valid, predictions)),
        "macro_f1": float(f1_score(y_test_valid, predictions, average="macro")),
        "classification_report": classification_report(
            y_test_valid, predictions, labels=CLASS_NAMES, output_dict=True, zero_division=0
        ),
        "confusion_matrix_labels": CLASS_NAMES,
        "confusion_matrix": confusion_matrix(
            y_test_valid, predictions, labels=CLASS_NAMES
        ).tolist(),
        "failed_images": failed,
        "model_file": model_path.name,
        "metadata_file": metadata_path.name,
        "class_file": class_path.name,
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Model saved: {model_path}")
    print(f"Metadata saved: {metadata_path}")
    print(f"Evaluation report saved: {report_path}")
    print(f"Test accuracy: {report['accuracy']:.3f}; macro F1: {report['macro_f1']:.3f}")


if __name__ == "__main__":
    main()
