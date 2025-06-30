from fastapi import FastAPI
from routers import user, product, category, cart

app = FastAPI()


app.include_router(user.router)
app.include_router(product.router)
app.include_router(category.router)
app.include_router(cart.router)


@app.get("/")
def hello():
    return {"message": "Hello, World"}
