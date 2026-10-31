# Verified Experiment Results

Source: `audit/measurements.json`. All optima are limited to the tested grid. Thresholds in the comparison tables were tuned on the same datasets used for evaluation. The threshold transfer results are reported separately and use the target labels only for evaluation. SSR measures the reduction in the number of candidates. Human review time was outside the scope of the measurement.

Environment: {"python": "3.14.3 (tags/v3.14.3:323c59a, Feb  3 2026, 16:04:56) [MSC v.1944 64 bit (AMD64)]", "platform": "Windows-11-10.0.26300-SP0", "processor": "AMD64 Family 23 Model 96 Stepping 1, AuthenticAMD", "logical_cpus": 12, "device": "cpu", "model": "paraphrase-multilingual-MiniLM-L12-v2", "model_revision": "main", "packages": {"numpy": "2.5.3", "torch": "2.14.1", "sentence-transformers": "6.1.0", "scikit-learn": "1.9.1", "scipy": "1.18.1"}}

## datasets

| Dataset / Mode | Number of requirements | Architectural components | Possible pairs | Ground-truth links |
| --- | --- | --- | --- | --- |
| S-prepared | 20 | 1 | 190 | 19 |
| M-prepared | 60 | 4 | 1770 | 103 |
| M-auto | 60 | 4 | 1770 | 103 |
| Eng-auto | 50 | 7 | 1225 | 18 |
| Rent-prepared | 20 | 4 | 190 | 10 |
| Rent-auto | 20 | 4 | 190 | 10 |

## M-prepared

| Method | τ* | TP | FP | FN | P | R | F₁ | FDR, % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TF-IDF | 0.10 | 55 | 246 | 48 | 0.183 | 0.534 | 0.272 | 81.7 |
| BERT | 0.50 | 41 | 88 | 62 | 0.318 | 0.398 | 0.353 | 68.2 |
| AOC | 0.60 | 28 | 34 | 75 | 0.452 | 0.272 | 0.339 | 54.8 |
| RAE | 0.55 | 56 | 237 | 47 | 0.191 | 0.544 | 0.283 | 80.9 |
| BERT + AOC | 0.45 | 61 | 95 | 42 | 0.391 | 0.592 | 0.471 | 60.9 |

## M-auto

| Method | τ* | TP | FP | FN | P | R | F₁ | FDR, % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TF-IDF | 0.10 | 55 | 246 | 48 | 0.183 | 0.534 | 0.272 | 81.7 |
| BERT | 0.50 | 41 | 88 | 62 | 0.318 | 0.398 | 0.353 | 68.2 |
| AOC | 0.25 | 72 | 248 | 31 | 0.225 | 0.699 | 0.340 | 77.5 |
| RAE | 0.50 | 37 | 82 | 66 | 0.311 | 0.359 | 0.333 | 68.9 |
| BERT + AOC | 0.40 | 51 | 92 | 52 | 0.357 | 0.495 | 0.415 | 64.3 |

## Eng-auto

| Method | τ* | TP | FP | FN | P | R | F₁ | FDR, % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TF-IDF | 0.15 | 6 | 59 | 12 | 0.092 | 0.333 | 0.145 | 90.8 |
| BERT | 0.55 | 3 | 4 | 15 | 0.429 | 0.167 | 0.240 | 57.1 |
| AOC | 0.25 | 3 | 46 | 15 | 0.061 | 0.167 | 0.090 | 93.9 |
| RAE | 0.30 | 3 | 75 | 15 | 0.038 | 0.167 | 0.062 | 96.2 |
| BERT + AOC | 0.45 | 2 | 2 | 16 | 0.500 | 0.111 | 0.182 | 50.0 |

## cross_dataset

| Dataset | TF-IDF | BERT | AOC | RAE | BERT + AOC |
| --- | --- | --- | --- | --- | --- |
| S-prepared | 0.415 | 0.500 | 0.400 | 0.250 | 0.509 |
| M-prepared | 0.272 | 0.353 | 0.339 | 0.283 | 0.471 |
| M-auto | 0.272 | 0.353 | 0.340 | 0.333 | 0.415 |
| Eng-auto | 0.145 | 0.240 | 0.090 | 0.062 | 0.182 |
| Rent-prepared | 0.194 | 0.500 | 0.178 | 0.286 | 0.444 |
| Rent-auto | 0.200 | 0.345 | 0.286 | 0.242 | 0.357 |

## reference

| Dataset | AOC, formula (2.1) | Hybrid, formula (2.3) | Component-aware hybrid |
| --- | --- | --- | --- |
| S-prepared | 0.308 | 0.491 | 0.509 |
| M-prepared | 0.289 | 0.358 | 0.471 |
| M-auto | 0.214 | 0.333 | 0.415 |
| Eng-auto | 0.118 | 0.205 | 0.182 |
| Rent-prepared | 0.235 | 0.364 | 0.444 |
| Rent-auto | 0.148 | 0.308 | 0.357 |

## alpha

| α | τ*, M-prepared | F₁, M-prepared | τ*, M-auto | F₁, M-auto |
| --- | --- | --- | --- | --- |
| 0.0 | 0.60 | 0.339 | 0.25 | 0.340 |
| 0.2 | 0.50 | 0.392 | 0.30 | 0.367 |
| 0.4 | 0.45 | 0.421 | 0.35 | 0.382 |
| 0.6 | 0.45 | 0.471 | 0.40 | 0.415 |
| 0.8 | 0.45 | 0.411 | 0.45 | 0.387 |
| 1.0 | 0.50 | 0.353 | 0.50 | 0.353 |

