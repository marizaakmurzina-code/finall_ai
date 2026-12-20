# Evaluation run `retrieval_onnx_ru-crosslingual-5lectures_20261215_1209`

- Questions: 10 (6 course-specific, 4 general) from `questions_ru_crosslingual.jsonl`
- Embeddings: `onnx`, chunk size 800, overlap 150, top-k 4
- LLM: not used (retrieval-only run)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 0.0% | 0.0% | 0.0% |
| hit@4 | 10.0% | 0.0% | 25.0% |
| MRR | 0.025 | | |

## Retrieval misses

- Q203: Какое разбиение на обучающую и тестовую выборки и какой random_state используются в лабораторных этого курса? (gold lecture01_intro_ml.pdf p.2, top-1 was lecture05_clustering_trees_ru.pdf, p. 1)
- Q204: Сколько процентов итоговой оценки составляет финальный проект? (gold lecture01_intro_ml.pdf p.3, top-1 was lecture05_clustering_trees_ru.pdf, p. 1)
- Q205: Когда и где проходят консультации (office hours)? (gold lecture01_intro_ml.pdf p.3, top-1 was lecture05_clustering_trees_ru.pdf, p. 1)
- Q211: Что произойдёт, если скорость обучения в градиентном спуске слишком большая? (gold lecture02_linear_models.pdf p.2, top-1 was lecture05_clustering_trees_ru.pdf, p. 3)
- Q212: Какая скорость обучения и сколько итераций использовались в лабораторной работе 2? (gold lecture02_linear_models.pdf p.2, top-1 was lecture05_clustering_trees_ru.pdf, p. 2)
- Q216: Какой точности достиг Student Pass Predictor и сколько записей в данных? (gold lecture02_linear_models.pdf p.3, top-1 was lecture05_clustering_trees_ru.pdf, p. 3)
- Q219: Какой вид регуляризации может обнулять веса? (gold lecture03_model_evaluation.pdf p.1, top-1 was lecture05_clustering_trees_ru.pdf, p. 1)
- Q226: Какая функция активации используется по умолчанию в скрытых слоях? (gold lecture04_neural_networks.pdf p.1, top-1 was lecture05_clustering_trees_ru.pdf, p. 1)
- Q229: Какой dropout и какое терпение ранней остановки были в лабораторной работе 5? (gold lecture04_neural_networks.pdf p.3, top-1 was lecture05_clustering_trees_ru.pdf, p. 2)
