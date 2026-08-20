# Dictionary Development Pipeline

```mermaid
flowchart TD

    A[ALL ED PRESENTATIONS]
    B[Three ED free-text fields<br/>Presenting complaint<br/>Clinical note<br/>Discharge summary]
    C[DEVELOPMENT SET]
    D[Seed Dictionary]
    E[Include / Exclude Rules]

    F[Dictionary Positive]
    G[Dictionary Negative]

    H[Random sample]
    I[Residual sample]

    J[Manual review]
    K[Manual review]

    L[TP / FP]
    M[FN / TN]

    N[Find FP expressions]
    O[Find missed expressions]

    P[Update Dictionary]
    Q[Save Iteration Record]

    R[Performance trends<br/>PPV / residual FN / term yield]

    S{SATURATION?}

    T[FREEZE DICTIONARY]
    U[INDEPENDENT VALIDATION]
    V[Manual gold standard]
    W[TP / FP / FN / TN]
    X[Sensitivity / Specificity<br/>PPV / NPV / 95% CI]

    Y[FULL DATASET RUN]
    Z[Compare structured vs free text]
    AA[Quantify information uplift]

    A --> B
    B --> C
    C --> D
    D --> E

    E --> F
    E --> G

    F --> H
    G --> I

    H --> J
    I --> K

    J --> L
    K --> M

    L --> N
    M --> O

    N --> P
    O --> P

    P --> Q
    Q --> R
    R --> S

    S -- No --> D
    S -- Yes --> T

    T --> U
    U --> V
    V --> W
    W --> X

    X --> Y
    Y --> Z
    Z --> AA