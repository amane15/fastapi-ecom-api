from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from routers import user, product, category, cart, order
from dotenv import load_dotenv
from middlewares import RequestIDMiddleware

load_dotenv()

app = FastAPI()
app.add_middleware(RequestIDMiddleware)
app.add_middleware(SessionMiddleware, secret_key="ADD SECRET KEY LATER")


app.include_router(user.router)
app.include_router(product.router)
app.include_router(category.router)
app.include_router(cart.router)
app.include_router(order.router)


@app.get("/")
def hello():
    return {"message": "Hello, World"}
