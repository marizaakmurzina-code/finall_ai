# Lecture notes re-check after the token-limit fix `summary-recheck_20261218_1250`

- Notes by `openai/gpt-oss-120b` with max_tokens 2500 (was 900); code checks only (the checker's daily quota was used up)

| Lecture | LLM calls | Points | Cite an existing page | Numbers on the cited page | Points cut off |
|---|---|---|---|---|---|
| lecture02_linear_models.pdf | 1 | 6 | 6/6 | 6/6 | 0 |
|  ↳ | | | p. 1 | Linear regression models the target as a weighted sum of the features plus a bias term (ŷ = w1·x1 + … + wn·xn + b) and chooses the weights by minimising the mean squared error (MSE); for small data the optimal weights are given by the normal equation w = (XᵀX)⁻¹ Xᵀy, while R² measures the proportion of variance explained (R² = 1 perfect fit, 0 no better than predicting the mean). | |
|  ↳ | | | p. 2 | Gradient descent iteratively updates the weights opposite to the gradient of the loss; the step size is set by the learning rate, which must be balanced (too large → oscillation/divergence, too small → slow convergence). | |
|  ↳ | | | p. 2 | Stochastic gradient descent (SGD) estimates the gradient on a single example or mini‑batch, making each step cheaper for large datasets; in Lab 2 linear regression was trained with a learning rate of 0.01 for 500 iterations, reducing MSE from 41.7 to 3.2, with the loss curve flattening after about 350 iterations. | |
|  ↳ | | | p. 2 | Features were standardised before applying gradient descent, because standardisation speeds up convergence when features are on a similar scale. | |
|  ↳ | | | p. 3 | Logistic regression is a linear model for binary classification that passes the linear combination of features through the sigmoid σ(z)=1/(1+e⁻ᶻ), yielding a probability; a prediction is assigned to the positive class when the probability ≥ 0.5 (default decision threshold). | |
|  ↳ | | | p. 3 | The model is trained by minimising binary cross‑entropy (log loss); in Lab 3 the Student Pass Predictor used logistic regression on 1,200 anonymised student records with three features (attendance rate, hours of self‑study per week, midterm score), achieving 84% accuracy on the test set, and attendance rate had the largest positive coefficient. | |
| lecture03_model_evaluation.pdf | 1 | 6 | 6/6 | 6/6 | 0 |
|  ↳ | | | p. 1 | Underfitting = model too simple → high training & test error; Overfitting = model memorises noise → low training error, high test error; described by bias‑variance: high bias → underfitting, high variance → overfitting. | |
|  ↳ | | | p. 1 | Regularisation combats overfitting: L2 (ridge) adds sum of squared weights to loss and shrinks all weights smoothly; L1 (lasso) adds sum of absolute weights, can set some weights exactly to zero → feature selection. | |
|  ↳ | | | p. 2 | Classification metrics: confusion matrix (TP, FP, TN, FN); Precision = TP/(TP+FP); Recall = TP/(TP+FN); F1 = 2·P·R/(P+R). Example: TP = 40, FP = 10, FN = 20 → Precision = 0.80, Recall = 0.67, F1 ≈ 0.73. In medical screening recall is prioritized. | |
|  ↳ | | | p. 2 | Accuracy (share of correct predictions) is misleading on imbalanced data; therefore precision, recall and F1 are preferred. | |
|  ↳ | | | p. 3 | k‑fold cross‑validation splits training data into k folds, trains k times, averages scores; default in this course is k = 5 (5‑fold CV). For classification use stratified k‑fold to keep class proportions in each fold. | |
|  ↳ | | | p. 3 | Always compare to a simple baseline: majority‑class classifier (predicts most frequent class). On the Student Pass Predictor data the baseline scores 68 %; logistic regression reaches 84 %, an improvement of 16 percentage points. | |
