# Positive vs Negative Review Logic

```mermaid
flowchart TD
    A["All 10,000 development records"]
    B["Current Dictionary"]

    C["Dictionary Positive<br/>Example: 600 records"]
    D["Dictionary Negative<br/>Example: 9,400 records"]

    E["Random review sample<br/>Example: 50 records"]
    F["Residual review sample"]

    G["TP / FP"]
    H["FN / TN"]

    A --> B
    B --> C
    B --> D
    C --> E
    D --> F
    E --> G
    F --> H
```