import os, json
from fastapi import FastAPI, HTTPException
from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import Session
from db import Base, engine, SessionLocal
from cache import cache_get, cache_set, cache_incr

CACHE_TTL = int(os.getenv("CACHE_TTL_SECONDS", "60"))

app = FastAPI()

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    inventory = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

Base.metadata.create_all(bind=engine)

def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/health")
def health():
    return {"status": "ok"}

def version_key(product_id: int) -> str:
    return f"product:{product_id}:ver"

def data_key(product_id: int, ver: int) -> str:
    return f"product:{product_id}:v{ver}"

@app.get("/products/{product_id}")
def get_product(product_id: int):
    # 1) get current version (default 1 if missing)
    raw_ver = cache_get(version_key(product_id))
    ver = int(raw_ver) if raw_ver else 1

    # 2) try cache with versioned key
    key = data_key(product_id, ver)
    cached = cache_get(key)
    if cached:
        return json.loads(cached)

    # 3) read DB
    db: Session = SessionLocal()
    try:
        p = db.query(Product).filter(Product.id == product_id).first()
        if not p:
            raise HTTPException(status_code=404, detail="Product not found")

        payload = {"id": p.id, "name": p.name, "inventory": p.inventory, "updated_at": str(p.updated_at)}
        cache_set(key, json.dumps(payload), CACHE_TTL)
        return payload
    finally:
        db.close()

@app.post("/products/{product_id}/inventory")
def update_inventory(product_id: int, inventory: int):
    db: Session = SessionLocal()
    try:
        p = db.query(Product).filter(Product.id == product_id).first()
        if not p:
            # create for demo purposes; in real life you'd separate create endpoint
            p = Product(id=product_id, name=f"Product {product_id}", inventory=inventory)
            db.add(p)
        else:
            p.inventory = inventory
        db.commit()

        # Cache invalidation: bump version (new reads use new key)
        cache_incr(version_key(product_id))

        return {"ok": True, "id": product_id, "inventory": inventory}
    finally:
        db.close()