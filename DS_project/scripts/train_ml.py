import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for server environments
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix, precision_recall_fscore_support
import joblib

def main():
    print("=== Phase 1: Machine Learning Classifier Training ===")
    
    # 1. Paths Setup
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    data_path = os.path.join(base_dir, 'data', 'train_contracts.csv')
    model_dir = os.path.join(base_dir, 'app', 'services', 'models')
    img_dir = os.path.join(base_dir, 'docs', 'architecture')
    
    os.makedirs(model_dir, exist_ok=True)
    os.makedirs(img_dir, exist_ok=True)
    
    # 2. Load Dataset
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Dataset not found at {data_path}")
        
    df = pd.read_csv(data_path)
    print(f"Loaded dataset containing {len(df)} samples.")
    print("Class distribution:\n", df['label'].value_counts())
    
    X = df['text']
    y = df['label']
    
    # 3. Text Preprocessing & Feature Engineering
    # Using TF-IDF Vectorizer (Unigrams & Bigrams, removing English stopwords)
    vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2), min_df=1)
    X_vectorized = vectorizer.fit_transform(X)
    
    # 4. Train-Test Split
    X_train, X_test, y_train, y_test = train_test_split(
        X_vectorized, y, test_size=0.25, random_state=42, stratify=y
    )
    
    print(f"Train size: {X_train.shape[0]}, Test size: {X_test.shape[0]}")
    
    # 5. Train Random Forest Classifier
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(X_train, y_train)
    
    # 6. Evaluation
    y_pred = clf.predict(X_test)
    
    accuracy = accuracy_score(y_test, y_pred)
    precision, recall, f1, _ = precision_recall_fscore_support(y_test, y_pred, average='weighted', zero_division=0)
    
    print("\n--- Model Evaluation ---")
    print(f"Accuracy:  {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1-Score:  {f1:.4f}")
    
    print("\nClassification Report:\n", classification_report(y_test, y_pred, zero_division=0))
    
    # 7. Confusion Matrix Plot
    classes = sorted(list(y.unique()))
    cm = confusion_matrix(y_test, y_pred, labels=classes)
    
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=classes, yticklabels=classes)
    plt.title('Confusion Matrix - Legal Document Classifier')
    plt.xlabel('Predicted Label')
    plt.ylabel('True Label')
    plt.tight_layout()
    cm_plot_path = os.path.join(img_dir, 'confusion_matrix.png')
    plt.savefig(cm_plot_path)
    plt.close()
    print(f"Confusion Matrix saved to {cm_plot_path}")
    
    # 8. Feature Importance Plot
    importances = clf.feature_importances_
    feature_names = vectorizer.get_feature_names_out()
    indices = np.argsort(importances)[::-1][:15] # Top 15 features
    
    plt.figure(figsize=(10, 6))
    sns.barplot(x=importances[indices], y=[feature_names[i] for i in indices], palette='viridis', hue=[feature_names[i] for i in indices], legend=False)
    plt.title('Top 15 Feature Importances (TF-IDF Tokens)')
    plt.xlabel('Relative Importance')
    plt.ylabel('Token')
    plt.tight_layout()
    fi_plot_path = os.path.join(img_dir, 'feature_importance.png')
    plt.savefig(fi_plot_path)
    plt.close()
    print(f"Feature Importance saved to {fi_plot_path}")
    
    # 9. Save Model and Vectorizer
    model_path = os.path.join(model_dir, 'ml_model.joblib')
    vec_path = os.path.join(model_dir, 'vectorizer.joblib')
    
    joblib.dump(clf, model_path)
    joblib.dump(vectorizer, vec_path)
    
    print(f"Model and Vectorizer serialized to:\n- {model_path}\n- {vec_path}")
    print("=== Phase 1 Completed Successfully ===\n")

if __name__ == '__main__':
    main()
