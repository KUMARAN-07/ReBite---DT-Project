a# AI-Based Hostel Food Prediction System

A modern full-stack platform designed to predict meal consumption in hostels (Boys/Girls) using **XGBoost** machine learning models. The system helps institutions reduce food waste and shortages by providing data-driven predictions for Veg and Non-Veg meals.

## 🚀 Features

- **Multi-Institution Support**: Approved institutions can manage multiple hostels.
- **Building-Specific AI**: Each hostel building has its own unique ML models trained on its historical data.
- **Self-Learning Loop**: Automated retraining system that adapts to recent consumption trends using recency-weighted learning.
- **SaaS Dashboard**: Modern, responsive UI with KPI cards, consumption trend charts, and intuitive management tools.
- **Role-Based Access**: Secure JWT authentication for System Admins and Institution Managers.

## 🛠️ Tech Stack

- **Backend**: FastAPI (Python), SQLAlchemy, SQLite, JWT.
- **ML Engine**: XGBoost, Scikit-learn, Pandas.
- **Frontend**: React (Vite), Tailwind CSS, Chart.js, Lucide Icons.

---

## 📂 Project Structure

```text
.
├── frontend/               # React + Vite Frontend
│   ├── src/
│   │   ├── components/     # Reusable UI Components
│   │   ├── pages/          # Dashboard, Login, Management
│   │   ├── services/       # API Integration Layer
│   │   └── App.jsx         # Routing & Auth
│   └── tailwind.config.js  # UI Design Tokens
├── models/                 # Trained .pkl models (Git ignored)
├── auth.py                 # JWT & Password Hashing
├── database.py             # SQLAlchemy Models & DB Config
├── main.py                 # FastAPI App & Endpoints
├── model.py                # ML Training Pipeline
├── predict.py              # ML Inference Engine
├── features.py             # Feature Engineering Logic
├── feedback_loop.py        # Self-Learning Logic
└── requirements.txt        # Backend Dependencies
```

---

## 🛠️ Setup Instructions

### 1. Backend Setup
1. Clone the repository.
2. Create a virtual environment: `python -m venv venv`.
3. Activate the environment: `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac/Linux).
4. Install dependencies: `pip install -r requirements.txt`.
5. Run the server: `python main.py`.
   - The API will be available at `http://localhost:8000`.
   - Swagger documentation at `http://localhost:8000/docs`.

### 2. Frontend Setup
1. Navigate to the frontend directory: `cd frontend`.
2. Install dependencies: `npm install`.
3. Start the dev server: `npm run dev -- --port 3000`.
4. Open your browser at `http://localhost:3000`.

---

## 🧪 Quick Demo (Seed Data)

1. Go to the **Login** page.
2. Click the **"Quick Seed"** button. This will automatically:
   - Create a Demo University (Approved).
   - Create a Manager (`manager_demo` / `manager123`).
   - Create a Demo Hostel (`DEMO_H1`).
   - Add 7 days of historical logs.
3. Log in with the demo credentials.
4. Go to **Hostel Management** and click **"Load Sample Data"** for the numeric ID provided to initialize the AI models.
5. Explore the **Dashboard** to see trends and generate predictions!

## 📄 License
MIT License
