A Dockerized e-commerce backend demonstrating a production-safe cache invalidation strategy using Redis versioned cache keys to prevent stale product inventory.

⸻

📌 Project Purpose

In many e-commerce systems, product details are cached for performance.
However, when inventory updates occur, cached responses may continue to serve stale data until the TTL expires.


This project demonstrates a deterministic invalidation strategy that guarantees fresh inventory without relying on cache expiration timing.

⸻
product:{id}
🚨 The Problem: Stale Inventory

Traditional caching strategy:  product:{id}When inventory updates:
	•	Database changes immediately
	•	Cache entry remains valid until TTL expiration
	•	Users may see outdated inventory

This can lead to:
	•	Overselling
	•	Inconsistent UI behavior
	•	Revenue impact
	•	Customer trust issues

TTL alone is not a correctness guarantee.

⸻

✅ The Solution: Versioned Cache Keys

Each product maintains a Redis version counter:

When inventory updates:
	•	Database changes immediately
	•	Cache entry remains valid until TTL expiration
	•	Users may see outdated inventory

This can lead to:
	•	Overselling
	•	Inconsistent UI behavior
	•	Revenue impact
	•	Customer trust issues

TTL alone is not a correctness guarantee.

⸻

✅ The Solution: Versioned Cache Keys

Each product maintains a Redis version counter:


        1.	The product exists and is persisted
	      •	The presence of id: 1 confirms the product record exists in Postgres, the system of record.
	      •	This also implies the API is correctly connected to the database through Docker networking.
	
	2.	The inventory value is current
	      •	inventory: 10 matches the most recent inventory update issued for this product.
	      •	This confirms that the API is not returning stale cached data.
	

	3.	The cache key used was valid for the current product version
	      •	The API read path first retrieved the product’s current version counter from Redis.
	      •	It then constructed a versioned cache key and either:
	      •	Returned a cached response for that version, or
	      •	Fetched from Postgres and cached the fresh result under that versioned key.
	      •	Because the inventory value is correct, the cache key corresponds to the latest product version.
	4.	The cache invalidation strategy is working as designed
	      •	If an older cache entry existed (from a previous inventory value), it was associated with a different ve		rsioned key.
	      •	That older entry is now unreachable by readers and cannot be served accidentally.

        5.      Why this matters (business + technical impact)
	      •	Correctness: Customers see accurate inventory immediately after updates.
	      •	Performance: Reads are still served from Redis when possible.
	      •	Safety: No race conditions caused by deleting cache entries.
	      •	Scalability: Multiple API replicas can safely read and write without coordination.

For healthcheck Run:
curl -fsS http://localhost:8000/health

Set Inventory Run:
curl -X POST "http://localhost:8000/products/1/inventory?inventory=10"
{
  "id": 1,
  "inventory": 10
}

Read Product Run:
curl http://localhost:8000/products/1

Update Inventory
curl -X POST "http://localhost:8000/products/1/inventory?inventory=7"

You will recieve inventory updated immediately showing no staleness
curl http://localhost:8000/products/1
{
  "id": 1,
  "inventory": 7
}

 
Debug: View Cache Version

To prove invalidation:
curl http://localhost:8000/products/1/cache_version

{
  "product_id": 1,
  "cache_version": 3,
  "current_cache_key": "product:1:v3"
} 
Each inventory update increments the version counter.
