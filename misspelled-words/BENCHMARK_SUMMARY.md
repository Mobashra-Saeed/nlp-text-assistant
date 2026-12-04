# Benchmark Summary

| Dataset | Total words | Typo cases | Typo correction Top-1 | Typo correction Top-5 | Identity false-positive rate | Execution time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `real_benchmark_500.csv` | 500 | 500 | 31.2% | 48.8% | 0.0000* | 58.452 seconds |

* This dataset contains no identity rows, so the identity false-positive rate is not measurable. The evaluator reports `0` when the identity case count is zero.
