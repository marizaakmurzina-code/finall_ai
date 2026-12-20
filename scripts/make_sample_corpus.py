"""Generate the sample lecture corpus used by the demo and the evaluation.

The texts below were written for this project (no copyrighted material). They mix
general machine-learning knowledge with course-specific details (grading weights,
lab numbers, hyper-parameters) that an LLM cannot know without the documents. That
is what makes the RAG vs no-RAG comparison meaningful.

Run:  python scripts/make_sample_corpus.py
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "sample_lectures"

LECTURES: dict[str, dict] = {
    "lecture01_intro_ml.pdf": {
        "title": "Lecture 1. Introduction to Machine Learning",
        "pages": [
            [
                "What is machine learning?",
                "Machine learning (ML) is a field of artificial intelligence in which a program improves its "
                "performance on a task by learning patterns from data instead of following hand-written rules. "
                "Tom Mitchell's classic definition says that a program learns from experience E with respect to a "
                "task T and a performance measure P if its performance on T, as measured by P, improves with E.",
                "There are three main types of machine learning. In supervised learning the model is trained on "
                "labelled examples, that is, inputs paired with the correct outputs. In unsupervised learning the "
                "data has no labels and the goal is to discover structure, for example grouping customers into "
                "clusters with k-means. In reinforcement learning an agent interacts with an environment and "
                "learns a policy that maximises cumulative reward.",
                "In this course we focus mostly on supervised learning, because it covers the majority of "
                "practical applications in industry, such as credit scoring, spam filtering and demand forecasting.",
            ],
            [
                "Supervised learning: features, labels and data splits",
                "A supervised dataset consists of features (the input variables, also called attributes) and a "
                "label (the target we want to predict). When the label is a continuous number, such as a house "
                "price, the task is called regression. When the label is a category, such as spam or not spam, "
                "the task is called classification.",
                "To estimate how well a model will work on new data we never evaluate it on the data it was "
                "trained on. Instead the data is split into a training set and a test set. In all labs of this "
                "course we use an 80/20 train/test split with random_state=42, so that every student gets the "
                "same split and results can be compared.",
                "When we also need to tune hyper-parameters, part of the training data is held out as a "
                "validation set. The test set must be used only once, at the very end, otherwise information "
                "about it leaks into model choices and the final score becomes too optimistic.",
            ],
            [
                "Course organisation",
                "The final grade is made up of four parts: lab assignments 30%, midterm exam 20%, final project "
                "40% and participation 10%. The final project is done in teams of two or three students and must "
                "include a working demo, a short evaluation and a written reflection.",
                "Office hours are held every Tuesday from 15:00 to 16:30 in room 412. Questions can also be posted "
                "in the course forum, where answers are usually given within 48 hours.",
                "Late policy: a lab submitted late loses 10% of its points for each day of delay, and submissions "
                "more than 3 days late are not accepted. Labs are written in Python using Jupyter notebooks, "
                "NumPy, pandas and scikit-learn.",
            ],
        ],
    },
    "lecture02_linear_models.pdf": {
        "title": "Lecture 2. Linear Models",
        "pages": [
            [
                "Linear regression",
                "Linear regression models the target as a weighted sum of the features plus a bias term: "
                "y_hat = w1*x1 + w2*x2 + ... + wn*xn + b. The weights are chosen to minimise the mean squared "
                "error (MSE), which is the average of the squared differences between predictions and true values.",
                "For small datasets the optimal weights can be computed directly with the normal equation, "
                "w = (X^T X)^(-1) X^T y. The normal equation becomes slow when the number of features is large, "
                "because inverting the matrix X^T X costs roughly cubic time in the number of features.",
                "The coefficient of determination R squared measures the share of variance in the target that "
                "the model explains. An R squared of 1 means a perfect fit, while 0 means the model is no better "
                "than always predicting the mean.",
            ],
            [
                "Gradient descent",
                "Gradient descent is an iterative optimisation algorithm. At each step it moves the weights a "
                "small amount in the direction opposite to the gradient of the loss function. The size of the "
                "step is controlled by the learning rate.",
                "If the learning rate is too large, the loss can oscillate or even diverge. If it is too small, "
                "training converges very slowly. Stochastic gradient descent (SGD) estimates the gradient on a "
                "single example or a small mini-batch, which makes each step much cheaper on large datasets.",
                "In Lab 2 we trained linear regression with gradient descent using a learning rate of 0.01 for "
                "500 iterations. The MSE on the training set decreased from 41.7 at the start to 3.2 at the end, "
                "and the curve became flat after about 350 iterations. Features were standardised first, because "
                "gradient descent converges much faster when features are on a similar scale.",
            ],
            [
                "Logistic regression",
                "Logistic regression is a linear model for binary classification. It passes the linear "
                "combination of features through the sigmoid function, sigma(z) = 1 / (1 + e^(-z)), which maps "
                "any real number to a probability between 0 and 1.",
                "A prediction is assigned to the positive class when the predicted probability is at least the "
                "decision threshold, which is 0.5 by default. The model is trained by minimising the binary "
                "cross-entropy loss (also called log loss), not the MSE.",
                "In Lab 3 the Student Pass Predictor used logistic regression on 1,200 anonymised student records "
                "with three features: attendance rate, hours of self-study per week and the midterm score. It "
                "reached 84% accuracy on the test set. Attendance rate had the largest positive coefficient.",
            ],
        ],
    },
    "lecture03_model_evaluation.pdf": {
        "title": "Lecture 3. Model Evaluation",
        "pages": [
            [
                "Overfitting and underfitting",
                "A model underfits when it is too simple to capture the pattern in the data; both training and "
                "test errors are high. A model overfits when it memorises noise in the training data; training "
                "error is low but test error is much higher.",
                "This trade-off is described by the bias-variance decomposition. High bias corresponds to "
                "underfitting, and high variance corresponds to overfitting. Adding more training data usually "
                "reduces variance but does not fix high bias.",
                "Regularisation fights overfitting by penalising large weights. L2 regularisation (ridge) adds "
                "the sum of squared weights to the loss and shrinks all weights smoothly. L1 regularisation "
                "(lasso) adds the sum of absolute weights and can set some weights exactly to zero, which also "
                "performs feature selection.",
            ],
            [
                "Classification metrics",
                "Accuracy is the share of correct predictions, but it is misleading on imbalanced data. The "
                "confusion matrix counts true positives (TP), false positives (FP), true negatives (TN) and "
                "false negatives (FN).",
                "Precision = TP / (TP + FP) is the share of predicted positives that are really positive. "
                "Recall = TP / (TP + FN) is the share of real positives that the model finds. The F1 score is "
                "the harmonic mean of precision and recall: F1 = 2 * P * R / (P + R).",
                "Worked example from the lecture: a classifier produced TP = 40, FP = 10 and FN = 20. Its "
                "precision is 40 / 50 = 0.80, its recall is 40 / 60 = 0.67, and its F1 score is about 0.73. "
                "In medical screening recall is usually more important, because missing a sick patient is "
                "worse than a false alarm.",
            ],
            [
                "Cross-validation and baselines",
                "In k-fold cross-validation the training data is split into k folds; the model is trained k "
                "times, each time validating on a different fold, and the k scores are averaged. In this course "
                "we use k = 5 (5-fold cross-validation) unless a lab says otherwise.",
                "For classification, stratified k-fold keeps the class proportions the same in every fold, which "
                "matters when one class is rare.",
                "Rule of thumb from the lecture: always compare your model against a simple baseline. For "
                "classification the baseline is the majority-class classifier, which always predicts the most "
                "frequent class. On the Student Pass Predictor data the majority-class baseline already scores "
                "68%, so the 84% of logistic regression is an improvement of 16 percentage points.",
            ],
        ],
    },
    "lecture04_neural_networks.pdf": {
        "title": "Lecture 4. Neural Networks and Embeddings",
        "pages": [
            [
                "From perceptron to neural networks",
                "The perceptron, introduced by Frank Rosenblatt in 1958, computes a weighted sum of its inputs and "
                "applies a step function. A single perceptron can only separate classes with a straight line, so "
                "it cannot learn the XOR function.",
                "A multilayer perceptron (MLP) stacks layers of neurons. Each neuron computes a weighted sum "
                "followed by a non-linear activation function. Common activations are ReLU, max(0, z), which is "
                "the default choice for hidden layers; the sigmoid, used for binary outputs; tanh, which outputs "
                "values between -1 and 1; and softmax, which turns the output layer into a probability "
                "distribution over several classes.",
                "Without non-linear activations, a stack of layers would collapse into a single linear model.",
            ],
            [
                "Training neural networks",
                "Neural networks are trained with backpropagation, which uses the chain rule to compute the "
                "gradient of the loss with respect to every weight, followed by a gradient descent update. "
                "One epoch is one full pass over the training data, and the batch size is the number of examples "
                "used for one update.",
                "The Adam optimiser adapts the learning rate for each weight and is a robust default; its usual "
                "starting learning rate is 0.001.",
                "In Lab 5 we trained an MLP on the MNIST handwritten digits dataset with two hidden layers of "
                "128 and 64 neurons, ReLU activations, the Adam optimiser and a batch size of 32. After 10 epochs "
                "it reached 97.8% accuracy on the test set.",
            ],
            [
                "Regularisation, embeddings and retrieval",
                "Dropout randomly switches off a fraction of neurons during training so that the network cannot "
                "rely on any single neuron; in Lab 5 the dropout rate was 0.3. Early stopping ends training when "
                "the validation loss has not improved for a number of epochs called the patience; we used a "
                "patience of 3 epochs.",
                "An embedding is a dense vector that represents an object such as a word or a sentence, so that "
                "similar objects have nearby vectors. Similarity between embeddings is usually measured with "
                "cosine similarity.",
                "Retrieval-augmented generation (RAG) combines a retriever with a large language model: the "
                "document collection is split into chunks, the chunks are embedded and stored in a vector "
                "database, and for each question the most similar chunks are retrieved and given to the language "
                "model as context. RAG reduces hallucinations and lets the model cite its sources.",
            ],
        ],
    },
}


LECTURES_RU: dict[str, dict] = {
    "lecture05_clustering_trees_ru.pdf": {
        "title": "Лекция 5. Кластеризация и деревья решений",
        "pages": [
            [
                "Кластеризация и алгоритм k-средних",
                "Кластеризация относится к обучению без учителя: у объектов нет меток, и алгоритм сам делит их на "
                "группы похожих объектов, которые называются кластерами. Самый известный алгоритм кластеризации "
                "называется k-средних (k-means).",
                "Алгоритм k-средних работает так. Сначала случайно выбираются k центров кластеров, их называют "
                "центроидами. Затем каждый объект относится к ближайшему центроиду, после чего каждый центроид "
                "переносится в среднее арифметическое своих объектов. Эти два шага повторяются, пока центроиды не "
                "перестанут меняться.",
                "Число кластеров k нужно задать заранее. Его подбирают методом локтя: строят график суммы "
                "квадратов расстояний от объектов до их центроидов при разных k и выбирают точку, после которой "
                "график убывает медленно. Перед кластеризацией признаки нужно стандартизировать, иначе признак с "
                "большим масштабом будет определять все расстояния.",
            ],
            [
                "Лабораторная работа 6: сегментация студентов",
                "В лабораторной работе 6 мы кластеризовали 900 анонимных анкет студентов по трём признакам: часы "
                "самостоятельной работы в неделю, посещаемость и средний балл. Метод локтя показал, что "
                "оптимальное число кластеров равно 4.",
                "Качество кластеризации оценивали коэффициентом силуэта, который принимает значения от -1 до 1; "
                "чем он выше, тем лучше разделены кластеры. При k = 4 коэффициент силуэта составил 0,62. "
                "Алгоритм запускали с параметрами n_init = 10 и random_state = 42.",
                "Самый большой кластер, 310 студентов, мы назвали «стабильные»: у них высокая посещаемость и "
                "средние баллы. Отчёт по лабораторной работе 6 нужно сдать до конца одиннадцатой недели семестра.",
            ],
            [
                "Деревья решений и случайный лес",
                "Дерево решений последовательно делит данные по значению одного признака. Для выбора лучшего "
                "разбиения в задачах классификации используют критерий Джини или энтропию: чем меньше "
                "неоднородность классов в получившихся узлах, тем лучше разбиение.",
                "Глубокое дерево легко переобучается, потому что запоминает обучающую выборку. Чтобы этого "
                "избежать, ограничивают максимальную глубину дерева или минимальное число объектов в листе. "
                "В курсе мы используем максимальную глубину 5.",
                "Случайный лес объединяет много деревьев, каждое из которых обучено на случайной подвыборке "
                "объектов и признаков, а итоговый ответ получают голосованием деревьев. В лабораторной работе 7 "
                "случайный лес из 200 деревьев достиг точности 89% на данных Student Pass Predictor, тогда как "
                "одно дерево решений дало 81%.",
            ],
        ],
    },
}


# Kazakh lecture (added 18 Dec) to measure Kazakh materials and Kazakh questions. Written by the team with
# the help of the agent; a Kazakh speaker should proof-read it before it is reused elsewhere.
LECTURES_KK: dict[str, dict] = {
    "lecture06_time_series_kk.pdf": {
        "title": "6-дәріс. Уақыттық қатарлар және болжау",
        "pages": [
            [
                "Уақыттық қатар дегеніміз не",
                "Уақыттық қатар – уақыт бойынша реттелген бақылаулар тізбегі, мысалы, күнделікті ауа температурасы "
                "немесе дүкеннің апталық сатылымы. Уақыттық қатарда әдетте үш құрамдас бөлік болады: тренд "
                "(ұзақ мерзімді өсу немесе төмендеу), маусымдылық (белгілі бір кезеңде қайталанатын өзгерістер) "
                "және кездейсоқ шу.",
                "Уақыттық қатарды оқыту және тест жиындарына кездейсоқ бөлуге болмайды, өйткені онда модель "
                "оқыту кезінде болашақ мәндерді көріп қояды да, сапа бағасы тым жоғары болып шығады. Сондықтан "
                "деректер уақыт бойынша бөлінеді: ең соңғы бақылаулар тест жиынына қалдырылады.",
                "Қарапайым бастапқы модель ретінде аңғал болжам қолданылады: ертеңгі мән бүгінгі мәнге тең деп "
                "есептеледі. Кез келген күрделі модель осы аңғал болжамнан жақсы нәтиже көрсетуі керек, әйтпесе "
                "оны қолданудың мағынасы жоқ.",
            ],
            [
                "8-зертханалық жұмыс: жатақхананың электр энергиясын тұтынуы",
                "8-зертханалық жұмыста біз университет жатақханасының 730 күндік электр энергиясын тұтыну "
                "деректерін пайдаландық. Соңғы 60 күн тест жиынына қалдырылды, қалған күндер оқытуға берілді.",
                "Модельге алдыңғы 7 күннің мәндері берілді, яғни терезе ұзындығы 7 болды. Болжау сапасын "
                "орташа абсолюттік қатемен (MAE) бағаладық. Аңғал болжамның MAE мәні 18,5 кВт·сағ болды, ал "
                "градиенттік бустинг моделі MAE мәнін 11,2 кВт·сағ-қа дейін төмендетті.",
                "Ең көп тұтыну қаңтар айында, ал ең аз тұтыну шілде айында байқалды. 8-зертханалық жұмыстың "
                "есебін семестрдің он үшінші аптасының соңына дейін тапсыру керек.",
            ],
        ],
    },
}

OUT_DIR_RU = OUT_DIR.parent / "sample_lectures_ru"
OUT_DIR_KK = OUT_DIR.parent / "sample_lectures_kk"
FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",  # Linux
    "/Library/Fonts/Arial Unicode.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",  # macOS
    "C:/Windows/Fonts/arial.ttf",  # Windows
]


def cyrillic_font() -> str:
    """Register a TrueType font that has Cyrillic glyphs (the built-in PDF fonts do not)."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    for path in FONT_PATHS:
        if Path(path).exists():
            pdfmetrics.registerFont(TTFont("Cyr", path))
            return "Cyr"
    raise SystemExit("No Cyrillic TrueType font found; add its path to FONT_PATHS")


