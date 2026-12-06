# PlantVillage Dataset Setup

AgriSmart AI's crop disease classifier is designed around the **PlantVillage** public dataset (focusing initially on Tomato, Potato, and Maize leaf classes).

## Expected Directory Layout for Training

```text
ml_models/datasets/plantvillage/
├── train/
│   ├── Tomato___Healthy/
│   ├── Tomato___Early_Blight/
│   ├── Tomato___Late_Blight/
│   ├── Potato___Healthy/
│   ├── Potato___Early_Blight/
│   ├── Potato___Late_Blight/
│   ├── Maize___Healthy/
│   ├── Maize___Northern_Leaf_Blight/
│   └── Maize___Common_Rust/
└── val/
    └── (same class folders)
```

## Important Evaluation Note
PlantVillage images are mostly captured on uniform laboratory backgrounds. Strong accuracy on PlantVillage validation splits does **not** guarantee real-world field readiness. Before field deployment, fine-tune and evaluate on real farm photographs collected under diverse lighting and natural soil backgrounds.
