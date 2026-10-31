# Final Experiment Results

Source: `server/experiments/results/final/measurements.json`, run completed 2026-11-26T09:24:29.007431+00:00. All optima are limited to the tested grid. Thresholds in the comparison tables were tuned on the same datasets used for evaluation. The threshold transfer results are reported separately and use the target labels only for evaluation. SSR measures the reduction in the number of candidates. Human review time was outside the scope of the measurement.

Environment: {"python": "3.14.3 (tags/v3.14.3:323c59a, Feb 3 2026, 16:04:56) [MSC v.1944 64 bit (AMD64)]", "platform": "Windows-11-10.0.26300-SP0", "processor": "AMD64 Family 23 Model 96 Stepping 1, AuthenticAMD", "logical_cpus": 12, "device": "cpu", "model": "paraphrase-multilingual-MiniLM-L12-v2", "model_revision": "main", "packages": {"numpy": "2.5.3", "torch": "2.14.1", "sentence-transformers": "6.1.0", "scikit-learn": "1.9.1", "scipy": "1.18.1"}}

## Key Figures

```json
{
  "F1 M-prepared": {
    "TF-IDF": "0,272",
    "SBERT": "0,353",
    "AOC": "0,339",
    "RAE": "0,283",
    "SBERT + AOC": "0,471",
    "SBERT + RAE": "0,408"
  },
  "Hybrid improvement over SBERT, %": "33,3",
  "Hybrid improvement over TF-IDF, %": "73,0",
  "FDR M-prepared, %": {
    "TF-IDF": "81,7",
    "SBERT": "68,2",
    "AOC": "54,8",
    "RAE": "80,9",
    "SBERT + AOC": "60,9",
    "SBERT + RAE": "64,8"
  },
  "Hybrid runtime for 300 requirements, s": "3,587 ± 0,118",
  "Hybrid runtime range for 300 requirements, s": "3,494–3,785",
  "Hybrid runtime for 100 requirements, s": "1,306 ± 0,044",
  "Longest hybrid run for 60 requirements, s": "0,832",
  "Impact": {
    "M-prepared": {
      "TF-IDF": "0 of 5, candidates 0, IDA 0,0, SSR 100,0, P 0,0",
      "SBERT": "2 of 5, candidates 20, IDA 40,0, SSR 66,7, P 10,0",
      "AOC": "5 of 5, candidates 46, IDA 100,0, SSR 23,3, P 10,9",
      "SBERT + AOC": "5 of 5, candidates 31, IDA 100,0, SSR 48,3, P 16,1"
    },
    "M-auto": {
      "TF-IDF": "0 of 5, candidates 0, IDA 0,0, SSR 100,0, P 0,0",
      "SBERT": "2 of 5, candidates 20, IDA 40,0, SSR 66,7, P 10,0",
      "AOC": "2 of 5, candidates 17, IDA 40,0, SSR 71,7, P 11,8",
      "SBERT + AOC": "2 of 5, candidates 16, IDA 40,0, SSR 73,3, P 12,5"
    },
    "Eng-auto": {
      "TF-IDF": "0 of 3, candidates 0, IDA 0,0, SSR 100,0, P 0,0",
      "SBERT": "1 of 3, candidates 2, IDA 33,3, SSR 96,0, P 50,0",
      "AOC": "0 of 3, candidates 12, IDA 0,0, SSR 76,0, P 0,0",
      "SBERT + AOC": "1 of 3, candidates 3, IDA 33,3, SSR 94,0, P 33,3"
    },
    "M-mod-REQ-S-13": {
      "TF-IDF": "0 of 8, candidates 0, IDA 0,0, SSR 100,0, P 0,0",
      "SBERT": "2 of 8, candidates 15, IDA 25,0, SSR 74,6, P 13,3",
      "AOC": "8 of 8, candidates 50, IDA 100,0, SSR 15,3, P 16,0",
      "SBERT + AOC": "4 of 8, candidates 29, IDA 50,0, SSR 50,8, P 13,8"
    }
  }
}
```

## datasets