def build_pdf(path: Path, title: str, pages: list[list[str]], font: str | None = None) -> None:
    styles = getSampleStyleSheet()
    if font:
        for name in ("Title", "Heading2", "BodyText"):
            styles[name].fontName = font
    story = []
    for i, page in enumerate(pages):
        if i == 0:
            story.append(Paragraph(title, styles["Title"]))
        heading, *paragraphs = page
        story.append(Paragraph(heading, styles["Heading2"]))
        for p in paragraphs:
            story.append(Paragraph(p, styles["BodyText"]))
            story.append(Spacer(1, 8))
        if i < len(pages) - 1:
            story.append(PageBreak())
    SimpleDocTemplate(str(path), pagesize=A4, title=title, author="AI Study Assistant team").build(story)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, lec in LECTURES.items():
        build_pdf(OUT_DIR / name, lec["title"], lec["pages"])
        print("wrote", OUT_DIR / name)
    OUT_DIR_RU.mkdir(parents=True, exist_ok=True)
    font = cyrillic_font()
    for name, lec in LECTURES_RU.items():
        build_pdf(OUT_DIR_RU / name, lec["title"], lec["pages"], font=font)
        print("wrote", OUT_DIR_RU / name)
    OUT_DIR_KK.mkdir(parents=True, exist_ok=True)
    for name, lec in LECTURES_KK.items():
        build_pdf(OUT_DIR_KK / name, lec["title"], lec["pages"], font=font)
        print("wrote", OUT_DIR_KK / name)


if __name__ == "__main__":
    main()
