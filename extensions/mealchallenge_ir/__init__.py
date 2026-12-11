"""mealchallenge_ir - RESEARCH ONLY. Meal-challenge wearable features vs a clinical-surrogate
baseline (TyG+BMI+waist+age). No glucose or insulin-resistance screening claims. GSR deferred (v1)."""
from .features import FS, window_features, meal_features
from .benchmark import tyg, participant_folds, benchmark

__all__ = ["FS", "window_features", "meal_features", "tyg", "participant_folds", "benchmark"]
