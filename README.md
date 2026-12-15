# 💰 Loan Prediction System (Django + Machine Learning)

A web application built using **Django** and **Random Forest Classifier** to predict whether a loan should be approved.  
This project supports dataset upload, model training, analysis, and prediction.

---

## 🚀 Features

- 📂 Upload CSV dataset  
- 🤖 Tune and train a Random Forest with Optuna
- 📈 Display held-out test metrics and tuning results
- 🔮 Predict loan approval  
- 💾 Save/load trained model  
- 🎨 Clean UI using HTML & Bootstrap  

---

## 📁 Project Structure

```plaintext
Project Root/
│
├── manage.py
├── requirements.txt
├── db.sqlite3
├── loan_approval_dataset.csv
├── .gitignore
│
├── LoanPrediction/              # Main Django App
│   ├── settings.py
│   ├── urls.py
│   ├── views.py
│   ├── forms.py
│   ├── asgi.py
│   └── wsgi.py
│
├── media/                       # ML model files & uploaded data
│   ├── last_model_results.pkl
│   ├── last_uploaded_file.pkl
│   ├── loan_approval_dataset.csv
│   ├── optimized_loan_model.pkl
│   └── scaler.pkl
│
├── static/
│   └── styles.css
│
└── template/
    └── website/
        ├── index.html
        ├── upload.html
        ├── analysis.html
        ├── predict.html
        ├── result.html
        ├── aboutus.html
        └── layout.html
```

---

# 🛠️ Setup Instructions

## 1️⃣ Clone the Repository

```bash
git clone https://github.com/dafalsanika30/LoanPrediction.git
cd LoanPrediction
```

---

## 2️⃣ Create Virtual Environment

### Windows
```bash
python -m venv env
env\Scripts\activate
```

### Linux / Mac
```bash
python3 -m venv env
source env/bin/activate
```

---

## 3️⃣ Install Dependencies

### Windows:
```bash
pip install -r requirements.txt
```

### Linux:
```bash
pip3 install -r requirements.txt
```

---

## 4️⃣ Apply Migrations

### Windows:
```bash
python manage.py makemigrations
python manage.py migrate
```

### Linux:
```bash
python3 manage.py makemigrations
python3 manage.py migrate
```

---

## 5️⃣ Start the Development Server

### Windows:
```bash
python manage.py runserver
```

### Linux:
```bash
python3 manage.py runserver
```

Open browser:
```
http://127.0.0.1:8000/
```

---

## 📊 Machine Learning Details

- **Algorithm:** Optuna-tuned RandomForestClassifier
- **Tuning objective:** Best mean F1 across stratified cross-validation
- **Tuning budget:** 30 trials per uploaded dataset
- **Final evaluation:** Held-out 20% test split, separate from tuning
- **Scaler:** StandardScaler, fitted inside each CV fold and on the training split
- **Trained Model:** optimized_loan_model.pkl  
- **Scaler File:** scaler.pkl  
- **Result Cache:** last_model_results.pkl  

The Analysis page reports test-set accuracy, recall, and F1 alongside the best
cross-validation F1 and selected Random Forest parameters. Tuning runs as part
of the existing upload workflow, so larger datasets may take longer to process.
The Docker Gunicorn timeout is set to 180 seconds to accommodate the bundled
dataset's 30-trial tuning run; substantially larger uploads may need background
training in a future change.

---

## 🔧 Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Django |
| Machine Learning | Scikit-Learn |
| Data Handling | Pandas, NumPy |
| Frontend | HTML, CSS, Bootstrap |
| Database | SQLite |

---

## 👩‍💻 Author

**Sanika Vijay Dafal**  
MCA Student – IMCC College  
Loan Prediction Mini Project  
