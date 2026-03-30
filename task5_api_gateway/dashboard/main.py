from flask import Flask, render_template
import requests

app = Flask(__name__)

GATEWAY_URL = "http://localhost:8000"


@app.route('/')
def index():
    try:
        users = requests.get(f"{GATEWAY_URL}/api/users", timeout=2).json()
    except requests.RequestException:
        users = []
    try:
        products = requests.get(f"{GATEWAY_URL}/api/products", timeout=2).json()
    except requests.RequestException:
        products = []
    try:
        orders = requests.get(f"{GATEWAY_URL}/api/orders", timeout=2).json()
    except requests.RequestException:
        orders = []
    try:
        health = requests.get(f"{GATEWAY_URL}/gateway/health", timeout=2).json()
    except requests.RequestException:
        health = {"gateway": "down", "services": []}
    
    return render_template('index.html', users=users, products=products, orders=orders, health=health)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