## tau

| τ | Candidates | TP | FP | P | R | F₁ |
| --- | --- | --- | --- | --- | --- | --- |
| 0.10 | 1599 | 103 | 1496 | 0.064 | 1.000 | 0.121 |
| 0.15 | 1383 | 103 | 1280 | 0.074 | 1.000 | 0.139 |
| 0.20 | 1082 | 101 | 981 | 0.093 | 0.981 | 0.170 |
| 0.25 | 791 | 97 | 694 | 0.123 | 0.942 | 0.217 |
| 0.30 | 568 | 93 | 475 | 0.164 | 0.903 | 0.277 |
| 0.35 | 405 | 87 | 318 | 0.215 | 0.845 | 0.343 |
| 0.40 | 273 | 76 | 197 | 0.278 | 0.738 | 0.404 |
| 0.45 | 156 | 61 | 95 | 0.391 | 0.592 | 0.471 |
| 0.50 | 90 | 41 | 49 | 0.456 | 0.398 | 0.425 |
| 0.55 | 34 | 18 | 16 | 0.529 | 0.175 | 0.263 |
| 0.60 | 14 | 10 | 4 | 0.714 | 0.097 | 0.171 |
| 0.65 | 6 | 5 | 1 | 0.833 | 0.049 | 0.092 |
| 0.70 | 4 | 4 | 0 | 1.000 | 0.039 | 0.075 |
| 0.75 | 2 | 2 | 0 | 1.000 | 0.019 | 0.038 |
| 0.80 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 |
| 0.85 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 |
| 0.90 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 |

## transfer

| Method | τ from M-auto | F₁, Eng-auto | F₁, Rent-auto |
| --- | --- | --- | --- |
| TF-IDF | 0.10 | 0.067 | 0.192 |
| BERT | 0.50 | 0.200 | 0.345 |
| AOC | 0.25 | 0.090 | 0.174 |
| RAE | 0.50 | 0.000 | 0.167 |
| BERT + AOC | 0.40 | 0.111 | 0.357 |

## impact

| Dataset | Method | Candidates | TP | FP | FN | IDA, % | P | SSR, % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M-prepared | TF-IDF | 0 | 0 | 0 | 5 | 0.0 | 0.000 | 100.0 |
| M-prepared | BERT | 20 | 2 | 18 | 3 | 40.0 | 0.100 | 66.7 |
| M-prepared | AOC | 46 | 5 | 41 | 0 | 100.0 | 0.109 | 23.3 |
| M-prepared | BERT + AOC | 31 | 5 | 26 | 0 | 100.0 | 0.161 | 48.3 |
| M-auto | TF-IDF | 0 | 0 | 0 | 5 | 0.0 | 0.000 | 100.0 |
| M-auto | BERT | 20 | 2 | 18 | 3 | 40.0 | 0.100 | 66.7 |
| M-auto | AOC | 17 | 2 | 15 | 3 | 40.0 | 0.118 | 71.7 |
| M-auto | BERT + AOC | 16 | 2 | 14 | 3 | 40.0 | 0.125 | 73.3 |
| Eng-auto | TF-IDF | 0 | 0 | 0 | 3 | 0.0 | 0.000 | 100.0 |
| Eng-auto | BERT | 2 | 1 | 1 | 2 | 33.3 | 0.500 | 96.0 |
| Eng-auto | AOC | 12 | 0 | 12 | 3 | 0.0 | 0.000 | 76.0 |
| Eng-auto | BERT + AOC | 3 | 1 | 2 | 2 | 33.3 | 0.333 | 94.0 |
| M-mod-REQ-S-13 | TF-IDF | 0 | 0 | 0 | 4 | 0.0 | 0.000 | 100.0 |
| M-mod-REQ-S-13 | BERT | 15 | 1 | 14 | 3 | 25.0 | 0.067 | 74.6 |
| M-mod-REQ-S-13 | AOC | 50 | 4 | 46 | 0 | 100.0 | 0.080 | 15.3 |
| M-mod-REQ-S-13 | BERT + AOC | 29 | 2 | 27 | 2 | 50.0 | 0.069 | 50.8 |

## grouping

| Dataset | ARI | Homogeneity | Component match, % | Cross-component candidates |
| --- | --- | --- | --- | --- |
| S-prepared | 1.000 | 1.000 | 100.0 | 0 |
| M-prepared | 0.514 | 0.537 | 75.0 | 9 |
| M-auto | 0.414 | 0.415 | 70.0 | 9 |
| Eng-auto | 0.167 | 0.401 | 48.0 | 1 |
| Rent-prepared | 0.180 | 0.377 | 55.0 | 0 |
| Rent-auto | 0.117 | 0.320 | 55.0 | 0 |

## timings

| N | Pairs | TF-IDF, s | BERT, s | BERT + AOC, s |
| --- | --- | --- | --- | --- |
| 20 | 190 | 0.006 ± 0.001 | 0.133 ± 0.003 | 0.332 ± 0.016 |
| 60 | 1770 | 0.016 ± 0.002 | 0.476 ± 0.017 | 1.084 ± 0.089 |
| 100 | 4950 | 0.027 ± 0.008 | 0.897 ± 0.105 | 1.854 ± 0.376 |
| 150 | 11175 | 0.038 ± 0.008 | 1.137 ± 0.103 | 2.233 ± 0.229 |
| 200 | 19900 | 0.053 ± 0.011 | 1.653 ± 0.214 | 3.290 ± 0.328 |
| 300 | 44850 | 0.076 ± 0.005 | 2.337 ± 0.200 | 4.510 ± 0.526 |
