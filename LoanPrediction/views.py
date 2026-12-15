from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import CSVUploadForm
import os
import joblib
import pandas as pd
import numpy as np
from django.conf import settings
from django.core.files.storage import FileSystemStorage

from sklearn.model_selection import train_test_split
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.pipeline import Pipeline
import optuna

# Define file paths
RESULTS_FILE = os.path.join(settings.MEDIA_ROOT, "last_model_results.pkl")
LAST_UPLOADED_FILE = os.path.join(settings.MEDIA_ROOT, "last_uploaded_file.pkl")
SCALER_PATH = os.path.join(settings.MEDIA_ROOT, "scaler.pkl")
MODEL_PATH = os.path.join(settings.MEDIA_ROOT, "optimized_loan_model.pkl")
OPTUNA_TRIALS = 30

# Load previous model
if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)
else:
    model = None

def home(request):
    return render(request, 'website/index.html')

def aboutus(request):
    return render(request, 'website/aboutus.html')

def analysis(request):
    previous_results = load_previous_results() or {}

    accuracy = previous_results.get("accuracy")
    recall = previous_results.get("recall")
    f1_score_val = previous_results.get("f1_score")
    best_cv_f1 = previous_results.get("best_cv_f1")
    best_params = previous_results.get("best_params")

    context = {
        'accuracy': accuracy * 100 if accuracy is not None else None,
        'recall': recall * 100 if recall is not None else None,
        'f1_score': f1_score_val * 100 if f1_score_val is not None else None,
        'best_cv_f1': best_cv_f1 * 100 if best_cv_f1 is not None else None,
        'has_tuning_result': best_cv_f1 is not None,
        'best_params': best_params,
        'last_accuracy': accuracy * 100 if accuracy is not None else None,
        'last_recall': recall * 100 if recall is not None else None,
        'last_f1_score': f1_score_val * 100 if f1_score_val is not None else None,
        'form': CSVUploadForm(),
    }

    return render(request, 'website/analysis.html', context)

def load_previous_results():
    """ Load previous model results if available """
    if os.path.exists(RESULTS_FILE):
        return joblib.load(RESULTS_FILE)
    return {"accuracy": None, "recall": None, "specificity": None}

def save_results(results):
    """ Save model results """
    joblib.dump(results, RESULTS_FILE)

def upload_csv(request):
    """ Handle file upload and model training """
    if request.method == "POST":
        form = CSVUploadForm(request.POST, request.FILES)

        if form.is_valid():
            csv_file = request.FILES.get("file")

            if csv_file:
                fs = FileSystemStorage(location=settings.MEDIA_ROOT)
                file_name = fs.save(csv_file.name, csv_file)
                file_path = fs.path(file_name)

                joblib.dump(file_path, LAST_UPLOADED_FILE)

                save_results(train_model(file_path))

                messages.success(request, "✅ Model tuned and trained successfully!")

            else:
                if os.path.exists(LAST_UPLOADED_FILE):
                    file_path = joblib.load(LAST_UPLOADED_FILE)
                    save_results(train_model(file_path))

                    messages.info(request, "📌 Re-tuned the model using the previously uploaded file.")
                else:
                    messages.error(request, "❌ No previous file found. Please upload a dataset first.")
        else:
            messages.error(request, "❌ Invalid file format. Please upload a CSV file.")

    return redirect('analysis')

def preprocess_data(file_path):
    """Load and preprocess the dataset"""
    df = pd.read_csv(file_path)
    df.dropna(inplace=True)
    df.columns = df.columns.str.replace(' ', '')

    if 'loan_id' in df.columns:
        df = df.drop(['loan_id'], axis=1)

    df = pd.get_dummies(df)

    df.rename(columns={
        'education_ Graduate': 'education',
        'self_employed_ Yes': 'self_employed',
        'loan_status_ Approved': 'loan_status'
    }, inplace=True)

    df = df.drop(['education_ Not Graduate', 'self_employed_ No', 'loan_status_ Rejected'], axis=1)

    y = df['loan_status']
    X = df.drop(['loan_status'], axis=1)
    return X, y

