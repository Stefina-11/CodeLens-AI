"""
Simple ML pipeline: extract simple features from code and train a RandomForest to predict bug-proneness.
Model stored in-memory; training uses lightweight synthetic samples generated heuristically.
Explanation why RandomForest: good accuracy with small data, robust to feature scaling, compatible with SHAP TreeExplainer.
"""
from typing import List, Dict, Any
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import numpy as np
from ..analysis.static_analyzer import analyze_code
from loguru import logger

class ModelManager:
    def __init__(self):
        self.model = None
        self.is_trained = False
        self._train_if_needed()

    def _extract_features(self, code: str, complexity: Dict[str, Any]) -> List[float]:
        lines = len(code.splitlines())
        avg_c = complexity.get("avg_complexity", 0)
        num_functions = code.count("def ")
        func_lengths = self._estimate_function_lengths(code)
        max_func_len = max(func_lengths) if func_lengths else 0
        issues = analyze_code(code)
        num_issues = len(issues)
        loops = code.count("for ") + code.count("while ")
        conditionals = code.count("if ")
        return [lines, avg_c, num_functions, max_func_len, num_issues, loops, conditionals]

    def extract_features_from_code(self, code: str, complexity: Dict[str, Any]) -> List[float]:
        return self._extract_features(code, complexity)

    def _estimate_function_lengths(self, code: str) -> List[int]:
        lengths = []
        current = 0
        in_func = False
        for line in code.splitlines():
            if line.strip().startswith("def "):
                if in_func:
                    lengths.append(current)
                in_func = True
                current = 1
            elif in_func:
                current += 1
                if line.strip() == "":
                    # keep counting; simple heuristic
                    pass
        if in_func:
            lengths.append(current)
        return lengths

    def _generate_synthetic_samples(self, n=200):
        """Create simple synthetic samples with heuristic labels."""
        X = []
        y = []
        rng = np.random.RandomState(42)
        for _ in range(n):
            lines = rng.randint(5, 400)
            avg_c = max(0.1, rng.normal(loc=3, scale=3))
            num_functions = rng.randint(0, max(1, lines // 10))
            max_func_len = rng.randint(0, min(200, lines))
            num_issues = rng.poisson(lam=2)
            loops = rng.poisson(lam=2)
            conditionals = rng.poisson(lam=4)
            features = [lines, avg_c, num_functions, max_func_len, num_issues, loops, conditionals]
            # label heuristic: high complexity or many issues -> bug-prone
            prob = 0.1 * avg_c + 0.05 * num_issues + 0.001 * max_func_len + 0.02 * loops
            label = 1 if rng.rand() < min(1, prob) else 0
            X.append(features)
            y.append(label)
        return np.array(X), np.array(y)

    def _train_if_needed(self):
        if self.model is not None:
            return
        X, y = self._generate_synthetic_samples()
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        clf = RandomForestClassifier(n_estimators=100, random_state=42)
        clf.fit(X_train, y_train)
        preds = clf.predict(X_test)
        acc = accuracy_score(y_test, preds)
        logger.info(f"Trained RandomForest (accuracy={acc:.2f})")
        self.model = clf
        self.is_trained = True

    def predict_proba(self, X_list: List[List[float]]) -> List[float]:
        if not self.model:
            raise RuntimeError("Model not trained")
        probs = self.model.predict_proba(X_list)[:, 1].tolist()
        return probs

    def get_model(self):
        return self.model
