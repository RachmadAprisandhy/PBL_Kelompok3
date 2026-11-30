
from pathlib import Path
import cv2
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

import main

DATASET_DIR = Path(
    r"G:\.shortcut-targets-by-id\1AI7SzEx1Y6mTJAbThxljTH7OK8BntuUO\Banana Images\Real Dataset\test"
)

y_true = []
y_pred = []
failed = 0

extensions = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

print("Mulai evaluasi Random Forest...")

for class_dir in sorted(DATASET_DIR.iterdir()):
    if not class_dir.is_dir():
        continue

    label = class_dir.name

    for image_path in class_dir.rglob("*"):
        if image_path.suffix.lower() not in extensions:
            continue

        image = cv2.imread(str(image_path))

        if image is None:
            failed += 1
            continue

        try:
            features = main.extract_all_features(image)

            input_data = pd.DataFrame(
                [features],
                columns=main.feature_names
            )

            prediction = main.model.predict(input_data)[0]

            y_true.append(label)
            y_pred.append(str(prediction))

        except Exception as error:
            failed += 1
            print(f"Gagal: {image_path.name} - {error}")

print("\n========== HASIL EVALUASI ==========")
print(f"Total gambar berhasil: {len(y_true)}")
print(f"Gambar gagal diproses: {failed}")

if y_true:
    accuracy = accuracy_score(y_true, y_pred)

    print(f"\nACCURACY: {accuracy * 100:.2f}%")

    print("\nCLASSIFICATION REPORT:")
    print(classification_report(
        y_true,
        y_pred,
        labels=main.class_names,
        zero_division=0
    ))

    print("\nCONFUSION MATRIX:")
    print(confusion_matrix(
        y_true,
        y_pred,
        labels=main.class_names
    ))

    print("\nUrutan kelas:", main.class_names)
else:
    print("Tidak ada gambar yang berhasil dievaluasi.")