def train_model(file_path):
    """Tune a Random Forest with Optuna, then evaluate it on a held-out test split."""
    X, y = preprocess_data(file_path)

    class_counts = y.value_counts()
    if len(class_counts) != 2:
        raise ValueError("The dataset must contain both loan approval classes.")
    if class_counts.min() < 2:
        raise ValueError("Each loan approval class must have at least two rows.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    train_class_counts = y_train.value_counts()
    if train_class_counts.min() < 2:
        raise ValueError("Each class needs at least two training rows for cross-validation.")

    cv = StratifiedKFold(
        n_splits=min(5, int(train_class_counts.min())),
        shuffle=True,
        random_state=42,
    )

    def objective(trial):
        parameters = {
            "n_estimators": trial.suggest_int("n_estimators", 100, 400, step=50),
            "max_depth": trial.suggest_categorical("max_depth", [None, 5, 10, 15, 20, 30]),
            "min_samples_split": trial.suggest_int("min_samples_split", 2, 20),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 1, 10),
            "max_features": trial.suggest_float("max_features", 0.3, 1.0),
            "class_weight": trial.suggest_categorical(
                "class_weight", [None, "balanced", "balanced_subsample"]
            ),
        }
        estimator = Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", RandomForestClassifier(random_state=42, **parameters)),
        ])
        scores = cross_val_score(
            estimator,
            X_train,
            y_train,
            scoring="f1",
            cv=cv,
            n_jobs=-1,
            error_score="raise",
        )
        return float(np.mean(scores))

    study = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=42),
    )
    study.optimize(objective, n_trials=OPTUNA_TRIALS)

    best_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", RandomForestClassifier(random_state=42, **study.best_params)),
    ])
    best_pipeline.fit(X_train, y_train)

    X_test_scaled = best_pipeline.named_steps["scaler"].transform(X_test)
    model = best_pipeline.named_steps["classifier"]
    y_pred = model.predict(X_test_scaled)

    acc = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, zero_division=1)
    recall = recall_score(y_test, y_pred, zero_division=1)
    f1 = f1_score(y_test, y_pred, zero_division=1)

    joblib.dump(model, MODEL_PATH)
    joblib.dump(best_pipeline.named_steps["scaler"], SCALER_PATH)

    return {
        "accuracy": acc,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "best_cv_f1": study.best_value,
        "best_params": study.best_params,
    }

def predict(request):
    """ Handle user input and predict loan eligibility """
    if request.method == "POST":
        if not os.path.exists(MODEL_PATH) or not os.path.exists(SCALER_PATH):
            return render(request, 'website/predict.html', {
                'error': "🚨 No trained model found! Please upload a dataset and analyze it first.",
                'hide_form': True
            })

        model = joblib.load(MODEL_PATH)
        scaler = joblib.load(SCALER_PATH)

        try:
            user_data = pd.DataFrame([[ 
                float(request.POST['no_of_dependents']),
                float(request.POST['income_annum']),
                float(request.POST['loan_amount']),
                float(request.POST['loan_term']),
                float(request.POST['cibil_score']),
                float(request.POST['residential_assets_value']),
                float(request.POST['commercial_assets_value']),
                float(request.POST['luxury_assets_value']),
                float(request.POST['bank_asset_value']),
                1 if request.POST['education'] == 'Graduate' else 0,
                1 if request.POST['self_employed'] == 'Yes' else 0
            ]], columns=[
                'no_of_dependents', 'income_annum', 'loan_amount', 'loan_term',
                'cibil_score', 'residential_assets_value', 'commercial_assets_value',
                'luxury_assets_value', 'bank_asset_value', 'education', 'self_employed'
            ])

            user_data_scaled = scaler.transform(user_data)
            prediction_prob = model.predict_proba(user_data_scaled)[0][1] * 100

            approval_message = f"There is a {prediction_prob:.2f}% chance of getting approved."

            return render(request, 'website/predict.html', {
                'approval_message': approval_message,
                'prediction_prob': prediction_prob
            })

        except Exception as e:
            messages.error(request, f"❌ Error in prediction: {str(e)}")
            return render(request, 'website/predict.html', {'error': str(e)})

    return render(request, 'website/predict.html')
