## Confusion Matrix

| Dictionary result | Manual review = Target | Manual review = Non-target |
| --- | --- | --- |
| Positive | TP | FP |
| Negative | FN | TN |

## Metrics

- Sensitivity = TP / (TP + FN)
- Specificity = TN / (TN + FP)
- PPV = TP / (TP + FP)
- NPV = TN / (TN + FN)

## Interpretation

- Sensitivity: Of all true target cases, how many were detected?
- Specificity: Of all true non-target cases, how many were correctly excluded?
- PPV: Of all dictionary-positive cases, how many were truly target cases?
- NPV: Of all dictionary-negative cases, how many were truly non-target cases?