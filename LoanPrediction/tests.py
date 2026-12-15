import tempfile
from pathlib import Path
from unittest.mock import patch

import joblib
import pandas as pd
from django.test import SimpleTestCase

from . import views


class TrainModelTests(SimpleTestCase):
    @patch("LoanPrediction.views.load_previous_results")
    def test_analysis_shows_saved_tuning_details(self, load_results):
        load_results.return_value = {
            "accuracy": 0.8,
            "recall": 0.75,
            "f1_score": 0.77,
            "best_cv_f1": 0.82,
            "best_params": {"n_estimators": 200, "max_depth": None},
        }

        response = self.client.get("/analysis/")

        self.assertContains(response, "82.00%")
        self.assertContains(response, "n_estimators: 200")
        self.assertContains(response, "max_depth: None")

    def test_tunes_trains_and_saves_predictor_artifacts(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            csv_path = temp_path / "loans.csv"
            records = []
            for index in range(60):
                approved = index % 2 == 0
                records.append({
                    "loan_id": index,
                    "no_of_dependents": index % 4,
                    "education": " Graduate" if index % 2 == 0 else " Not Graduate",
                    "self_employed": " Yes" if index % 3 == 0 else " No",
                    "income_annum": 1000000 + index * 1000,
                    "loan_amount": 500000 + index * 500,
                    "loan_term": 10 + index % 5,
                    "cibil_score": 500 + index * 3,
                    "residential_assets_value": 100000 + index * 100,
                    "commercial_assets_value": 200000 + index * 200,
                    "luxury_assets_value": 300000 + index * 300,
                    "bank_asset_value": 400000 + index * 400,
                    "loan_status": " Approved" if approved else " Rejected",
                })
            pd.DataFrame(records).to_csv(csv_path, index=False)
            model_path = temp_path / "model.pkl"
            scaler_path = temp_path / "scaler.pkl"

            with (
                patch.object(views, "OPTUNA_TRIALS", 1),
                patch.object(views, "MODEL_PATH", str(model_path)),
                patch.object(views, "SCALER_PATH", str(scaler_path)),
            ):
                results = views.train_model(str(csv_path))

            self.assertIn("best_cv_f1", results)
            self.assertGreaterEqual(results["best_cv_f1"], 0)
            self.assertLessEqual(results["best_cv_f1"], 1)
            self.assertIn("n_estimators", results["best_params"])

            model = joblib.load(model_path)
            scaler = joblib.load(scaler_path)
            features, _ = views.preprocess_data(str(csv_path))
            predictions = model.predict_proba(scaler.transform(features.iloc[:2]))
            self.assertEqual(predictions.shape, (2, 2))
