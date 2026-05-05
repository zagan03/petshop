# PetShop Backend - Django Project

This is a backend project I built using Python, Django, and PostgreSQL. It's designed as an e-commerce platform for a pet shop.

## 🛠️ Features

* 🛡️ **Security & Auth:** User registration with mandatory email confirmation. More importantly, I built an anti-brute-force system: if it detects 3 failed login attempts from the same IP in a short time window, it triggers an admin email alert and temporarily restricts access.
* 📦 **Product Catalog:** Complex table structure. I used 1-to-N and M-to-N relationships to link products to categories, brands, variants (like weight and price), and animal types.
* ⚡ **ORM Optimization:** I ran into the classic "N+1 queries" problem when loading products, so I fixed it cleanly using Django's `select_related` and `prefetch_related`. The page load times dropped significantly.
* 🎯 **Tracking & Mass-Mailing:** The project keeps track of a user's viewing history. From the admin panel, you can send targeted promotional emails *only* to users interested in a specific category (e.g., send dog food promos only to users who actually looked at the "Dogs" category recently).
* 📝 **Logging System:** All the important stuff (errors, security alerts, mass emails) gets recorded in local log files (`info.log`, `error.log`, etc.) based on severity levels.
* 📄 **Contact Processing:** A contact form with custom Regex validations that saves urgent messages directly into JSON format.

## 📚 Documentation & Database


To make things easier to visualize, here is the Entity-Relationship Diagram (ERD) showing how the database tables are connected:

![Database Diagram](aplicatie_exemplu/static/aplicatie_exemplu/imagini/diagrama_django.drawio.png)

## 💻 Tech Stack

* **Language:** Python
* **Framework:** Django
* **Database:** PostgreSQL
* **Other Tools:** `python-dotenv` for environment variables, standard `logging` and `smtp` modules for email handling.

## 🚀 How to run it locally

1.Clone the repository to your machine:
   ```bash
   git clone [https://github.com/your-username/your-repo-name.git](https://github.com/your-username/your-repo-name.git)
   cd your-repo-name
```
2.Create and activate a virtual environment:
```bash
python -m venv venv
# On Windows: venv\Scripts\activate
# On Linux/Mac: source venv/bin/activate
```
3.Install dependencies:
```bash
pip install -r requirements.txt
```
4.**Set up environment variables:**
   Create a `.env` file in the root directory (next to `manage.py`):
   ```env
   SECRET_KEY=your_django_secret_key
   DB_NAME=your_db_name
   DB_USER=your_db_user
   DB_PASSWORD=your_db_password
   EMAIL_PASSWORD=your_gmail_app_password
   ```
5.Initialize the database:
```bash 
python manage.py migrate
```
6.Create an admin account:
```bash 
python manage.py createsuperuser
```
7.**Start the server:**
   ```bash
   python manage.py runserver