# Food Delivery Customer Support Chatbot 🍔

A Django-based chatbot that helps customers with food delivery queries, including order tracking, coupon information, and support ticket creation. Uses the NVIDIA NIM API for sentiment analysis.

## ✨ Features

- Track food orders using order IDs.
- View available coupons.
- Detect customer complaints and delivery issues.
- Automatically create support tickets.
- Analyze customer sentiment using NVIDIA NIM.
- Assign ticket priorities based on sentiment.
- REST API for chatbot operations.
- Docker-based setup.

## 🛠️ Tech Stack

- Python
- Django
- NVIDIA NIM API
- Docker & Docker Compose

## 🚀 Getting Started

**Prerequisites:** Docker, Docker Compose, and an optional NVIDIA API key.

Clone the repository:

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPO.git
cd YOUR-REPO
```

Configure environment variables:

```bash
cp .env.example .env
```

Add your NVIDIA API key to `.env`:

```env
DEBUG=True
SECRET_KEY=change-me
NVIDIA_API_KEY=your_nvidia_api_key
NVIDIA_MODEL=meta/llama-3.1-8b-instruct
```

Start the application:

```bash
docker compose up --build
```

Open `http://localhost:8000` in your browser.

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/chat/` | Send messages to the chatbot |
| GET | `/api/orders/` | View available orders |
| GET | `/api/coupons/` | View available coupons |
| GET | `/api/tickets/` | View created support tickets |

## 🧠 How It Works

1. User sends a message through the chat interface.
2. The chatbot identifies the user's intent.
3. Relevant order, coupon, or support services are triggered.
4. NVIDIA NIM analyzes customer sentiment.
5. Complaints generate support tickets with appropriate priorities.
6. The chatbot returns a response.

## 📝 Notes

- Uses predefined sample orders and coupons.
- No database is used.
- Support tickets are stored in memory and reset when the container restarts.
- The chatbot continues working without an NVIDIA API key using neutral sentiment as a fallback.

## 🧪 Run Tests

```bash
docker compose run --rm web python manage.py test
```

## 👨‍💻 Author

**Swasthik Yesh**
