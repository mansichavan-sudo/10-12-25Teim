from crmapp.models import customer_details, PurchaseHistory
from django.db.models import Count


class DemographicRecommender:

    LEVEL_WEIGHTS = {
        "city": 1.5,
        "state": 1.2,
        "all": 1.0
    }

    @staticmethod
    def recommend_for_customer(customer_pk, limit=10):
        """
        Generate demographic-based recommendations using:
        1. City-level matches
        2. State-level matches
        3. Global fallback
        Scores weighted by demographic closeness.
        """

        # 1. Fetch the customer
        try:
            cust = customer_details.objects.get(id=customer_pk)
        except customer_details.DoesNotExist:
            return {
                "status": "error",
                "message": "Customer not found",
                "matched_level": "",
                "data": []
            }

        business_id = cust.customerid
        city = cust.soldtopartycity or ""
        state = cust.soldtopartystate or ""

        # 2. Identify similar customers
        city_customers = list(
            customer_details.objects.filter(soldtopartycity=city)
            .exclude(id=customer_pk)
            .values_list("customerid", flat=True)
        )

        state_customers = list(
            customer_details.objects.filter(soldtopartystate=state)
            .exclude(id=customer_pk)
            .values_list("customerid", flat=True)
        )

        all_customers = list(
            customer_details.objects.exclude(id=customer_pk)
            .values_list("customerid", flat=True)
        )

        # 3. Determine matching level
        if city_customers:
            match_level = "city"
            business_list = city_customers
        elif state_customers:
            match_level = "state"
            business_list = state_customers
        else:
            match_level = "all"
            business_list = all_customers

        # 4. Convert business IDs to primary keys
        similar_pks = list(
            customer_details.objects.filter(customerid__in=business_list)
            .values_list("id", flat=True)
        )

        # 5. Aggregate purchase history of similar customers
        products = (
            PurchaseHistory.objects.filter(customer_id__in=similar_pks)
            .values("product_id", "product_name")
            .annotate(purchase_count=Count("product_id"))
            .order_by("-purchase_count")
        )

        results = []
        weight = DemographicRecommender.LEVEL_WEIGHTS[match_level]

        # 6. Score products
        for p in products[:limit]:
            score = float(p["purchase_count"]) * weight

            results.append({
                "product_id": p["product_id"],
                "product_name": p["product_name"],
                "purchase_count": p["purchase_count"],
                "score": round(score, 2),
                "method": "demographic",
                "matched_level": match_level
            })

        # 7. Final clean response
        return {
            "status": "success",
            "matched_level": match_level,
            "customer_id": customer_pk,
            "business_id": business_id,
            "city": city,
            "state": state,
            "count": len(results),
            "data": results  # UI API converts → recommended_products
        }