| Dataset | Mode     | Number of requirements | Components | Possible pairs | Ground-truth links |
| ------- | -------- | ---------------------- | ---------- | -------------- | ------------------ |
| S       | prepared | 20                     | 1          | 190            | 19                 |
| M       | prepared | 60                     | 4          | 1770           | 103                |
| M       | auto     | 60                     | 4          | 1770           | 103                |
| Eng     | auto     | 50                     | 7          | 1225           | 18                 |
| Rent    | prepared | 20                     | 4          | 190            | 10                 |
| Rent    | auto     | 20                     | 4          | 190            | 10                 |

## transfer

| Method             | τ from M-auto | F1, Eng-auto | F1, Rent-auto | τ from M-prepared | F1, Rent-prepared |
| ------------------ | ------------- | ------------ | ------------- | ----------------- | ----------------- |
| TF-IDF             | 0,10          | 0,067        | 0,192         | 0,10              | 0,192             |
| SBERT              | 0,50          | 0,200        | 0,345         | 0,50              | 0,345             |
| AOC                | 0,25          | 0,090        | 0,174         | 0,60              | 0,143             |
| RAE                | 0,50          | 0,000        | 0,167         | 0,55              | 0,250             |
| Hybrid SBERT + AOC | 0,40          | 0,111        | 0,357         | 0,45              | 0,308             |
| Hybrid SBERT + RAE | 0,45          | 0,125        | 0,345         | 0,50              | 0,364             |

## M-prepared

| Method             | Threshold τ\* | TP  | FP  | FN  | Precision P | Recall R | F1 score | FDR, % |
| ------------------ | ------------- | --- | --- | --- | ----------- | -------- | -------- | ------ |
| TF-IDF             | 0,10          | 55  | 246 | 48  | 0,183       | 0,534    | 0,272    | 81,7   |
| SBERT              | 0,50          | 41  | 88  | 62  | 0,318       | 0,398    | 0,353    | 68,2   |
| AOC                | 0,60          | 28  | 34  | 75  | 0,452       | 0,272    | 0,339    | 54,8   |
| RAE                | 0,55          | 56  | 237 | 47  | 0,191       | 0,544    | 0,283    | 80,9   |
| Hybrid SBERT + AOC | 0,45          | 61  | 95  | 42  | 0,391       | 0,592    | 0,471    | 60,9   |
| Hybrid SBERT + RAE | 0,50          | 50  | 92  | 53  | 0,352       | 0,485    | 0,408    | 64,8   |

## M-auto

| Method             | Threshold τ\* | TP  | FP  | FN  | Precision P | Recall R | F1 score | FDR, % |
| ------------------ | ------------- | --- | --- | --- | ----------- | -------- | -------- | ------ |
| TF-IDF             | 0,10          | 55  | 246 | 48  | 0,183       | 0,534    | 0,272    | 81,7   |
| SBERT              | 0,50          | 41  | 88  | 62  | 0,318       | 0,398    | 0,353    | 68,2   |
| AOC                | 0,25          | 72  | 248 | 31  | 0,225       | 0,699    | 0,340    | 77,5   |
| RAE                | 0,50          | 37  | 82  | 66  | 0,311       | 0,359    | 0,333    | 68,9   |
| Hybrid SBERT + AOC | 0,40          | 51  | 92  | 52  | 0,357       | 0,495    | 0,415    | 64,3   |
| Hybrid SBERT + RAE | 0,45          | 49  | 96  | 54  | 0,338       | 0,476    | 0,395    | 66,2   |

## other

| Dataset | Mode     | Method             | Threshold τ\* | Precision P | Recall R | F1 score | FDR, % |
| ------- | -------- | ------------------ | ------------- | ----------- | -------- | -------- | ------ |
| Eng     | auto     | SBERT              | 0,55          | 0,429       | 0,167    | 0,240    | 57,1   |
| Eng     | auto     | Hybrid SBERT + AOC | 0,45          | 0,500       | 0,111    | 0,182    | 50,0   |
| Eng     | auto     | Hybrid SBERT + RAE | 0,50          | 0,500       | 0,111    | 0,182    | 50,0   |
| Rent    | prepared | SBERT              | 0,50          | 0,263       | 0,500    | 0,345    | 73,7   |
| Rent    | prepared | Hybrid SBERT + AOC | 0,50          | 0,500       | 0,400    | 0,444    | 50,0   |
| Rent    | prepared | Hybrid SBERT + RAE | 0,45          | 0,318       | 0,700    | 0,438    | 68,2   |

