import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier # Chosen for its balance of interpretability, performance, and robustness
from sklearn.metrics import accuracy_score, classification_report
import shap
import joblib
from typing import Dict, Any, List
from loguru import logger

class BugPredictor:
    """
    A machine learning model to predict the probability of code being bug-prone
    and explain the predictions using SHAP.
    """

    def __init__(self, model_path: str = "bug_predictor_model.joblib", explainer_path: str = "shap_explainer.joblib") -> None:
        self.model = None
        self.explainer = None
        self.feature_names: List[str] = []
        self.model_path = model_path
        self.explainer_path = explainer_path
        self._load_model_and_explainer()

    def _load_model_and_explainer(self) -> None:
        """
        Loads the pre-trained model and SHAP explainer, or trains them if they don't exist.
        """
        try:
            self.model = joblib.load(self.model_path)
            self.explainer = joblib.load(self.explainer_path)
            logger.info("Loaded existing ML model and SHAP explainer.")
        except FileNotFoundError:
            logger.warning("Model or explainer not found. Training a new one...")
            self.train_model() # Train if not found

    def _generate_dummy_data(self, num_samples: int = 1000) -> pd.DataFrame:
        """
        Generates dummy data for training the ML model.
        In a real scenario, this would come from historical code analysis data.
        Features:
        - lines_of_code: Total lines in a function/module
        - cyclomatic_complexity: Cyclomatic complexity score
        - function_length: Number of statements in a function
        - num_loops: Number of loops (for/while)
        - num_conditionals: Number of conditionals (if/elif/else)
        Target:
        - is_buggy: 1 if bug-prone, 0 otherwise
        """
        logger.info(f"Generating {num_samples} dummy data samples for ML model training.")
        np.random.seed(42)
        data = {
            "lines_of_code": np.random.randint(5, 200, num_samples),
            "cyclomatic_complexity": np.random.randint(1, 50, num_samples),
            "function_length": np.random.randint(2, 150, num_samples),
            "num_loops": np.random.randint(0, 10, num_samples),
            "num_conditionals": np.random.randint(0, 20, num_samples),
        }
        df = pd.DataFrame(data)

        # Generate 'is_buggy' target based on a heuristic combining features
        # More lines, higher complexity, more loops/conditionals generally mean higher bug probability
        bug_score = (
            df["lines_of_code"] * 0.1
            + df["cyclomatic_complexity"] * 0.5
            + df["function_length"] * 0.2
            + df["num_loops"] * 1.0
            + df["num_conditionals"] * 0.3
        )
        # Normalize and add some randomness to create a binary target
        df["is_buggy"] = (bug_score > np.percentile(bug_score, 70)).astype(int) # Top 30% are buggy

        return df

    def train_model(self) -> None:
        """
        Trains the RandomForestClassifier model and the SHAP explainer.
        """
        logger.info("Training ML model and SHAP explainer...")
        df = self._generate_dummy_data()
        X = df.drop("is_buggy", axis=1)
        y = df["is_buggy"]
        self.feature_names = X.columns.tolist()

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        # Model Choice Reasoning: Random Forest Classifier
        # - Practical ML (not deep learning): Fits the constraint.
        # - Robustness: Less prone to overfitting than decision trees alone.
        # - Feature Importance: Easily provides feature importance, which aligns with explainable AI.
        # - Non-linear relationships: Can capture complex interactions between code metrics.
        # - Good performance: Generally performs well on tabular data.
        # - Explainability (with SHAP): Works very well with SHAP for local and global explanations.
        self.model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced")
        self.model.fit(X_train, y_train)

        y_pred = self.model.predict(X_test)
        logger.info(f"Model Accuracy: {accuracy_score(y_test, y_pred):.2f}")
        logger.debug(f"Classification Report:\n{classification_report(y_test, y_pred)}")

        self.explainer = shap.TreeExplainer(self.model)

        joblib.dump(self.model, self.model_path)
        joblib.dump(self.explainer, self.explainer_path)
        logger.info("ML model and SHAP explainer trained and saved.")

    def predict_bug_probability(self, features: Dict[str, Any]) -> float:
        """
        Predicts the probability of code being bug-prone.
        Features should be a dictionary with keys matching self.feature_names.
        """
        if self.model is None:
            self._load_model_and_explainer()
        
        feature_df = pd.DataFrame([features])
        # Ensure feature order matches training order
        feature_df = feature_df[self.feature_names]

        prediction_proba = self.model.predict_proba(feature_df)[:, 1][0]
        return float(prediction_proba)

    def explain_prediction(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """
        Explains the ML prediction using SHAP values.
        Returns feature importances and human-readable explanations.
        """
        if self.explainer is None:
            self._load_model_and_explainer()

        feature_df = pd.DataFrame([features])
        feature_df = feature_df[self.feature_names] # Ensure order

        shap_values = self.explainer.shap_values(feature_df)[1] # Get SHAP values for the positive class
        
        explanation_data = []
        for i, feature in enumerate(self.feature_names):
            shap_value = shap_values[0][i]
            # Determine direction of impact
            impact_direction = "positively" if shap_value > 0 else "negatively"
            # Generate human-readable explanation
            explanation = f"Feature \'{feature}\' had a SHAP value of {shap_value:.4f}, {impact_direction} influencing the prediction of bug-proneness. (Higher values for this feature tend to {impact_direction} contribute to the code being buggy.)"
            
            explanation_data.append({
                "feature": feature,
                "value": features[feature],
                "shap_value": float(shap_value),
                "impact_direction": impact_direction,
                "human_explanation": explanation
            })
        
        # Sort by absolute SHAP value to show most impactful features first
        explanation_data.sort(key=lambda x: abs(x["shap_value"]), reverse=True)

        return {"feature_importance": explanation_data}


# Example usage (for testing purposes)
if __name__ == "__main__":
    predictor = BugPredictor()

    # Example features for a piece of code
    example_features = {
        "lines_of_code": 70,
        "cyclomatic_complexity": 15,
        "function_length": 60,
        "num_loops": 3,
        "num_conditionals": 7,
    }

    bug_prob = predictor.predict_bug_probability(example_features)
    print(f"\nProbability of being bug-prone: {bug_prob:.2%}")

    explanation = predictor.explain_prediction(example_features)
    print("\n--- SHAP Explanations ---")
    for exp in explanation["feature_importance"]:
        print(f"- {exp["human_explanation"]}")

    # Another example
    example_features_low_risk = {
        "lines_of_code": 15,
        "cyclomatic_complexity": 2,
        "function_length": 10,
        "num_loops": 0,
        "num_conditionals": 1,
    }
    bug_prob_low = predictor.predict_bug_probability(example_features_low_risk)
    print(f"\nProbability of being bug-prone (low risk example): {bug_prob_low:.2%}")

    explanation_low = predictor.explain_prediction(example_features_low_risk)
    print("\n--- SHAP Explanations (low risk example) ---")
    for exp in explanation_low["feature_importance"]:
        print(f"- {exp["human_explanation"]}")
