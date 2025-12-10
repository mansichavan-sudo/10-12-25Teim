import os
import pickle
from django.conf import settings
from .demographic_service import DemographicRecommender


MODEL_PATH = os.path.join(
    settings.BASE_DIR, 
    "recommender", 
    "trained_models", 
    "hybrid_recommender.pkl"
)

print(f"📥 Loading Hybrid Recommendation Model: {MODEL_PATH}")

try:
    with open(MODEL_PATH, "rb") as f:
        hybrid_model = pickle.load(f)

    # hybrid_model is a HybridRecommender object — not a dict
    print("✅ HybridRecommender Loaded Successfully")

except Exception as e:
    print("❌ Hybrid Model Load Error:", e)
    hybrid_model = None


# ---------------------------------------------------------
# PUBLIC method for Django
# ---------------------------------------------------------
def get_hybrid_recommendations(customer_id, top_n=10):
    """
    Full hybrid pipeline:
    1. Try HybridRecommender
    2. If CF/Content fails → fallback to Demographic Engine
    """
    if hybrid_model is None:
        print("❌ Hybrid model not loaded — using demographic fallback")
        demo = DemographicRecommender.recommend_for_customer(customer_id, limit=top_n)
        return demo["data"]

    try:
        # Convert ID to int
        customer_id = int(customer_id)

        # Primary Hybrid Recommendation
        hybrid_results = hybrid_model.recommend(customer_id, top_n=top_n)

        # If hybrid returns empty → fallback
        if not hybrid_results:
            print("⚠ No hybrid recommendations — using demographic fallback")
            demo = DemographicRecommender.recommend_for_customer(customer_id, limit=top_n)
            return demo["data"]

        # SUCCESS
        return hybrid_results

    except Exception as e:
        print("⚠ Hybrid crashed — using demographic fallback:", e)
        demo = DemographicRecommender.recommend_for_customer(customer_id, limit=top_n)
        return demo["data"]