## cross_dataset

| Dataset | Mode     | TF-IDF | SBERT | AOC   | RAE   | SBERT + AOC | SBERT + RAE |
| ------- | -------- | ------ | ----- | ----- | ----- | ----------- | ----------- |
| S       | prepared | 0,415  | 0,500 | 0,400 | 0,250 | 0,509       | 0,431       |
| M       | prepared | 0,272  | 0,353 | 0,339 | 0,283 | 0,471       | 0,408       |
| M       | auto     | 0,272  | 0,353 | 0,340 | 0,333 | 0,415       | 0,395       |
| Eng     | auto     | 0,145  | 0,240 | 0,090 | 0,062 | 0,182       | 0,182       |
| Rent    | prepared | 0,200  | 0,345 | 0,178 | 0,286 | 0,444       | 0,438       |
| Rent    | auto     | 0,200  | 0,345 | 0,286 | 0,242 | 0,357       | 0,364       |

## bootstrap

| Dataset | Mode     | SBERT       | SBERT + AOC | SBERT + RAE | Difference between SBERT + AOC and SBERT |
| ------- | -------- | ----------- | ----------- | ----------- | ---------------------------------------- |
| S       | prepared | 0,231–0,667 | 0,340–0,656 | 0,250–0,590 | −0,164…0,230                             |
| M       | prepared | 0,279–0,429 | 0,397–0,541 | 0,327–0,485 | 0,050…0,183                              |
| M       | auto     | 0,279–0,429 | 0,338–0,489 | 0,323–0,471 | 0,008…0,120                              |
| Eng     | auto     | 0,000–0,457 | 0,000–0,400 | 0,000–0,400 | −0,220…0,048                             |
| Rent    | prepared | 0,091–0,552 | 0,118–0,714 | 0,190–0,645 | −0,109…0,295                             |
| Rent    | auto     | 0,091–0,552 | 0,105–0,571 | 0,100–0,609 | −0,069…0,107                             |

## ablation

| SBERT + AOC hybrid variant                | τ\*, M-prepared | F1, M-prepared | τ\*, M-auto | F1, M-auto  |
| ----------------------------------------- | --------------- | -------------- | ----------- | ----------- |
| Base configuration                        | 0,45            | 0,471          | 0,40        | 0,415       |
| Component attenuation disabled            | 0,50            | 0,380          | 0,45        | 0,321       |
| Cross action–condition term disabled      | 0,50            | 0,450          | 0,45        | 0,391       |
| Field weights varied by 0,10              | 0,45            | 0,441–0,457    | 0,40        | 0,388–0,407 |
| Coefficients 0,85 and 0,15 varied by 0,10 | 0,45            | 0,452–0,474    | 0,40        | 0,406–0,416 |
| Object threshold 0,38                     | 0,45            | 0,426          | 0,40        | 0,370       |
| Object threshold 0,58                     | 0,45            | 0,476          | 0,40        | 0,435       |

## impact

