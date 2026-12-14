# ORE’S — WhatsApp Product Showcase

ORE’S is a Flask-powered multi-category product catalogue with a protected admin dashboard and WhatsApp order handoff. Customers do not need accounts.

## Run locally
1. Install Python 3.10+.
2. Create and activate a virtual environment.
3. Run `pip install -r requirements.txt`.
4. Set a strong `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` environment variable.
5. Run `python app.py` and visit http://127.0.0.1:5000.

The default admin login is `admin124` / `adminishere`. Set `ADMIN_USERNAME` and `ADMIN_PASSWORD` environment variables to change it. Sample products are added on a new database and can be deleted from the admin dashboard.

## Deploy to Render
Push this folder to a GitHub repository and create a Render Web Service from it. Render can use `render.yaml`. Add `ADMIN_USERNAME` and `ADMIN_PASSWORD` in Render's environment settings to replace the default login. Keep `SECRET_KEY` private. Set `WHATSAPP_NUMBER` to the seller's number in international format without `+` or spaces.

SQLite is suitable for local development and a first prototype. For a persistent production deployment on Render, attach a persistent disk or switch `DATABASE_URL` to a managed PostgreSQL database. Uploaded local files also need persistent storage or an external image service such as Cloudinary because ephemeral deployments can lose them.

## Included
- Public product catalogue, category filters and search
- Product details in cards, price and availability
- Cart stored in browser localStorage
- WhatsApp order message with product, quantity and total
- Admin login, product create/edit/delete, image uploads
- Category create/delete
