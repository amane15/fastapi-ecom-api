from fastapi import FastAPI
from routers import user, product, category

app = FastAPI()


app.include_router(user.router)
app.include_router(product.router)
app.include_router(category.router)


@app.get("/")
def hello():
    return {"message": "Hello, World"}