| Dataset | Mode     | Scenario     | Requirement | Method             | Candidates | TP  | FP  | FN  | IDA, % | SSR, % |
| ------- | -------- | ------------ | ----------- | ------------------ | ---------- | --- | --- | --- | ------ | ------ |
| M       | prepared | addition     | REQ-NEW-01  | TF-IDF             | 0          | 0   | 0   | 5   | 0,0    | 100,0  |
| M       | prepared | addition     | REQ-NEW-01  | SBERT              | 20         | 2   | 18  | 3   | 40,0   | 66,7   |
| M       | prepared | addition     | REQ-NEW-01  | AOC                | 46         | 5   | 41  | 0   | 100,0  | 23,3   |
| M       | prepared | addition     | REQ-NEW-01  | Hybrid SBERT + AOC | 31         | 5   | 26  | 0   | 100,0  | 48,3   |
| M       | auto     | addition     | REQ-NEW-01  | TF-IDF             | 0          | 0   | 0   | 5   | 0,0    | 100,0  |
| M       | auto     | addition     | REQ-NEW-01  | SBERT              | 20         | 2   | 18  | 3   | 40,0   | 66,7   |
| M       | auto     | addition     | REQ-NEW-01  | AOC                | 17         | 2   | 15  | 3   | 40,0   | 71,7   |
| M       | auto     | addition     | REQ-NEW-01  | Hybrid SBERT + AOC | 16         | 2   | 14  | 3   | 40,0   | 73,3   |
| Eng     | auto     | addition     | NEW-ENG-01  | TF-IDF             | 0          | 0   | 0   | 3   | 0,0    | 100,0  |
| Eng     | auto     | addition     | NEW-ENG-01  | SBERT              | 2          | 1   | 1   | 2   | 33,3   | 96,0   |
| Eng     | auto     | addition     | NEW-ENG-01  | AOC                | 12         | 0   | 12  | 3   | 0,0    | 76,0   |
| Eng     | auto     | addition     | NEW-ENG-01  | Hybrid SBERT + AOC | 3          | 1   | 2   | 2   | 33,3   | 94,0   |
| M       | prepared | modification | REQ-S-13    | TF-IDF             | 0          | 0   | 0   | 8   | 0,0    | 100,0  |
| M       | prepared | modification | REQ-S-13    | SBERT              | 15         | 2   | 13  | 6   | 25,0   | 74,6   |
| M       | prepared | modification | REQ-S-13    | AOC                | 50         | 8   | 42  | 0   | 100,0  | 15,3   |
| M       | prepared | modification | REQ-S-13    | Hybrid SBERT + AOC | 29         | 4   | 25  | 4   | 50,0   | 50,8   |

## impact_ablation

| Impact scoring variant     | M-prepared, addition | M-prepared, modification | M-auto, addition | Eng-auto, addition |
| -------------------------- | -------------------- | ------------------------ | ---------------- | ------------------ |
| Formula (2.10)             | 5 of 5, 31           | 4 of 8, 29               | 2 of 5, 16       | 1 of 3, 3          |
| Component gate disabled    | 4 of 5, 29           | 4 of 8, 22               | 2 of 5, 21       | 1 of 3, 2          |
| Attenuation as in (2.4)    | 3 of 5, 14           | 3 of 8, 17               | 2 of 5, 10       | 1 of 3, 1          |
| GuardLink scoring disabled | 3 of 5, 14           | 2 of 8, 18               | 2 of 5, 12       | 1 of 3, 3          |
| Gate threshold 0,32        | 5 of 5, 33           | 4 of 8, 29               | 3 of 5, 30       | 1 of 3, 3          |
| Gate threshold 0,52        | 5 of 5, 13           | 4 of 8, 24               | 2 of 5, 10       | 1 of 3, 2          |

## timings

| Number of requirements N | Pairs | TF-IDF, s     | SBERT, s      | Hybrid SBERT + AOC, s | Longest hybrid run, s |
| ------------------------ | ----- | ------------- | ------------- | --------------------- | --------------------- |
| 20                       | 190   | 0,006 ± 0,001 | 0,131 ± 0,034 | 0,266 ± 0,008         | 0,277                 |
| 60                       | 1770  | 0,014 ± 0,001 | 0,369 ± 0,012 | 0,819 ± 0,022         | 0,832                 |
| 100                      | 4950  | 0,023 ± 0,003 | 0,651 ± 0,064 | 1,306 ± 0,044         | 1,383                 |
| 150                      | 11175 | 0,030 ± 0,003 | 0,913 ± 0,035 | 1,865 ± 0,022         | 1,896                 |
| 200                      | 19900 | 0,041 ± 0,004 | 1,309 ± 0,105 | 2,403 ± 0,100         | 2,529                 |
| 300                      | 44850 | 0,061 ± 0,003 | 1,852 ± 0,042 | 3,587 ± 0,118         | 3,785                 |
