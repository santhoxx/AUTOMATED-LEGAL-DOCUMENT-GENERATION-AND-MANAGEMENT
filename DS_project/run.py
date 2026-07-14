import os
from app import create_app

app = create_app()

if __name__ == '__main__':
    # Print Diagnostics on Startup
    base_dir = os.path.abspath(os.path.dirname(__file__))
    ml_model = os.path.join(base_dir, 'app', 'services', 'models', 'ml_model.joblib')
    dl_model = os.path.join(base_dir, 'app', 'services', 'models', 'dl_model_numpy.joblib')
    
    print("\n" + "="*50)
    print("      Antigravity Legal AI Server Diagnostics")
    print("="*50)
    print(f"ML Classifier Binary:  {'[OK] Found' if os.path.exists(ml_model) else '[WARNING] Missing - Run python scripts/train_ml.py'}")
    print(f"DL Classifier Binary:  {'[OK] Found' if os.path.exists(dl_model) else '[WARNING] Missing - Run python scripts/train_dl.py'}")
    print(f"SQLite DB File Path:   {app.config['SQLALCHEMY_DATABASE_URI']}")
    print(f"Flask uploads path:    {app.config['UPLOAD_FOLDER']}")
    print("="*50 + "\n")
    
    # Run server locally on Port 5000
    app.run(host='0.0.0.0', port=5000, debug=True)
